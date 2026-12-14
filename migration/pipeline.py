"""Legacy Excel -> Odoo migration for Torréfaction Bruxelloise SRL.

Six stages: extract -> clean -> validate -> map -> import -> reconcile.

    python migration/pipeline.py --dry-run     # stages 1-4 only; nothing is written to Odoo
    python migration/pipeline.py               # full run (idempotent: re-run = no duplicates)
    python migration/pipeline.py --only customers,products

Outputs (folder `output/`):
    migration.log          every decision, with file and row
    staging.sqlite         raw + cleaned layer (SQL used for reconciliation)
    rejected.csv           file, row, key, field, value, rule broken, suggested fix
    duplicates.csv         merged or flagged duplicates and the survivor
    dry_run_payload.json   what would be sent to Odoo (dry run)
    import_summary.md      created / updated / unchanged per model
    reconciliation.md      source vs Odoo: counts, stock qty and value, open items, trial balance
    catch_rate.md          injected defects (data/legacy/defects.json) caught by the rules
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import sqlite3
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import yaml
from rapidfuzz import fuzz

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ENTITIES = ["customers", "suppliers", "products", "inventory", "open_invoices", "opening_balances"]


# =============================================================================== run context
class Run:
    def __init__(self, cfg: dict, mapping: dict, dry_run: bool):
        self.cfg, self.map, self.dry = cfg, mapping, dry_run
        self.legacy = ROOT / cfg["paths"]["legacy"]
        self.out = ROOT / cfg["paths"]["output"]
        self.out.mkdir(parents=True, exist_ok=True)
        self.cutover = R.parse_date(str(cfg.get("cutover_date", "2026-12-31")))
        self.issues: list[dict] = []
        self.dups: list[dict] = []
        self.raw: dict[str, list[dict]] = {}
        self.clean: dict[str, list[dict]] = {}
        self.alias: dict[str, str] = {}          # merged legacy partner code -> surviving code
        self.counts: dict[str, dict] = {}
        self.db = sqlite3.connect(ROOT / cfg["paths"]["staging_db"])
        self.log = logging.getLogger("migration")

    # ------------------------------------------------------------------ issues
    def issue(self, entity, rec, field, value, err: R.RuleError | str, severity="reject", fix=""):
        rule = err.rule if isinstance(err, R.RuleError) else err
        fix = fix or (err.fix if isinstance(err, R.RuleError) else "")
        self.issues.append({"entity": entity, "file": rec["_file"], "row": rec["_row"], "key": rec.get("_key", ""),
                            "field": field, "value": "" if R.blank(value) else str(value), "rule": rule,
                            "severity": severity, "suggested_fix": fix})
        lvl = logging.WARNING if severity == "reject" else logging.INFO
        self.log.log(lvl, "%s %s:%s [%s] %s=%r -> %s (%s)", severity.upper(), rec["_file"], rec["_row"], rec.get("_key", ""), field, value, rule, fix)


# =============================================================================== 1. extract
def extract(run: Run):
    run.db.executescript("""
        DROP TABLE IF EXISTS raw_rows; CREATE TABLE raw_rows(entity TEXT, file TEXT, row INTEGER, data TEXT);
    """)
    for ent in ENTITIES:
        f = run.map[ent]["source"]
        df = pd.read_excel(run.legacy / f, dtype=object)
        rows = []
        for i, rec in enumerate(df.to_dict("records")):
            rec = {k: (None if R.blank(v) else v) for k, v in rec.items()}
            rec["_file"], rec["_row"] = f, i + 2          # Excel row (header = row 1)
            rows.append(rec)
            run.db.execute("INSERT INTO raw_rows VALUES (?,?,?,?)", (ent, f, i + 2, json.dumps(rec, default=str, ensure_ascii=False)))
        run.raw[ent] = rows
        run.counts[ent] = {"source": len(rows)}
        run.log.info("EXTRACT %s: %d rows from %s", ent, len(rows), f)
    run.db.commit()


# =============================================================================== 2+3. clean & validate
def _partner_common(run, ent, rec, name_col, vat_col):
    name = R.title_case(rec.get(name_col))
    if not name:
        run.issue(ent, rec, name_col, rec.get(name_col), R.RuleError("name_missing", "Fill in the legal name"))
        return None
    country = (R.clean_text(rec.get("Pays")) or "BE").upper()
    vat = None
    try:
        vat = R.normalise_vat(rec.get(vat_col), country)
    except R.RuleError as e:
        if e.rule == "vat_missing":
            run.issue(ent, rec, vat_col, None, e, severity="flag",
                      fix="Imported without VAT: no Peppol until fixed. Confirm VAT or that it is not VAT-registered")
        else:
            run.issue(ent, rec, vat_col, rec.get(vat_col), e)
            return None
    return {"name": name, "country": country, "vat": vat, "street": R.clean_text(rec.get("Adresse")),
            "zip": R.clean_text(rec.get("CP")), "city": R.title_case(rec.get("Ville"))}


def _dedupe(run, ent, recs, code_col):
    """Exact duplicates on normalised VAT, then fuzzy on name + postcode. Merge into the first (oldest code)."""
    by_vat: dict[str, dict] = {}
    kept: list[dict] = []
    for r in sorted(recs, key=lambda x: x["_key"]):
        if r["vat"] and r["vat"] in by_vat:
            surv = by_vat[r["vat"]]
            run.alias[r["_key"]] = surv["_key"]
            run.dups.append({"entity": ent, "duplicate": r["_key"], "survivor": surv["_key"], "method": "exact (normalised VAT)",
                             "duplicate_name": r["name"], "survivor_name": surv["name"], "score": 100})
            run.issue(ent, r, "N° TVA", r["vat"], "duplicate_vat", severity="merge", fix=f"Merged into {surv['_key']}")
            # keep the richer record's missing fields
            for k in ("email", "phone", "street"):
                if not surv.get(k) and r.get(k):
                    surv[k] = r[k]
            continue
        if r["vat"]:
            by_vat[r["vat"]] = r
        kept.append(r)
    # fuzzy: only records without VAT are candidates (they cannot be matched exactly)
    final: list[dict] = []
    for r in kept:
        match = None
        if not r["vat"]:
            for s in kept:
                if s is r or s["_key"] in run.alias or s["zip"] != r["zip"]:
                    continue
                score = fuzz.token_sort_ratio(R.name_key(r["name"]), R.name_key(s["name"]))
                if score >= 95 and s["_key"] < r["_key"]:
                    match = (s, score)
                    break
        if match:
            s, score = match
            run.alias[r["_key"]] = s["_key"]
            run.dups.append({"entity": ent, "duplicate": r["_key"], "survivor": s["_key"], "method": "fuzzy (name + postcode)",
                             "duplicate_name": r["name"], "survivor_name": s["name"], "score": round(score)})
            run.issue(ent, r, "Nom", r["name"], "duplicate_fuzzy", severity="merge",
                      fix=f"Merged into {s['_key']} (score {score:.0f}); review before go-live")
            continue
        final.append(r)
    return final


def clean_customers(run: Run):
    m = run.map["customers"]
    out = []
    for rec in run.raw["customers"]:
        rec["_key"] = R.clean_text(rec.get(m["key"]))
        base = _partner_common(run, "customers", rec, "Nom", "N° TVA")
        if not base:
            continue
        tarif = R.clean_text(rec.get("Tarif")).lower()
        base.update({"_key": rec["_key"], "_file": rec["_file"], "_row": rec["_row"],
                     "email": R.clean_text(rec.get("Email")).lower(), "phone": R.clean_text(rec.get("Téléphone")),
                     "term": R.map_payment_term(rec.get("Conditions paiement")),
                     "pricelist": m["pricelist"].get(tarif)})
        out.append(base)
    run.clean["customers"] = _dedupe(run, "customers", out, m["key"])


def clean_suppliers(run: Run):
    m = run.map["suppliers"]
    out = []
    for rec in run.raw["suppliers"]:
        rec["_key"] = R.clean_text(rec.get(m["key"]))
        cur = R.clean_text(rec.get("Devise")).upper()
        if cur not in m["currencies"]:
            run.issue("suppliers", rec, "Devise", rec.get("Devise"), R.RuleError("currency_invalid", "Use an ISO currency code (EUR, CHF, USD…)"))
            continue
        base = _partner_common(run, "suppliers", rec, "Raison sociale", "N° TVA")
        if not base:
            continue
        base.update({"_key": rec["_key"], "_file": rec["_file"], "_row": rec["_row"], "currency": cur,
                     "term": R.map_payment_term(rec.get("Conditions paiement")),
                     "lead_days": R.lead_time_days(rec.get("Délai livraison"))})
        out.append(base)
    run.clean["suppliers"] = _dedupe(run, "suppliers", out, m["key"])


def _weight(name: str) -> float:
    n = name.lower()
    if "250 g" in n:
        return 0.25
    if "1 kg" in n:
        return 1.0
    return 0.0


def clean_products(run: Run):
    m = run.map["products"]
    out, seen = [], {}
    locale = {c: R.column_locale([r.get(c) for r in run.raw["products"]]) for c in ("Prix vente", "Prix achat")}
    run.log.info("CLEAN products: decimal style per column %s", locale)
    for rec in run.raw["products"]:
        ref = R.clean_text(rec.get("Réf")).upper()
        rec["_key"] = ref
        name = R.clean_text(rec.get("Désignation"))
        if not ref:
            run.issue("products", rec, "Réf", None, R.RuleError("ref_missing", f"Give '{name}' a reference before import"))
            continue
        if ref in seen:
            run.issue("products", rec, "Réf", ref, R.RuleError("ref_duplicate", f"Ref already used by '{seen[ref]}': rename or delete one"))
            continue
        try:
            uom = R.map_uom(rec.get("Unité"))
            sale = R.parse_amount(rec.get("Prix vente"), allow_blank=True)
            cost = R.parse_amount(rec.get("Prix achat"), allow_blank=True)
            rate = R.parse_rate(rec.get("TVA"))
        except R.RuleError as e:
            field = {"uom_unknown": "Unité", "amount_ambiguous": "Prix vente", "amount_invalid": "Prix vente",
                     "tax_rate_not_be": "TVA", "tax_invalid": "TVA"}.get(e.rule, "?")
            run.issue("products", rec, field, rec.get(field), e)
            continue
        categ = R.clean_text(rec.get("Catégorie"))
        if categ not in m["categories"]:
            run.issue("products", rec, "Catégorie", categ, R.RuleError("category_unknown", "Map the category in mapping.yaml"))
            continue
        seen[ref] = name
        out.append({"_key": ref, "_file": rec["_file"], "_row": rec["_row"], "ref": ref, "name": name, "uom": uom,
                    "sale": sale or 0.0, "cost": cost or 0.0, "rate": rate, "categ": categ,
                    "lot": R.clean_text(rec.get("Suivi lot")).upper() == "O", "weight": _weight(name)})
    run.clean["products"] = out


def clean_inventory(run: Run):
    m = run.map["inventory"]
    prods = {p["ref"]: p for p in run.clean["products"]}
    rejected_refs = {i["key"] for i in run.issues if i["entity"] == "products" and i["severity"] == "reject"}
    agg: dict[tuple, dict] = {}
    for rec in run.raw["inventory"]:
        ref = R.clean_text(rec.get("Réf")).upper()
        rec["_key"] = f"{ref}/{R.clean_text(rec.get('Lot'))}"
        if ref not in prods:
            rule = "product_rejected" if ref in rejected_refs else "product_unknown"
            run.issue("inventory", rec, "Réf", ref, R.RuleError(rule, "Fix the product master first" if rule == "product_rejected" else "Create the product or correct the reference"))
            continue
        p = prods[ref]
        try:
            qty = R.parse_amount(rec.get("Quantité"))
            cost = R.parse_amount(rec.get("Coût unitaire"), allow_blank=True) or p["cost"]
            uom = R.map_uom(rec.get("Unité") or "unit")
        except R.RuleError as e:
            run.issue("inventory", rec, "Quantité", rec.get("Quantité"), e)
            continue
        if qty < 0:
            run.issue("inventory", rec, "Quantité", qty, R.RuleError("stock_negative", "Recount: opening stock cannot be negative"))
            continue
        if uom != p["uom"]:
            run.issue("inventory", rec, "Unité", rec.get("Unité"), R.RuleError("uom_mismatch", f"Count in {p['uom']} (product unit)"))
            continue
        lot = R.clean_text(rec.get("Lot"))
        if p["lot"] and not lot:
            run.issue("inventory", rec, "Lot", None, R.RuleError("lot_missing", "Lot-tracked product: record the lot printed on the bag"))
            continue
        loc = R.clean_text(rec.get("Emplacement"))
        if loc not in m["locations"]:
            run.issue("inventory", rec, "Emplacement", loc, R.RuleError("location_unknown", "Map the location in mapping.yaml"))
            continue
        k = (ref, loc, lot if p["lot"] else "")
        a = agg.setdefault(k, {"_key": f"{ref}|{loc}|{k[2]}", "_file": rec["_file"], "_row": rec["_row"], "ref": ref,
                               "location": loc, "lot": k[2], "qty": 0.0, "value": 0.0})
        a["qty"] += qty
        a["value"] += qty * cost
    run.clean["inventory"] = list(agg.values())
    # weighted average cost per product (becomes standard_price)
    tot = defaultdict(lambda: [0.0, 0.0])
    for a in agg.values():
        tot[a["ref"]][0] += a["qty"]
        tot[a["ref"]][1] += a["value"]
    for p in run.clean["products"]:
        q, v = tot.get(p["ref"], (0, 0))
        if q:
            p["cost"] = round(v / q, 4)


def clean_open_invoices(run: Run):
    cust = {c["_key"] for c in run.clean["customers"]}
    sup = {s["_key"] for s in run.clean["suppliers"]}
    out, seen = [], set()
    for rec in run.raw["open_invoices"]:
        num = R.clean_text(rec.get("N° facture"))
        rec["_key"] = num
        kind = R.clean_text(rec.get("Type")).lower()
        code = R.clean_text(rec.get("Code tiers"))
        code = run.alias.get(code, code)
        pool = cust if kind.startswith("client") else sup
        if code not in pool:
            rejected = {i["key"] for i in run.issues if i["entity"] in ("customers", "suppliers") and i["severity"] == "reject"}
            if code in rejected:
                err = R.RuleError("partner_rejected", "The partner was rejected (see its own row): fix it first, then re-run")
            else:
                err = R.RuleError("partner_missing", "No such customer/supplier in the legacy master: correct the code")
            run.issue("open_invoices", rec, "Code tiers", rec.get("Code tiers"), err)
            continue
        if num in seen:
            run.issue("open_invoices", rec, "N° facture", num, R.RuleError("invoice_duplicate", "Same invoice number twice"))
            continue
        try:
            rate = R.parse_rate(rec.get("Taux TVA"))
            ht, tva, ttc = (R.parse_amount(rec.get(c)) for c in ("HT", "TVA", "TTC"))
            R.check_total(ht, tva, ttc, rate)
            d, due = R.parse_date(rec.get("Date")), R.parse_date(rec.get("Échéance"))
        except R.RuleError as e:
            field = {"tax_rate_not_be": "Taux TVA", "total_mismatch": "TTC", "tax_amount_mismatch": "TVA"}.get(e.rule, "Date")
            run.issue("open_invoices", rec, field, rec.get(field), e)
            continue
        seen.add(num)
        out.append({"_key": num, "_file": rec["_file"], "_row": rec["_row"], "number": num,
                    "move_type": "out_invoice" if kind.startswith("client") else "in_invoice",
                    "partner": code, "date": d.isoformat(), "due": due.isoformat(), "ht": ht, "tva": tva, "ttc": round(ttc, 2), "rate": rate})
    run.clean["open_invoices"] = out


def clean_opening_balances(run: Run):
    m = run.map["opening_balances"]
    out = []
    for rec in run.raw["opening_balances"]:
        acc = R.clean_text(rec.get("Compte"))
        rec["_key"] = acc
        try:
            d = R.parse_amount(rec.get("Débit"), allow_blank=True) or 0.0
            c = R.parse_amount(rec.get("Crédit"), allow_blank=True) or 0.0
        except R.RuleError as e:
            run.issue("opening_balances", rec, "Débit/Crédit", rec.get("Débit"), e)
            continue
        out.append({"_key": acc, "_file": rec["_file"], "_row": rec["_row"], "legacy_account": acc,
                    "account": m["account_map"].get(acc, acc), "label": R.clean_text(rec.get("Libellé")), "debit": d, "credit": c})
    deb, cred = round(sum(x["debit"] for x in out), 2), round(sum(x["credit"] for x in out), 2)
    if abs(deb - cred) > 0.005:
        fake = {"_file": run.map["opening_balances"]["source"], "_row": 0, "_key": "TOTAL"}
        run.issue("opening_balances", fake, "Débit/Crédit", f"{deb} / {cred}", R.RuleError("tb_unbalanced", "Debits must equal credits"))
        out = []
    run.clean["opening_balances"] = out


def write_staging(run: Run):
    cur = run.db.cursor()
    cur.execute("DROP TABLE IF EXISTS issues")
    cur.execute("CREATE TABLE issues(entity, file, row, key, field, value, rule, severity, suggested_fix)")
    cur.executemany("INSERT INTO issues VALUES (:entity,:file,:row,:key,:field,:value,:rule,:severity,:suggested_fix)", run.issues)
    for ent, recs in run.clean.items():
        cur.execute(f"DROP TABLE IF EXISTS clean_{ent}")
        if not recs:
            continue
        cols = [k for k in recs[0] if not k.startswith("_")]
        cur.execute(f"CREATE TABLE clean_{ent}(legacy_key, {', '.join(cols)})")
        cur.executemany(f"INSERT INTO clean_{ent} VALUES ({','.join('?' * (len(cols) + 1))})",
                        [[r["_key"]] + [r.get(c) if not isinstance(r.get(c), (dict, list)) else json.dumps(r.get(c)) for c in cols] for r in recs])
    run.db.commit()


# =============================================================================== 4. map
def map_payloads(run: Run) -> dict[str, list[dict]]:
    """Return Odoo payloads with symbolic references ({'xmlid': ...}, {'country': 'BE'}) resolved at import."""
    mp, pay = run.map, defaultdict(list)
    for c in run.clean["customers"]:
        v = {"name": c["name"], "street": c["street"], "zip": c["zip"], "city": c["city"], "country_id": {"country": c["country"]},
             "vat": c["vat"] or False, "email": c["email"] or False, "phone": c["phone"] or False,
             "property_payment_term_id": {"xmlid": mp["payment_terms"][c["term"]]}, **mp["customers"]["constants"]}
        if c["pricelist"]:
            v["property_product_pricelist"] = {"xmlid": c["pricelist"]}
        if c["vat"] and c["vat"].startswith("BE"):
            v.update({"peppol_eas": "0208", "peppol_endpoint": c["vat"][2:], "invoice_sending_method": "peppol", "invoice_edi_format": "ubl_bis3"})
        pay["res.partner/customer"].append({"xid": f"customer_{c['_key']}", "vals": v})
    for s in run.clean["suppliers"]:
        v = {"name": s["name"], "street": s["street"], "zip": s["zip"], "city": s["city"], "country_id": {"country": s["country"]},
             "vat": s["vat"] or False, "property_supplier_payment_term_id": {"xmlid": mp["payment_terms"][s["term"]]},
             "property_purchase_currency_id": {"currency": s["currency"]},
             "comment": f"lead_time_days={s['lead_days']} (legacy supplier lead time)", **mp["suppliers"]["constants"]}
        pay["res.partner/supplier"].append({"xid": f"supplier_{s['_key']}", "vals": v})
    pm = mp["products"]
    for p in run.clean["products"]:
        cat = pm["categories"][p["categ"]]
        rate = int(p["rate"])
        v = {"name": p["name"], "default_code": p["ref"], "type": "consu", "is_storable": True,
             "uom_id": {"xmlid": pm["uom"][p["uom"]]}, "list_price": p["sale"], "standard_price": p["cost"],
             "categ_id": {"xmlid": cat["categ"]}, "sale_ok": cat["sale_ok"], "purchase_ok": cat["purchase_ok"],
             "taxes_id": {"tax": ("sale", pm["sale_tax"][rate])}, "supplier_taxes_id": {"tax": ("purchase", pm["purchase_tax"][rate])},
             "tracking": "lot" if p["lot"] else "none", "weight": p["weight"]}
        if cat.get("roast_tracked"):
            v.update({"roast_tracked": True, "roast_expected_yield": 84.0})
        pay["product.template"].append({"xid": f"product_{p['ref']}", "vals": v})
    for q in run.clean["inventory"]:
        pay["stock.quant"].append({"xid": f"quant_{q['ref']}_{q['location']}_{q['lot']}".replace(" ", "_").replace("é", "e"),
                                   "product": f"product_{q['ref']}", "location": {"xmlid": mp["inventory"]["locations"][q["location"]]},
                                   "lot": q["lot"], "qty": round(q["qty"], 4)})
    susp = mp["open_invoices"]["suspense_account"]
    for i in run.clean["open_invoices"]:
        pfx = "customer_" if i["move_type"] == "out_invoice" else "supplier_"
        pay["account.move/open_item"].append({"xid": f"openitem_{i['number']}", "vals": {
            "move_type": i["move_type"], "partner_id": {"migration": pfx + i["partner"]}, "invoice_date": i["date"],
            "invoice_date_due": i["due"], "invoice_payment_term_id": False, "ref": i["number"], "payment_reference": i["number"],
            "narration": f"Reprise migration: HT {i['ht']:.2f} + TVA {i['rate']:g}% {i['tva']:.2f} (TVA déjà déclarée)",
            "invoice_line_ids": [{"name": f"Solde ouvert {i['number']} (reprise)", "quantity": 1, "price_unit": i["ttc"],
                                  "account_id": {"account": susp}, "tax_ids": []}]}})
    ob = mp["opening_balances"]
    if run.clean["opening_balances"]:
        lines = []
        for t in run.clean["opening_balances"]:
            acc = susp if t["legacy_account"] in ob["redirect_to_suspense"] else t["account"]
            lines.append({"name": f"{t['legacy_account']} {t['label']}", "account_id": {"account": acc}, "debit": round(t["debit"], 2), "credit": round(t["credit"], 2)})
        pay["account.move/opening"].append({"xid": ob["xid"], "vals": {"move_type": "entry", "date": run.cutover.isoformat(),
                                           "ref": "Bilan d'ouverture (reprise)", "journal_id": {"journal": ob["journal_code"]}, "line_ids": lines}})
    return pay


# =============================================================================== 5. import
class Resolver:
    def __init__(self, o):
        self.o, self.cache = o, {}

    def __call__(self, v):
        if not isinstance(v, dict):
            return v
        (kind, arg), = v.items()
        key = (kind, json.dumps(arg))
        if key in self.cache:
            return self.cache[key]
        o = self.o
        if kind == "xmlid":
            r = o.ref(arg)
        elif kind == "migration":
            r = o.ref(f"migration.{arg}")
        elif kind == "country":
            r = o.search_read("res.country", [("code", "=", arg)], ["id"])[0]["id"]
        elif kind == "currency":
            r = o.call("res.currency", "search", [("name", "=", arg)], context={"active_test": False})[0]
            o.call("res.currency", "write", [r], {"active": True})
        elif kind == "tax":
            use, name = arg
            r = [o.call("account.tax", "search", [("type_tax_use", "=", use), ("name", "=", name)], limit=1)[0]]
        elif kind == "route":
            r = [o.ref(arg)]
        elif kind == "account":
            r = o.call("account.account", "search", [("code", "=", arg)], limit=1)
            if not r:
                raise KeyError(f"account {arg} not found in Odoo")
            r = r[0]
        elif kind == "journal":
            r = o.call("account.journal", "search", [("code", "=", arg)], limit=1)[0]
        else:
            raise KeyError(kind)
        self.cache[key] = r
        return r

    def vals(self, vals: dict) -> dict:
        out = {}
        for k, v in vals.items():
            v = self(v)
            if k in ("taxes_id", "supplier_taxes_id", "route_ids", "tax_ids"):
                v = [(6, 0, v if isinstance(v, list) else [v])]
            out[k] = v
        return out


def do_import(run: Run, pay: dict, only: set[str] | None):
    from odoo_client import Odoo
    oc = run.cfg["odoo"]
    o = Odoo(oc["url"], oc["db"], oc["user"])
    run.odoo = o
    run.log.info("IMPORT into %s db=%s (Odoo %s)", oc["url"], oc["db"], o.version["server_version"])
    res = Resolver(o)
    want = lambda e: not only or e in only  # noqa: E731

    if want("customers"):
        for p in pay["res.partner/customer"]:
            o.upsert("res.partner", p["xid"], res.vals(p["vals"]), update=not run.no_update)
    if want("suppliers"):
        for p in pay["res.partner/supplier"]:
            o.upsert("res.partner", p["xid"], res.vals(p["vals"]), update=not run.no_update)
    if want("products"):
        for p in pay["product.template"]:
            vals = res.vals(p["vals"])
            existing = o.ref(f"migration.{p['xid']}")
            if existing:                      # UoM cannot change once stock moves exist; leave it alone on re-runs
                vals.pop("uom_id", None)
            o.upsert("product.template", p["xid"], vals, update=not run.no_update)
    if want("inventory"):
        for q in pay["stock.quant"]:
            tmpl = o.ref(f"migration.{q['product']}")
            prod = o.call("product.product", "search", [("product_tmpl_id", "=", tmpl)], limit=1)[0]
            lot_id = False
            if q["lot"]:
                lot_id, _ = o.upsert("stock.lot", f"lot_{q['product'][8:]}_{q['lot']}", {"name": q["lot"], "product_id": prod}, update=False)
            loc = res(q["location"])
            found = o.call("stock.quant", "search", [("product_id", "=", prod), ("location_id", "=", loc), ("lot_id", "=", lot_id)], limit=1)
            ctx = {"inventory_mode": True}
            st = o.stats.setdefault("stock.quant", {"created": 0, "updated": 0, "unchanged": 0})
            if o.ref(f"migration.{q['xid']}") and not run.reload_stock:
                # Opening stock is loaded ONCE. Re-applying it after receipts/deliveries would reset real stock
                # (found in UAT, issue I-01). Corrections before go-live: --reload-stock.
                st["unchanged"] += 1
                continue
            if found:
                cur = o.search_read("stock.quant", [("id", "=", found[0])], ["quantity"])[0]["quantity"]
                if abs(cur - q["qty"]) < 1e-6:
                    st["unchanged"] += 1
                    continue
                o.call("stock.quant", "write", found, {"inventory_quantity": q["qty"]}, context=ctx)
                qid, state = found[0], "updated"
            else:
                qid = o.call("stock.quant", "create", {"product_id": prod, "location_id": loc, "lot_id": lot_id, "inventory_quantity": q["qty"]}, context=ctx)
                state = "created"
            o.button("stock.quant", "action_apply_inventory", [qid], context=ctx)
            st[state] += 1
            if not o.ref(f"migration.{q['xid']}"):
                o.call("ir.model.data", "create", {"module": "migration", "name": q["xid"], "model": "stock.quant", "res_id": qid, "noupdate": True})
    if want("open_invoices"):
        for p in pay["account.move/open_item"]:
            v = res.vals({k: v for k, v in p["vals"].items() if k != "invoice_line_ids"})
            v["invoice_line_ids"] = [(0, 0, res.vals(line)) for line in p["vals"]["invoice_line_ids"]]
            mid, state = o.upsert("account.move", p["xid"], v, update=False)   # posted moves are never rewritten
            if state == "created":
                o.button("account.move", "action_post", [mid])
    if want("opening_balances"):
        for p in pay["account.move/opening"]:
            v = res.vals({k: v for k, v in p["vals"].items() if k != "line_ids"})
            v["line_ids"] = [(0, 0, res.vals(line)) for line in p["vals"]["line_ids"]]
            mid, state = o.upsert("account.move", p["xid"], v, update=False)
            if state == "created":
                o.button("account.move", "action_post", [mid])
    # product costs from the inventory (weighted average) — written last so AVCO starts from the counted value.
    # Only when stock was (re)loaded in this run: afterwards AVCO is Odoo's job, not the migration's.
    if want("inventory") and o.stats.get("stock.quant", {}).get("created", 0) + o.stats.get("stock.quant", {}).get("updated", 0):
        for p in run.clean["products"]:
            tid = o.ref(f"migration.product_{p['ref']}")
            if tid and p["cost"]:
                prod = o.call("product.product", "search", [("product_tmpl_id", "=", tid)], limit=1)
                o.call("product.product", "write", prod, {"standard_price": p["cost"]})


# =============================================================================== 6. reconcile
def reconcile(run: Run, pay: dict) -> str:
    o = run.odoo
    rej = defaultdict(int)
    mer = defaultdict(int)
    flg = defaultdict(int)
    for i in run.issues:
        {"reject": rej, "merge": mer, "flag": flg}[i["severity"]][i["entity"]] += 1
    lines = ["# Reconciliation report", "", f"Run: {datetime.now():%Y-%m-%d %H:%M} · Odoo {o.version['server_version']} · "
             f"database `{run.cfg['odoo']['db']}` · environment {run.cfg.get('environment', 'A')}", "",
             "## 1. Record counts", "", "| Entity | Source rows | Rejected | Merged duplicates | Expected in Odoo | In Odoo (external IDs) | Check |",
             "|---|---:|---:|---:|---:|---:|---|"]
    targets = {"customers": ("res.partner", "customer_"), "suppliers": ("res.partner", "supplier_"),
               "products": ("product.template", "product_"), "inventory": ("stock.quant", "quant_"),
               "open_invoices": ("account.move", "openitem_"), "opening_balances": ("account.move", "opening_")}
    ok_all = True
    for ent in ENTITIES:
        src = run.counts[ent]["source"]
        exp = len(run.clean[ent]) if ent not in ("opening_balances",) else (1 if run.clean[ent] else 0)
        model, pfx = targets[ent]
        got = o.count_xids(model, pfx)
        ok = got == exp
        ok_all &= ok
        lines.append(f"| {ent} | {src} | {rej[ent]} | {mer[ent]} | {exp}{' entry' if ent == 'opening_balances' else ''} | {got} | {'✅' if ok else '❌'} |")
    if ent == "inventory":
        pass
    lines += ["", "_Inventory rows are aggregated per product/location/lot before import, so 'expected' can be lower than source minus rejected._", ""]

    # --- stock quantity and value
    exp_q = defaultdict(float)
    for q in run.clean["inventory"]:
        exp_q[q["ref"]] += q["qty"]
    exp_val = sum(q["value"] for q in run.clean["inventory"])
    sql_val = run.db.execute("SELECT ROUND(SUM(value), 2), ROUND(SUM(qty), 3) FROM clean_inventory").fetchone()
    loc_ids = [o.ref(x) for x in run.map["inventory"]["locations"].values()]
    quants = o.search_read("stock.quant", [("location_id", "child_of", loc_ids)], ["product_id", "quantity", "lot_id"])
    pids = {q["product_id"][0] for q in quants}
    prods = {p["id"]: p for p in o.search_read("product.product", [("id", "in", list(pids))], ["default_code", "standard_price"])}
    got_q = defaultdict(float)
    got_val = 0.0
    for q in quants:
        p = prods[q["product_id"][0]]
        got_q[p["default_code"]] += q["quantity"]
        got_val += q["quantity"] * p["standard_price"]
    diff_lines = [r for r in sorted(set(exp_q) | set(got_q)) if abs(exp_q.get(r, 0) - got_q.get(r, 0)) > 1e-6]
    tb = {t["legacy_account"]: t["debit"] - t["credit"] for t in run.clean["opening_balances"]}
    tb_stock = tb.get("300000", 0) + tb.get("330000", 0)
    lines += ["## 2. Opening stock", "", "| Measure | Legacy (cleaned) | Odoo | Difference |", "|---|---:|---:|---:|",
              f"| Products with stock | {len(exp_q)} | {len(got_q)} | {len(got_q) - len(exp_q)} |",
              f"| Total quantity (mixed units) | {sum(exp_q.values()):,.3f} | {sum(got_q.values()):,.3f} | {sum(got_q.values()) - sum(exp_q.values()):,.3f} |",
              f"| Stock value (qty × cost), EUR | {exp_val:,.2f} | {got_val:,.2f} | {got_val - exp_val:,.2f} |",
              f"| Trial balance 300000 + 330000, EUR | {tb_stock:,.2f} | – | {got_val - tb_stock:,.2f} vs Odoo |", "",
              f"Lines with a quantity difference: **{len(diff_lines)}**." + (f" ({', '.join(diff_lines[:10])})" if diff_lines else ""),
              f"Inventory value reconciled (Odoo vs cleaned legacy): **{(1 - abs(got_val - exp_val) / exp_val) * 100 if exp_val else 100:.2f}%**.", "",
              f"SQL on the staging layer: `SELECT ROUND(SUM(value),2), ROUND(SUM(qty),3) FROM clean_inventory` → {sql_val[0]:,.2f} EUR, {sql_val[1]:,.3f}.", ""]
    rej_rows = []
    for i in run.issues:
        if i["entity"] == "inventory" and i["severity"] == "reject":
            raw = next((r for r in run.raw["inventory"] if r["_row"] == i["row"]), None)
            try:
                val = max(R.parse_amount(raw["Quantité"]), 0) * R.parse_amount(raw["Coût unitaire"]) if raw else 0.0
            except R.RuleError:
                val = 0.0
            rej_rows.append((i, round(val, 2)))
    rejected_stock_value = sum(v for _, v in rej_rows)
    gap = round(tb_stock - got_val, 2)
    lines += ["Rejected stock rows (in the warehouse count, not in Odoo):", "", "| Row | Product / lot | Rule | Value EUR |", "|---:|---|---|---:|",
              *[f"| {i['row']} | {i['key']} | {i['rule']} | {v:,.2f} |" for i, v in rej_rows], "",
              f"Trial balance minus Odoo = **{gap:,.2f} EUR**; rejected rows = **{rejected_stock_value:,.2f} EUR**."]
    residual = round(rejected_stock_value - gap, 2)
    if abs(residual) < .01:
        lines += ["The gap is fully explained by the rejected rows ✅."]
    else:
        hit = [i for i, v in rej_rows if abs(v - residual) < .01]
        if hit:
            lines += [f"The rejected rows explain the gap except {residual:,.2f} EUR, which is exactly row {hit[0]['row']} "
                      f"({hit[0]['key']}, {hit[0]['rule']}): stock that was counted but never booked in the ledger. "
                      "Gap explained ✅; action: ask the warehouse what this bag is."]
        else:
            lines += [f"Unexplained residual {residual:,.2f} EUR ❌: investigate before go-live."]
    lines += [""]

    # --- open items vs trial balance
    def sum_moves(mtype):
        ids = o.call("ir.model.data", "search_read", [("module", "=", "migration"), ("model", "=", "account.move"), ("name", "=like", "openitem_%")], fields=["res_id"])
        mv = o.search_read("account.move", [("id", "in", [x["res_id"] for x in ids]), ("move_type", "=", mtype)], ["amount_total", "state"])
        return sum(m["amount_total"] for m in mv), len(mv), sum(1 for m in mv if m["state"] == "posted")
    ar, nar, par = sum_moves("out_invoice")
    ap, nap, pap = sum_moves("in_invoice")
    exp_ar = sum(i["ttc"] for i in run.clean["open_invoices"] if i["move_type"] == "out_invoice")
    exp_ap = sum(i["ttc"] for i in run.clean["open_invoices"] if i["move_type"] == "in_invoice")
    rej_ar = 0.0
    for i in run.issues:
        if i["entity"] == "open_invoices" and i["severity"] == "reject":
            raw = next((r for r in run.raw["open_invoices"] if r["_row"] == i["row"]), None)
            if raw and str(raw.get("Type")).lower().startswith("client"):
                rej_ar += R.parse_amount(raw["TTC"])
    lines += ["## 3. Open items vs trial balance", "", "| Ledger | Cleaned legacy items | Odoo (posted) | Trial balance | Odoo − TB | Explained by rejected items |",
              "|---|---:|---:|---:|---:|---:|",
              f"| Receivables 400000 | {exp_ar:,.2f} ({len(run.clean['open_invoices']) - nap}) | {ar:,.2f} ({par}) | {tb.get('400000', 0):,.2f} | {ar - tb.get('400000', 0):,.2f} | {-rej_ar:,.2f} |",
              f"| Payables 440000 | {exp_ap:,.2f} | {ap:,.2f} ({pap}) | {-tb.get('440000', 0):,.2f} | {ap + tb.get('440000', 0):,.2f} | 0.00 |", ""]

    # --- trial balance
    deb = sum(t["debit"] for t in run.clean["opening_balances"])
    cred = sum(t["credit"] for t in run.clean["opening_balances"])
    op = o.ref("migration.opening_balance_2026")
    opm = o.search_read("account.move", [("id", "=", op)], ["state", "amount_total", "name"])[0] if op else {}
    susp = o.call("account.account", "search", [("code", "=", run.map["open_invoices"]["suspense_account"])])[0]
    bal = o.call("account.move.line", "read_group", [("account_id", "=", susp), ("parent_state", "=", "posted")], ["balance:sum"], [])
    susp_bal = bal[0]["balance"] if bal and bal[0].get("balance") is not None else 0.0
    lines += ["## 4. Opening balance", "", "| Check | Result |", "|---|---|",
              f"| Legacy trial balance debits = credits | {deb:,.2f} = {cred:,.2f} {'✅' if abs(deb - cred) < .005 else '❌'} |",
              f"| Opening entry in Odoo | {opm.get('name', '–')} · {opm.get('state', '–')} · {opm.get('amount_total', 0):,.2f} EUR |",
              f"| Suspense 499000 balance after open items + opening entry | {susp_bal:,.2f} EUR {'✅ nets to zero' if abs(susp_bal) < .005 else '⚠️ must be explained'} |", ""]
    if abs(susp_bal) >= .005:
        lines += [f"The suspense balance equals the receivables in the legacy ledger whose open items were rejected "
                  f"({rej_ar:,.2f} EUR): {'matches ✅' if abs(abs(susp_bal) - rej_ar) < .01 else 'does NOT match ❌'}. "
                  "Fix those invoices in the source file and re-run: the pipeline will add only them.", ""]
    lines += ["## 5. Verdict", "",
              ("All record counts match. " if ok_all else "Some record counts do not match: see table 1. ") +
              f"{sum(rej.values())} records rejected, {sum(mer.values())} duplicates merged, {sum(flg.values())} records imported with a flag. "
              "Rejected records are listed with the rule and a suggested fix in `rejected.csv`.", ""]
    run.recon = {"ok_counts": ok_all, "stock_value_odoo": round(got_val, 2), "stock_value_legacy": round(exp_val, 2),
                 "ar_odoo": round(ar, 2), "ar_tb": round(tb.get("400000", 0), 2), "ap_odoo": round(ap, 2), "suspense": round(susp_bal, 2),
                 "rejected_ar": round(rej_ar, 2), "rejected_stock_value": round(rejected_stock_value, 2), "tb_stock": round(tb_stock, 2)}
    return "\n".join(lines)


# =============================================================================== reports
RULE_FOR_DEFECT = {
    "duplicate_vat": {"duplicate_vat"}, "fuzzy_duplicate": {"duplicate_fuzzy"}, "invalid_vat_checksum": {"vat_checksum", "vat_format"},
    "missing_vat": {"vat_missing"}, "missing_mandatory": {"name_missing"}, "invalid_currency": {"currency_invalid"},
    "missing_reference": {"ref_missing"}, "same_ref_different_name": {"ref_duplicate"}, "invalid_tax_rate": {"tax_rate_not_be", "tax_invalid"},
    "unknown_uom": {"uom_unknown"}, "ambiguous_decimal": {"amount_ambiguous"}, "negative_stock": {"stock_negative"},
    "missing_lot": {"lot_missing"}, "unknown_product": {"product_unknown"}, "missing_partner": {"partner_missing"},
    "total_mismatch": {"total_mismatch", "tax_amount_mismatch"},
}


def write_reports(run: Run, pay: dict, summary: dict):
    fields = ["entity", "file", "row", "key", "field", "value", "rule", "severity", "suggested_fix"]
    with (run.out / "rejected.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows([i for i in run.issues if i["severity"] == "reject"])
    with (run.out / "flagged.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows([i for i in run.issues if i["severity"] != "reject"])
    with (run.out / "duplicates.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["entity", "duplicate", "survivor", "method", "score", "duplicate_name", "survivor_name"])
        w.writeheader()
        w.writerows(run.dups)
    # catch rate against the injected defects
    defects = json.loads((run.legacy / "defects.json").read_text(encoding="utf-8"))
    rows, caught = [], 0
    for d in defects:
        hit = [i for i in run.issues if i["file"] == d["file"] and i["row"] == d["row"] and i["rule"] in RULE_FOR_DEFECT.get(d["kind"], set())]
        caught += bool(hit)
        rows.append(f"| {d['file']} | {d['row']} | `{d['kind']}` | {'✅ ' + hit[0]['rule'] + ' (' + hit[0]['severity'] + ')' if hit else '❌ missed'} |")
    cascade_rules = {"product_rejected", "partner_rejected"}
    cascades = [i for i in run.issues if i["rule"] in cascade_rules]
    false_pos = [i for i in run.issues if i["rule"] not in cascade_rules
                 and not any(i["file"] == d["file"] and i["row"] == d["row"] for d in defects)]
    cr = ["# Defect catch rate", "", f"**{caught} / {len(defects)} injected defects caught ({caught / len(defects) * 100:.0f}%).** "
          f"Consequential rejections (row depends on a rejected parent record): {len(cascades)}. "
          f"Issues raised on rows with no injected defect: {len(false_pos)}.", "",
          "| File | Row | Injected defect | Caught by |", "|---|---:|---|---|", *rows]
    if cascades:
        cr += ["", "## Consequential rejections", "", "These rows are fine themselves but point to a record that was rejected; they import automatically once the parent is fixed.", "",
               "| File | Row | Key | Rule |", "|---|---:|---|---|", *[f"| {i['file']} | {i['row']} | {i['key']} | {i['rule']} |" for i in cascades]]
    if false_pos:
        cr += ["", "## Issues on rows without an injected defect", "", "| File | Row | Rule | Value |", "|---|---:|---|---|",
               *[f"| {i['file']} | {i['row']} | {i['rule']} | {i['value']} |" for i in false_pos]]
    (run.out / "catch_rate.md").write_text("\n".join(cr) + "\n", encoding="utf-8")
    summary["catch_rate"] = f"{caught}/{len(defects)}"
    summary["false_positives"] = len(false_pos)
    summary["cascades"] = len(cascades)
    if run.dry:
        (run.out / "dry_run_payload.json").write_text(json.dumps(pay, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    (run.out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Legacy Excel -> Odoo migration (extract, clean, validate, map, import, reconcile)")
    ap.add_argument("--dry-run", action="store_true", help="run stages 1-4 and show what would be imported; write nothing to Odoo")
    ap.add_argument("--only", help="comma list of entities to import: " + ",".join(ENTITIES))
    ap.add_argument("--reload-stock", action="store_true",
                    help="before go-live only: re-apply the opening counts to quants that were already loaded")
    ap.add_argument("--no-update", action="store_true",
                    help="create missing records only, never overwrite existing ones (use after go-live)")
    ap.add_argument("--config", default=str(ROOT / "migration" / "config.yaml"))
    args = ap.parse_args(argv)
    cfg_path = Path(args.config) if Path(args.config).exists() else ROOT / "migration" / "config.example.yaml"
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    mapping = yaml.safe_load((ROOT / "migration" / "mapping.yaml").read_text(encoding="utf-8"))
    out = ROOT / cfg["paths"]["output"]
    out.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s",
                        handlers=[logging.FileHandler(out / "migration.log", mode="w", encoding="utf-8"), logging.StreamHandler(sys.stdout)])
    for noisy in ("urllib3",):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    run = Run(cfg, mapping, args.dry_run)
    run.reload_stock, run.no_update = args.reload_stock, args.no_update
    run.log.info("=== Migration %s (%s) ===", "DRY RUN" if args.dry_run else "RUN", date.today())
    extract(run)                                                 # 1
    clean_customers(run); clean_suppliers(run); clean_products(run)   # 2 + 3
    clean_inventory(run); clean_open_invoices(run); clean_opening_balances(run)
    write_staging(run)
    pay = map_payloads(run)                                      # 4
    summary = {"mode": "dry-run" if args.dry_run else "import", "at": datetime.now().isoformat(timespec="seconds"),
               "entities": {e: {"source": run.counts[e]["source"], "clean": len(run.clean[e]),
                                "rejected": sum(1 for i in run.issues if i["entity"] == e and i["severity"] == "reject"),
                                "merged": sum(1 for i in run.issues if i["entity"] == e and i["severity"] == "merge"),
                                "flagged": sum(1 for i in run.issues if i["entity"] == e and i["severity"] == "flag")} for e in ENTITIES},
               "payload_counts": {k: len(v) for k, v in pay.items()}}
    if args.dry_run:
        run.log.info("DRY RUN: would import %s", summary["payload_counts"])
        write_reports(run, pay, summary)
        print(json.dumps(summary["entities"], indent=1))
        return summary
    only = set(args.only.split(",")) if args.only else None
    do_import(run, pay, only)                                    # 5
    summary["odoo_stats"] = run.odoo.stats
    recon = reconcile(run, pay)                                  # 6
    summary["reconciliation"] = run.recon
    (run.out / "reconciliation.md").write_text(recon, encoding="utf-8")
    s = ["# Import summary", "", f"Run at {summary['at']} against Odoo {run.odoo.version['server_version']}.", "",
         "| Model | Created | Updated | Unchanged |", "|---|---:|---:|---:|"]
    s += [f"| {m} | {v['created']} | {v['updated']} | {v['unchanged']} |" for m, v in run.odoo.stats.items()]
    s += ["", "| Entity | Source | Clean | Rejected | Merged | Flagged |", "|---|---:|---:|---:|---:|---:|"]
    s += [f"| {e} | {v['source']} | {v['clean']} | {v['rejected']} | {v['merged']} | {v['flagged']} |" for e, v in summary["entities"].items()]
    (run.out / "import_summary.md").write_text("\n".join(s) + "\n", encoding="utf-8")
    runs = run.out / "runs"
    runs.mkdir(exist_ok=True)                       # keep every run: the idempotency evidence is run N vs run N+1
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    (runs / f"{stamp}_import_summary.md").write_text("\n".join(s) + "\n", encoding="utf-8")
    write_reports(run, pay, summary)
    run.log.info("DONE: %s", json.dumps(run.odoo.stats))
    return summary


if __name__ == "__main__":
    main()
