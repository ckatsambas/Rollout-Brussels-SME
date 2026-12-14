"""Generate the deliberately messy legacy Excel files for Torréfaction Bruxelloise SRL.

Every defect is injected on purpose and written to data/legacy/DEFECTS.md (plus a
machine-readable defects.json) so the pipeline's catch rate can be measured.

    python migration/generate_legacy_data.py            # writes data/legacy/*.xlsx
    python migration/generate_legacy_data.py --seed 7   # another reproducible variant

All names, addresses and numbers are fictional. VAT numbers are generated so that the
Belgian mod-97 check passes, except where a defect says otherwise.
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "legacy"
CUTOVER = date(2026, 12, 31)


# ---------------------------------------------------------------- helpers
def be_vat(rng: random.Random) -> str:
    """Return a valid 10-digit Belgian enterprise number (first digit 0 or 1)."""
    base = rng.randint(2_000_000, 9_999_999) if rng.random() < .85 else rng.randint(10_000_000, 19_999_999)
    base8 = f"{base:08d}"
    check = 97 - (int(base8) % 97)
    return f"{base8}{check:02d}"


def eu_vat(country: str, rng: random.Random) -> str:
    """A syntactically valid EU VAT number (passes python-stdnum, the library Odoo uses)."""
    from stdnum.eu import vat as euvat
    lens = {"NL": None, "FR": 11, "DE": 9, "LU": 8, "IT": 11}
    while True:
        if country == "NL":
            cand = f"NL{rng.randint(100_000_000, 999_999_999)}B01"
        else:
            cand = country + "".join(str(rng.randint(0, 9)) for _ in range(lens[country]))
        if euvat.is_valid(cand):
            return cand


def messy_vat(digits: str, rng: random.Random) -> str:
    """Write a valid number in one of the formats found in real Excel files."""
    style = rng.choice(["BE {0}.{1}.{2}", "{n}", "be{n}", "BE{n}", "BE{n}", "BE {n}", "{0}.{1}.{2}"])
    return style.format(digits[:4], digits[4:7], digits[7:], n=digits)


def fmt_date(d: date, rng: random.Random) -> str | date:
    return rng.choice([d.strftime("%d/%m/%Y"), d.isoformat(), d.strftime("%d-%m-%y"), d.strftime("%d.%m.%Y"), d])


def fmt_money(v: float, rng: random.Random, style: str | None = None) -> str | float:
    style = style or rng.choice(["num", "num", "eu", "us"])
    if style == "num":
        return round(v, 2)
    s = f"{v:,.2f}"                     # 1,234.50
    if style == "eu":
        s = s.replace(",", " ").replace(".", ",").replace(" ", ".")  # 1.234,50
    return s


CITIES = [("1000", "Bruxelles"), ("1050", "Ixelles"), ("1060", "Saint-Gilles"), ("1030", "Schaerbeek"),
          ("1040", "Etterbeek"), ("1080", "Molenbeek-Saint-Jean"), ("1180", "Uccle"), ("1200", "Woluwe-Saint-Lambert"),
          ("2000", "Antwerpen"), ("9000", "Gent"), ("3000", "Leuven"), ("4000", "Liège"), ("5000", "Namur"),
          ("1300", "Wavre"), ("8000", "Brugge"), ("6000", "Charleroi"), ("1348", "Louvain-la-Neuve")]
STREETS = ["Rue de la Loi", "Chaussée d'Ixelles", "Avenue Louise", "Rue Haute", "Boulevard Anspach", "Rue Neuve",
           "Chaussée de Waterloo", "Rue du Midi", "Place Flagey", "Rue Antoine Dansaert", "Veldstraat", "Meir",
           "Bondgenotenlaan", "Rue Sainte-Catherine", "Avenue de Tervueren", "Rue de Flandre"]
KINDS = [("Café", "cafe"), ("Brasserie", "cafe"), ("Restaurant", "cafe"), ("Bistrot", "cafe"), ("Épicerie fine", "cafe"),
         ("Bureau", "office"), ("Coworking", "office"), ("Cabinet", "office"), ("Hôtel", "cafe"), ("Traiteur", "cafe")]
NAMES = ["du Sablon", "Le Pain Quotidien Test", "Flagey", "des Marolles", "Dansaert", "La Mère Brazier", "Chez Léon Test",
         "Saint-Géry", "du Parc", "Molière", "Horta", "Magritte", "Brueghel", "Toone", "Atomium", "Manneken",
         "de la Bourse", "du Châtelain", "Lemonnier", "Van Gogh", "Les Halles", "Tintin Test", "Ambiorix", "Cinquantenaire",
         "Jourdan", "Meiser", "Montgomery", "Stéphanie", "Bailli", "Fernand Cocq", "Matongé", "Quai aux Briques",
         "Rogier", "Botanique", "Royale", "Mont des Arts", "Grand-Place", "Parvis", "Barrière", "Vanderkindere"]
TERMS = ["30 jours", "30 j fin de mois", "Comptant", "15 jours", "45 jours", "30 days", "immediate"]


def main(seed: int = 42) -> dict:
    rng = random.Random(seed)
    OUT.mkdir(parents=True, exist_ok=True)
    defects: list[dict] = []

    def defect(file, row, field, kind, detail):
        defects.append({"file": file, "row": row, "field": field, "kind": kind, "detail": detail})

    # ------------------------------------------------------------ customers
    customers = []
    used_names = set()
    for i in range(1, 233):
        while True:
            kind, segment = rng.choice(KINDS)
            name = f"{kind} {rng.choice(NAMES)}"
            if name not in used_names:
                used_names.add(name)
                break
        zip_, city = rng.choice(CITIES)
        country = "BE"
        vat = be_vat(rng)
        if i % 29 == 0:                     # a few EU customers
            country, zip_, city = rng.choice([("NL", "1012 AB", "Amsterdam"), ("FR", "59000", "Lille"), ("LU", "L-1611", "Luxembourg")])
            vat = eu_vat(country, rng)
        customers.append({
            "Code client": f"C{i:04d}", "Nom": name, "Adresse": f"{rng.choice(STREETS)} {rng.randint(1, 220)}",
            "CP": zip_, "Ville": city, "Pays": country,
            "N° TVA": messy_vat(vat, rng) if country == "BE" else vat,
            "Conditions paiement": rng.choice(TERMS), "Tarif": segment,
            "Email": f"compta@{name.lower().replace(' ', '').replace("'", '')[:18]}.be",
            "Téléphone": f"+32 2 {rng.randint(200, 799)} {rng.randint(10, 99)} {rng.randint(10, 99)}",
            "Créé le": fmt_date(date(2019, 1, 1) + timedelta(days=rng.randint(0, 2500)), rng),
        })
    n_clean_customers = len(customers)

    # every defect gets its own row: one shuffled pool of Belgian customers, popped without overlap
    pool_c = [i for i in range(n_clean_customers) if customers[i]["Pays"] == "BE"]
    rng.shuffle(pool_c)
    # D1 duplicates: same VAT, different spelling (exact duplicate on normalised VAT)
    for src_idx in [pool_c.pop() for _ in range(5)]:
        src = dict(customers[src_idx])
        digits = "".join(ch for ch in str(src["N° TVA"]) if ch.isdigit())
        src["Code client"] = f"C{len(customers) + 1:04d}"
        src["Nom"] = src["Nom"].upper() if rng.random() < .5 else src["Nom"].replace("é", "e").replace("â", "a") + " SRL"
        src["N° TVA"] = messy_vat(digits, rng)
        customers.append(src)
        defect("customers_old.xlsx", len(customers) + 1, "N° TVA", "duplicate_vat",
               f"{src['Code client']} duplicates {customers[src_idx]['Code client']} (same VAT, different spelling)")
    # D1b fuzzy duplicates: VAT missing, same name (minor typo) + same postcode
    for src_idx in [pool_c.pop() for _ in range(2)]:
        src = dict(customers[src_idx])
        src["Code client"] = f"C{len(customers) + 1:04d}"
        src["Nom"] = src["Nom"].replace("Café", "Cafe").replace("Restaurant", "Restaurant ") + "."
        src["N° TVA"] = ""
        customers.append(src)
        defect("customers_old.xlsx", len(customers) + 1, "Nom", "fuzzy_duplicate",
               f"{src['Code client']} looks like {customers[src_idx]['Code client']} (no VAT, same name+postcode)")
    # D2 invalid VAT (bad check digits)
    for idx in [pool_c.pop() for _ in range(3)]:
        digits = "".join(ch for ch in str(customers[idx]["N° TVA"]) if ch.isdigit())
        bad = digits[:8] + f"{(int(digits[8:]) + 7) % 97:02d}"
        customers[idx]["N° TVA"] = f"BE{bad}"
        defect("customers_old.xlsx", idx + 2, "N° TVA", "invalid_vat_checksum", f"{customers[idx]['Code client']}: BE{bad}")
    # D3 missing VAT on a B2B customer (flag, not reject: could be a private person / non-VAT entity)
    for idx in [pool_c.pop() for _ in range(5)]:
        if True:
            customers[idx]["N° TVA"] = None
            defect("customers_old.xlsx", idx + 2, "N° TVA", "missing_vat", customers[idx]["Code client"])
    # D4 mandatory name missing
    idx = pool_c.pop()
    customers[idx]["Nom"] = "  "
    defect("customers_old.xlsx", idx + 2, "Nom", "missing_mandatory", customers[idx]["Code client"])
    # D5 whitespace / casing noise everywhere (not a defect to reject; cleaned silently)
    for c in rng.sample(customers, 30):
        c["Nom"] = f"  {c['Nom']}  " if rng.random() < .5 else c["Nom"].lower()
        c["Ville"] = c["Ville"].upper()

    # ------------------------------------------------------------ suppliers
    suppliers = [
        ("S001", "Green Beans Antwerp NV", "Kribbestraat 12", "2000", "Antwerpen", "BE", "EUR", "21 jours"),
        ("S002", "Café Import Hamburg GmbH", "Sandtorkai 40", "20457", "Hamburg", "DE", "EUR", "6 semaines"),
        ("S003", "Rotterdam Coffee Traders BV", "Maasboulevard 5", "3011 TX", "Rotterdam", "NL", "EUR", "30 jours"),
        ("S004", "Emballages Wallons SA", "Rue de l'Industrie 8", "1400", "Nivelles", "BE", "EUR", "10 jours"),
        ("S005", "Capsul'In Belgium SRL", "Avenue du Port 86", "1000", "Bruxelles", "BE", "EUR", "5 jours"),
        ("S006", "Le Havre Cafés SAS", "Quai de Southampton 3", "76600", "Le Havre", "FR", "EUR", "45 jours"),
        ("S007", "Trieste Green Coffee SpA", "Via del Porto 2", "34121", "Trieste", "IT", "EUR", "2 mois"),
        ("S008", "Gentse Verpakking BV", "Dok Noord 4", "9000", "Gent", "BE", "EUR", "14 jours"),
        ("S009", "Swiss Origin Coffee AG", "Hafenstrasse 1", "8005", "Zürich", "CH", "CHF", "30 jours"),
        ("S010", "Barista Supplies Brussels SRL", "Rue Picard 7", "1080", "Bruxelles", "BE", "EUR", "15 jours"),
    ]
    sup_rows = []
    for code, name, street, zip_, city, country, cur, lead in suppliers:
        if country == "BE":
            vat = messy_vat(be_vat(rng), rng)
        elif country == "CH":
            from stdnum.ch import uid as chuid
            while True:
                d = f"{rng.randint(10_000_000, 99_999_999)}"
                d = d + chuid.calc_check_digit(d)
                if chuid.is_valid("CHE" + d):
                    break
            vat = f"CHE-{d[:3]}.{d[3:6]}.{d[6:]} MWST"
        else:
            vat = eu_vat(country, rng)
        sup_rows.append({"Code fournisseur": code, "Raison sociale": name, "Adresse": street, "CP": zip_, "Ville": city,
                         "Pays": country, "N° TVA": vat, "Devise": cur, "Délai livraison": lead,
                         "Conditions paiement": rng.choice(["30 jours", "60 jours", "Comptant"])})
    # defect: same supplier twice (Belgian, same VAT)
    dup = dict(sup_rows[0]); dup["Code fournisseur"] = "S011"; dup["Raison sociale"] = "GREEN BEANS ANTWERP N.V."
    sup_rows.append(dup)
    defect("suppliers_old.xlsx", len(sup_rows) + 1, "N° TVA", "duplicate_vat", "S011 duplicates S001")
    # defect: unknown currency
    sup_rows.append({"Code fournisseur": "S012", "Raison sociale": "Kenya Direct Ltd", "Adresse": "Mombasa Road 9", "CP": "00100",
                     "Ville": "Nairobi", "Pays": "KE", "N° TVA": "", "Devise": "KSH?", "Délai livraison": "3 mois", "Conditions paiement": "Comptant"})
    defect("suppliers_old.xlsx", len(sup_rows) + 1, "Devise", "invalid_currency", "S012: 'KSH?'")

    # ------------------------------------------------------------ products
    green = [("Brésil Santos", 7.40), ("Colombie Huila", 9.10), ("Éthiopie Yirgacheffe", 11.80), ("Guatemala Antigua", 10.20),
             ("Pérou Bio", 9.60), ("Honduras SHG", 8.30), ("Inde Monsooned Malabar", 9.90), ("Rwanda Kivu", 10.70),
             ("Kenya AA", 12.60), ("Vietnam Robusta", 5.20)]
    blends = [("Espresso Blend", 26.0), ("Bruxelles Matin", 24.0), ("Sablon Doux", 25.5), ("Marolles Corsé", 23.0),
              ("Décaféiné Suisse", 28.0), ("Single Origin Éthiopie", 34.0), ("Single Origin Colombie", 31.0),
              ("Single Origin Brésil", 27.0), ("Office Classic", 21.0), ("Horeca Crema", 22.5), ("Kenya Fruité", 36.0),
              ("Rwanda Lumineux", 33.0), ("Guatemala Chocolat", 30.0), ("Bio Équitable", 29.0), ("Robusta Italien", 19.5)]
    products = []
    n = 0

    true_cost: dict[str, float] = {}

    def add(ref, name, uom, sale, cost, categ, tax, lot, num_cost=None):
        nonlocal n
        n += 1
        true_cost[ref] = num_cost if num_cost is not None else 0.0
        products.append({"Réf": ref, "Désignation": name, "Unité": uom, "Prix vente": sale, "Prix achat": cost,
                         "Catégorie": categ, "TVA": tax, "Suivi lot": lot})

    for i, (origin, cost) in enumerate(green, 1):
        add(f"GC-{i:03d}", f"Café vert {origin}", rng.choice(["kg", "KG", "kilo", "Kg"]), "", fmt_money(cost, rng), "Café vert", "6%", "O", cost)
    sizes = [("250", "250 g", "Sachet 250 g", .30), ("1K", "1 kg", "Sachet 1 kg", 1.0)]
    for i, (blend, kprice) in enumerate(blends, 1):
        for sref, slabel, _, factor in sizes:
            for grind, gl in (("G", "grains"), ("M", "moulu")):
                price = round(kprice * factor * (1.08 if sref == "250" else 1), 2)
                add(f"RC-{i:02d}-{sref}{grind}", f"{blend} {slabel} {gl}", "Unité", fmt_money(price, rng), "", "Café torréfié", "6%", "O")
    capsules = ["Lungo", "Ristretto", "Décaf", "Bio", "Intenso", "Vanille", "Caramel", "Doux"]
    for i, c in enumerate(capsules, 1):
        for box, mult in ((10, 1), (50, 4.6)):
            add(f"CAP-{i:02d}-{box}", f"Capsules {c} x{box}", "Boîte", fmt_money(round(4.2 * mult, 2), rng), fmt_money(round(2.3 * mult, 2), rng), "Capsules", "6%", "N", round(2.3 * mult, 2))
    pack = [("Sachet 250 g valve kraft", .11), ("Sachet 1 kg valve kraft", .24), ("Étiquette 250 g", .02), ("Étiquette 1 kg", .03),
            ("Carton 12 x 1 kg", .85), ("Carton 24 x 250 g", .70), ("Valve dégazage", .04), ("Ruban adhésif", 1.9)]
    for i, (p, cost) in enumerate(pack, 1):
        add(f"PK-{i:03d}", p, rng.choice(["Unité", "pce", "u", "unit"]), "", fmt_money(cost, rng), "Emballage", "21%", "N", cost)
    accessories = ["Moulin manuel", "Tasse espresso", "Tasse cappuccino", "Pichet lait 600 ml", "Tamper 58 mm",
                   "Balance barista", "Filtre papier V60 x100", "Dripper V60", "Chemex 6 tasses", "Thermomètre lait"]
    for i, a in enumerate(accessories, 1):
        add(f"ACC-{i:03d}", a, "Unité", fmt_money(rng.uniform(6, 60), rng), "", "Accessoires", "21%", "N")
    n_clean_products = len(products)
    # defects
    pool_p = [i for i in range(10, n_clean_products) if not str(products[i]["Réf"]).startswith(("RC-01-", "PK-"))]
    rng.shuffle(pool_p)
    idx = pool_p.pop(); products[idx]["Réf"] = None
    defect("products_old.xlsx", idx + 2, "Réf", "missing_reference", products[idx]["Désignation"])
    idx2 = pool_p.pop()
    products.append(dict(products[idx2], **{"Désignation": products[idx2]["Désignation"] + " (ancien)"}))
    defect("products_old.xlsx", len(products) + 1, "Réf", "same_ref_different_name", f"{products[idx2]['Réf']} appears twice with different names")
    for idx in [pool_p.pop() for _ in range(2)]:
        products[idx]["TVA"] = rng.choice(["19%", "7%"])
        defect("products_old.xlsx", idx + 2, "TVA", "invalid_tax_rate", f"{products[idx]['Réf']}: {products[idx]['TVA']}")
    idx = next(i for i in pool_p if str(products[i]["Réf"]).startswith("ACC")); pool_p.remove(idx)
    products[idx]["Unité"] = "palette?"
    defect("products_old.xlsx", idx + 2, "Unité", "unknown_uom", f"{products[idx]['Réf']}: 'palette?'")
    products.append({"Réf": "GC-011", "Désignation": "Café vert Brésil Santos sac 60 kg", "Unité": "1000 g", "Prix vente": "",
                     "Prix achat": "7,35", "Catégorie": "Café vert", "TVA": "6%", "Suivi lot": "O"})
    # ambiguous decimal: "1,234" in a column whose other values are dot-decimal
    idx = next(i for i in pool_p if products[i]["Prix vente"] not in ("", None)); pool_p.remove(idx)
    products[idx]["Prix vente"] = "1,234"
    defect("products_old.xlsx", idx + 2, "Prix vente", "ambiguous_decimal", f"{products[idx]['Réf']}: '1,234' (1.234 or 1234?)")

    # ------------------------------------------------------------ inventory
    inv = []
    valid_refs = [p for p in products[:n_clean_products] if p["Réf"]]
    lots_by_ref: dict[str, list[str]] = {}
    for p in valid_refs:
        ref = p["Réf"]
        if ref.startswith("GC-"):
            for k in range(rng.randint(1, 3)):
                lot = f"GL-26-{ref[3:]}-{k + 1:02d}"
                lots_by_ref.setdefault(ref, []).append(lot)
                inv.append({"Réf": ref, "Emplacement": "Café vert", "Lot": lot, "Quantité": fmt_money(rng.choice([60, 120, 180, 240, 69]) * 1.0, rng, "num"),
                            "Unité": "kg", "Coût unitaire": fmt_money(true_cost[ref], rng), "Date inventaire": fmt_date(CUTOVER, rng)})
        elif ref.startswith("RC-") and rng.random() < .55:
            lot = f"RB-26-{rng.randint(100, 999)}"
            inv.append({"Réf": ref, "Emplacement": "Produits finis", "Lot": lot, "Quantité": rng.randint(6, 60),
                        "Unité": "Unité", "Coût unitaire": round(rng.uniform(3, 14), 2), "Date inventaire": fmt_date(CUTOVER, rng)})
        elif ref.startswith(("PK-", "CAP-")):
            inv.append({"Réf": ref, "Emplacement": "Emballage" if ref.startswith("PK") else "Produits finis", "Lot": "",
                        "Quantité": rng.randint(20, 2000), "Unité": "Boîte" if ref.startswith("CAP") else "Unité", "Coût unitaire": true_cost[ref],
                        "Date inventaire": fmt_date(CUTOVER, rng)})
    def _num(v):
        if not isinstance(v, str):
            return float(v)
        return float(v.replace(".", "").replace(",", ".")) if "," in v and v.rfind(",") > v.rfind(".") else float(v.replace(",", ""))
    n_clean_inv = len(inv)
    idx = rng.randrange(0, n_clean_inv); inv[idx]["Quantité"] = -12
    defect("inventory_2026.xlsx", idx + 2, "Quantité", "negative_stock", f"{inv[idx]['Réf']}: -12")
    gc_rows = [i for i, r in enumerate(inv) if str(r["Réf"]).startswith("GC-")]
    idx = rng.choice(gc_rows); inv[idx]["Lot"] = ""
    defect("inventory_2026.xlsx", idx + 2, "Lot", "missing_lot", f"{inv[idx]['Réf']} is lot-tracked but has no lot")
    inv.append({"Réf": "GC-999", "Emplacement": "Café vert", "Lot": "GL-26-999-01", "Quantité": 60, "Unité": "kg",
                "Coût unitaire": 8.0, "Date inventaire": fmt_date(CUTOVER, rng)})
    defect("inventory_2026.xlsx", len(inv) + 1, "Réf", "unknown_product", "GC-999 not in product master")

    # ------------------------------------------------------------ open invoices
    inv_rows = []
    cust_codes = [c["Code client"] for c in customers[:n_clean_customers] if c["Nom"].strip() and c["Pays"] == "BE" and c["N° TVA"]]
    open_ar = 0.0
    for k in range(1, 41):
        ht = round(rng.uniform(80, 2400), 2)
        rate = 0.06
        tva = round(ht * rate, 2)
        d = CUTOVER - timedelta(days=rng.randint(3, 75))
        inv_rows.append({"N° facture": f"F2026-{1100 + k}", "Type": "Client", "Code tiers": rng.choice(cust_codes),
                         "Date": fmt_date(d, rng), "Échéance": fmt_date(d + timedelta(days=30), rng),
                         "HT": fmt_money(ht, rng), "TVA": fmt_money(tva, rng), "TTC": fmt_money(ht + tva, rng), "Taux TVA": "6%"})
        open_ar += ht + tva
    open_ap = 0.0
    for k in range(1, 11):
        sup = rng.choice(["S001", "S004", "S005", "S008", "S010"])
        ht = round(rng.uniform(300, 6000), 2); rate = 0.21 if sup in ("S004", "S008") else 0.06
        tva = round(ht * rate, 2)
        d = CUTOVER - timedelta(days=rng.randint(3, 50))
        inv_rows.append({"N° facture": f"ACH-{rng.randint(10000, 99999)}", "Type": "Fournisseur", "Code tiers": sup,
                         "Date": fmt_date(d, rng), "Échéance": fmt_date(d + timedelta(days=30), rng),
                         "HT": fmt_money(ht, rng), "TVA": fmt_money(tva, rng), "TTC": fmt_money(ht + tva, rng), "Taux TVA": f"{int(rate * 100)}%"})
        open_ap += ht + tva
    # defects
    inv_rows.append({"N° facture": "F2026-1199", "Type": "Client", "Code tiers": "C9999", "Date": fmt_date(CUTOVER - timedelta(days=9), rng),
                     "Échéance": fmt_date(CUTOVER + timedelta(days=21), rng), "HT": 500.0, "TVA": 30.0, "TTC": 530.0, "Taux TVA": "6%"})
    defect("open_invoices.xlsx", len(inv_rows) + 1, "Code tiers", "missing_partner", "F2026-1199 → C9999 does not exist")
    inv_rows.append({"N° facture": "F2026-1200", "Type": "Client", "Code tiers": cust_codes[3], "Date": fmt_date(CUTOVER - timedelta(days=4), rng),
                     "Échéance": fmt_date(CUTOVER + timedelta(days=26), rng), "HT": 1000.0, "TVA": 90.0, "TTC": 1090.0, "Taux TVA": "9%"})
    defect("open_invoices.xlsx", len(inv_rows) + 1, "Taux TVA", "invalid_tax_rate", "F2026-1200: 9% does not exist in Belgium")
    inv_rows.append({"N° facture": "F2026-1201", "Type": "Client", "Code tiers": cust_codes[5], "Date": fmt_date(CUTOVER - timedelta(days=2), rng),
                     "Échéance": fmt_date(CUTOVER + timedelta(days=28), rng), "HT": 420.0, "TVA": 25.2, "TTC": 455.2, "Taux TVA": "6%"})
    defect("open_invoices.xlsx", len(inv_rows) + 1, "TTC", "total_mismatch", "F2026-1201: 420 + 25.20 ≠ 455.20")
    # The legacy ledger DOES contain these three receivables (530 + 1,090 + 455.20): the trial balance
    # will not reconcile with the imported open items until they are fixed. That is the point.
    open_ar += 530.0 + 1090.0 + 455.20

    # ------------------------------------------------------------ opening balances (Belgian PCMN)
    stock_value = sum(_num(r["Quantité"]) * _num(r["Coût unitaire"]) for r in inv[:n_clean_inv] if _num(r["Quantité"]) > 0)
    tb = [
        ("100000", "Capital souscrit", 0, 18600.00),
        ("130000", "Réserve légale", 0, 1860.00),
        ("140000", "Bénéfice reporté", 0, None),          # balancing line, filled below
        ("230000", "Installations, machines (torréfacteur)", 64000.00, 0),
        ("233009", "Amort. installations et machines", 0, 22400.00),
        ("240000", "Mobilier et matériel roulant", 14500.00, 0),
        ("300000", "Stocks de matières premières (café vert, emballage)", round(stock_value * .62, 2), 0),
        ("330000", "Produits finis", round(stock_value - round(stock_value * .62, 2), 2), 0),
        ("400000", "Clients", round(open_ar, 2), 0),
        ("440000", "Fournisseurs", 0, round(open_ap, 2)),
        ("451000", "TVA à payer", 0, 3120.40),
        ("550000", "Banque BNP Paribas Fortis", 28750.15, 0),
        ("174000", "Emprunt bancaire", 0, 30000.00),
    ]
    deb = sum(d for _, _, d, _ in tb)
    cred = sum(c for _, _, _, c in tb if c)
    tb = [(a, l, d, round(deb - cred, 2) if c is None else c) for a, l, d, c in tb]
    tb_rows = [{"Compte": a, "Libellé": l, "Débit": fmt_money(d, rng, "eu") if d else "", "Crédit": fmt_money(c, rng, "eu") if c else ""} for a, l, d, c in tb]

    # ------------------------------------------------------------ write
    pd.DataFrame(customers).to_excel(OUT / "customers_old.xlsx", index=False)
    pd.DataFrame(sup_rows).to_excel(OUT / "suppliers_old.xlsx", index=False)
    pd.DataFrame(products).to_excel(OUT / "products_old.xlsx", index=False)
    pd.DataFrame(inv).to_excel(OUT / "inventory_2026.xlsx", index=False)
    pd.DataFrame(inv_rows).to_excel(OUT / "open_invoices.xlsx", index=False)
    pd.DataFrame(tb_rows).to_excel(OUT / "opening_balances.xlsx", index=False)
    (OUT / "defects.json").write_text(json.dumps(defects, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = ["# Injected defects (generated)", "",
             f"Seed `{seed}`. Re-running the generator with the same seed reproduces these files byte-for-byte in content.", "",
             "The pipeline's catch rate is measured against this list (`output/catch_rate.md`).", "",
             "| # | File | Excel row | Field | Defect | Detail |", "|---|---|---|---|---|---|"]
    for i, d in enumerate(defects, 1):
        lines.append(f"| {i} | {d['file']} | {d['row']} | {d['field']} | `{d['kind']}` | {d['detail']} |")
    lines += ["", "## Noise that is cleaned, not rejected", "",
              "- VAT numbers in mixed formats (`BE 0123.456.789`, `0123456789`, `be0123456789`)",
              "- Units written as `kg`, `KG`, `kilo`, `Kg`, `1000 g`, `pce`, `u`, `unit`",
              "- Amounts as numbers, `1.234,50` (Belgian) and `1,234.50` (English)",
              "- Dates as `31/12/2026`, `2026-12-31`, `31-12-26`, `31.12.2026` and real Excel dates",
              "- Leading/trailing spaces and lower/upper case in names and cities",
              "- Payment terms in free text (`30 j fin de mois`, `30 days`, `Comptant`)"]
    (OUT / "DEFECTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    summary = {"customers": len(customers), "suppliers": len(sup_rows), "products": len(products), "inventory_rows": len(inv),
               "open_invoices": len(inv_rows), "tb_lines": len(tb_rows), "defects": len(defects)}
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=42)
    main(ap.parse_args().seed)
