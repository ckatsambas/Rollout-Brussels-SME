"""Configuration as code for Torréfaction Bruxelloise SRL (Environment A, and B where allowed).

Two phases, both idempotent (every record carries an external ID in module 'golive'):

    python config/configure.py base            # before migration: company, settings, UoM, terms, categories,
                                               # locations, pricelists, work centres, users, Peppol
    python config/configure.py manufacturing   # after migration: BoMs, routes, vendor prices, reorder rules

Each step appends a row to docs/config_log.csv (setting, value, reason). D3 is built from that log,
so the documentation always matches what was actually applied.
"""
from __future__ import annotations

import csv
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "migration"))
import yaml  # noqa: E402
from odoo_client import Odoo  # noqa: E402

LOG = ROOT / "docs" / "config_log.csv"
M = "golive"
_rows: list[dict] = []


def log(area, setting, value, reason, ref=""):
    _rows.append({"area": area, "setting": setting, "value": value, "reason": reason, "record": ref})
    print(f"  [{area}] {setting} = {value}")


def write_log(phase, env_label, version):
    LOG.parent.mkdir(exist_ok=True)
    new = not LOG.exists()
    with LOG.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["applied_at", "env", "odoo_version", "phase", "area", "setting", "value", "reason", "record"])
        if new:
            w.writeheader()
        for r in _rows:
            w.writerow({"applied_at": datetime.now().isoformat(timespec="seconds"), "env": env_label,
                        "odoo_version": version, "phase": phase, **r})


# ======================================================================== base
def base(o: Odoo):
    company_id = o.search_read("res.users", [("id", "=", o.uid)], ["company_id"])[0]["company_id"][0]
    be = o.ref("base.be")
    eur = o.ref("base.EUR")
    o.call("res.company", "write", [company_id], {
        "name": "Torréfaction Bruxelloise SRL", "country_id": be, "currency_id": eur,
        "street": "Rue de la Torréfaction 12", "zip": "1070", "city": "Anderlecht",
        "vat": "BE0477472701", "company_registry": "0477472701",
        "email": "admin@torrefaction-bruxelloise.example", "phone": "+32 2 555 01 70",
        "peppol_eas": "0208", "peppol_endpoint": "0477472701",
        "fiscalyear_last_month": "12", "fiscalyear_last_day": 31,
    })
    log("Company", "Legal name / form", "Torréfaction Bruxelloise SRL", "Fictional SRL/BV client; Belgian company")
    log("Company", "VAT / enterprise number", "BE0477472701 / 0477472701", "Passes the mod-97 check; used as Peppol endpoint (fictional client)")
    log("Company", "Fiscal localization", "Belgium (be_comp chart)", "Belgian PCMN chart, taxes, tax report and fiscal positions come from l10n_be")
    log("Company", "Fiscal year", "1 Jan - 31 Dec", "Calendar year, matches the legacy package")
    log("Company", "Currency", "EUR", "Belgian company; CHF supplier handled as foreign currency")

    # --- settings
    settings = {
        "group_stock_production_lot": True, "group_stock_multi_locations": True, "group_uom": True,
        "group_product_pricelist": True, "group_mrp_routings": True, "group_sale_order_template": True,
        "group_lot_on_invoice": True, "group_lot_on_delivery_slip": True,
        "po_order_approval": True, "po_double_validation": "two_step", "po_double_validation_amount": 5000.0,
        "group_discount_per_so_line": True,
    }
    sid = o.call("res.config.settings", "create", settings)
    o.call("res.config.settings", "execute", [sid])
    log("Inventory", "Lots & serial numbers", "On", "Food-safety traceability green lot -> roast -> delivery (pain 3)")
    log("Inventory", "Storage locations", "On", "Separate green coffee, packaging and finished goods locations")
    log("Inventory", "Units of measure", "On", "kg, g, unit, box and 60 kg bag are all used")
    log("Inventory", "Lot on delivery slip / invoice", "On", "Customer sees the lot for recalls")
    log("Sales", "Pricelists", "On", "Café/horeca vs office prices (pain: prices kept in Excel)")
    log("Sales", "Quotation templates", "On", "Standard B2B offer")
    log("Sales", "Line discounts", "On", "Occasional commercial gestures")
    log("Purchase", "Purchase order approval", "Two steps above EUR 5,000", "Owner approves large green-coffee contracts; standard Community setting (verified in 19.0 source)")
    log("Manufacturing", "Work orders", "On", "Roaster and packing line as work centres; needed for roast batch machine")

    # --- units of measure
    kg, unit = o.ref("uom.product_uom_kgm"), o.ref("uom.product_uom_unit")
    o.upsert("uom.uom", "uom_bag60", {"name": "Sac 60 kg", "relative_uom_id": kg, "relative_factor": 60.0}, module=M)
    o.upsert("uom.uom", "uom_box", {"name": "Boîte", "relative_uom_id": unit, "relative_factor": 1.0}, module=M)
    log("Inventory", "UoM 'Sac 60 kg'", "60 x kg", "Green coffee is bought in 60 kg jute bags")
    log("Inventory", "UoM 'Boîte'", "1 x Units", "Capsules are sold per box")

    # --- payment terms
    def term(xid, name, lines, reason):
        o.upsert("account.payment.term", xid, {"name": name, "line_ids": [(5, 0, 0)] + [(0, 0, l) for l in lines]}, module=M)
        log("Accounting", f"Payment term '{name}'", "created", reason)
    term("term_30_eom", "30 jours fin de mois", [{"value": "percent", "value_amount": 100, "nb_days": 30, "delay_type": "days_end_of_month_on_the"}],
         "Common legacy term not in the default list")
    term("term_60", "60 jours", [{"value": "percent", "value_amount": 100, "nb_days": 60, "delay_type": "days_after"}],
         "Two suppliers invoice at 60 days")

    # --- product categories (AVCO, periodic valuation: the standard Community default kept on purpose)
    cats = {"categ_green": ("Café vert", "average"), "categ_roasted": ("Café torréfié", "average"),
            "categ_capsules": ("Capsules", "average"), "categ_packaging": ("Emballage", "average"),
            "categ_accessories": ("Accessoires", "average")}
    allc = o.ref("product.product_category_goods") or o.search_read("product.category", [], ["id"], limit=1)[0]["id"]
    for xid, (name, method) in cats.items():
        o.upsert("product.category", xid, {"name": name, "parent_id": allc, "property_cost_method": method}, module=M)
    log("Inventory", "Product categories", ", ".join(v[0] for v in cats.values()), "Mirror the legacy categories; drive accounts, routes and reports")
    log("Inventory", "Costing method", "Average cost (AVCO), periodic valuation", "Green coffee prices move per contract; AVCO smooths them. Perpetual valuation left off for go-live (accountant's choice)")

    # --- locations
    wh = o.search_read("stock.warehouse", [("company_id", "=", company_id)], ["id", "lot_stock_id", "code"])[0]
    stock_loc = wh["lot_stock_id"][0]
    for xid, name in (("loc_green", "Café vert"), ("loc_packaging", "Emballage"), ("loc_finished", "Produits finis")):
        o.upsert("stock.location", xid, {"name": name, "location_id": stock_loc, "usage": "internal"}, module=M)
    log("Inventory", "Locations", "WH/Stock/Café vert, Emballage, Produits finis", "Matches the physical layout; stock counted per zone")

    # --- pricelists
    roasted = o.ref(f"{M}.categ_roasted")
    o.upsert("product.pricelist", "pl_horeca", {"name": "Horeca (cafés, restaurants)", "currency_id": eur, "item_ids": [(5, 0, 0),
             (0, 0, {"applied_on": "2_product_category", "categ_id": roasted, "compute_price": "percentage", "percent_price": 8.0, "min_quantity": 0})]}, module=M)
    o.upsert("product.pricelist", "pl_office", {"name": "Bureaux", "currency_id": eur, "item_ids": [(5, 0, 0),
             (0, 0, {"applied_on": "2_product_category", "categ_id": roasted, "compute_price": "percentage", "percent_price": 4.0, "min_quantity": 20})]}, module=M)
    log("Sales", "Pricelist 'Horeca'", "-8% on roasted coffee", "Café/restaurant segment price (legacy 'Tarif = cafe')")
    log("Sales", "Pricelist 'Bureaux'", "-4% on roasted coffee from 20 units", "Office segment price (legacy 'Tarif = office')")

    # --- quotation template
    o.upsert("sale.order.template", "qt_b2b", {"name": "Offre B2B standard", "number_of_days": 30,
             "note": "Prix HT. Livraison à Bruxelles sous 48 h. Factures électroniques via Peppol."}, module=M)
    log("Sales", "Quotation template", "Offre B2B standard (30 days validity)", "One standard offer for cafés and offices")

    # --- work centres
    o.upsert("mrp.workcenter", "wc_roaster", {"name": "Torréfacteur T1 (25 kg)", "code": "T1", "costs_hour": 45.0,
             "time_efficiency": 100, "time_start": 10, "time_stop": 10, "oee_target": 85}, module=M)
    o.upsert("mrp.workcenter", "wc_packing", {"name": "Ligne de conditionnement", "code": "PACK", "costs_hour": 32.0}, module=M)
    log("Manufacturing", "Work centre T1", "25 kg roaster, EUR 45/h, 10 min warm-up/cool-down", "Single roaster; cost per hour from the owner")
    log("Manufacturing", "Work centre PACK", "Packing line, EUR 32/h", "Bagging, labelling, valve")

    # --- users and roles
    roles = {
        "user_sales": ("Sophie Vandenberghe (ventes)", "sales@torrefaction.example", ["sales_team.group_sale_salesman_all_leads"]),
        "user_warehouse": ("Karim El Amrani (entrepôt)", "warehouse@torrefaction.example", ["stock.group_stock_user"]),
        "user_production": ("Lucas Dubois (torréfaction)", "roast@torrefaction.example", ["mrp.group_mrp_user", "stock.group_stock_user"]),
        "user_accountant": ("Nathalie Peeters (comptabilité)", "compta@torrefaction.example", ["account.group_account_manager"]),
    }
    for xid, (name, login, groups) in roles.items():
        gids = [g for g in (o.ref(x) for x in groups) if g]
        o.upsert("res.users", xid, {"name": name, "login": login, "email": login, "group_ids": [(4, g) for g in gids], "lang": "fr_BE"}, module=M)
    log("Users", "Roles", "admin, sales, warehouse, production, accountant", "Least privilege per job; fictional people")

    # --- Peppol (demo mode in this workspace; test mode on the real Docker install)
    o.call("ir.config_parameter", "set_param", "account_peppol.edi.mode", "demo")
    state = o.search_read("res.company", [("id", "=", company_id)], ["account_peppol_proxy_state"])[0]["account_peppol_proxy_state"]
    if state in (False, "not_registered"):
        wiz = o.call("peppol.registration", "create", {"company_id": company_id, "peppol_eas": "0208", "peppol_endpoint": "0477472701",
                                                       "contact_email": "admin@torrefaction-bruxelloise.example", "phone_number": "+3225550170"})
        o.button("peppol.registration", "button_register_peppol_participant", [wiz])
        state = o.search_read("res.company", [("id", "=", company_id)], ["account_peppol_proxy_state"])[0]["account_peppol_proxy_state"]
    log("Accounting", "Peppol EAS / endpoint", "0208 / 0477472701", "Belgian enterprise number scheme (EAS 0208)")
    log("Accounting", "Peppol mode", f"demo (state: {state})", "Workspace has no internet: results are a SIMULATED exchange. Test mode must be set before registration on the Docker install")
    log("Accounting", "Fiscal positions", "Domestic / Intra-Community / EU B2C / Extra-Community (auto-apply)", "Shipped by l10n_be; auto-applied by country and VAT")
    log("Accounting", "Sales taxes used", "6% (goods, coffee) and 21% (accessories)", "Coffee incl. roasted is in the 6% table (KB/AR 20 Table A); accessories standard 21%")
    log("Accounting", "Migration suspense account", "499000 Suspense Accounts", "Open items and opening balance pass through 499000, which must net to 0")


# ======================================================================== manufacturing (after migration)
BLEND_GREEN = {
    "01": "GC-001", "02": "GC-002", "03": "GC-006", "04": "GC-007", "05": "GC-005", "06": "GC-003", "07": "GC-002",
    "08": "GC-001", "09": "GC-001", "10": "GC-010", "11": "GC-009", "12": "GC-008", "13": "GC-004", "14": "GC-005", "15": "GC-010",
}
GREEN_SUPPLIER = {"GC-001": "S001", "GC-002": "S003", "GC-003": "S002", "GC-004": "S006", "GC-005": "S001",
                  "GC-006": "S003", "GC-007": "S002", "GC-008": "S007", "GC-009": "S002", "GC-010": "S007", "GC-011": "S001"}
EXPECTED_YIELD = 0.84


def product_by_xid(o, xid):
    tmpl = o.ref(f"migration.{xid}")
    if not tmpl:
        return None, None
    p = o.search_read("product.product", [("product_tmpl_id", "=", tmpl)], ["id", "standard_price", "uom_id"], limit=1)
    return tmpl, p[0] if p else None


def manufacturing(o: Odoo):
    kg, unit = o.ref("uom.product_uom_kgm"), o.ref("uom.product_uom_unit")
    roaster, packing = o.ref(f"{M}.wc_roaster"), o.ref(f"{M}.wc_packing")
    pack = {k: product_by_xid(o, f"product_{k}")[1] for k in ("PK-001", "PK-002", "PK-003", "PK-004", "PK-007")}
    n_bom = 0
    for blend, green_ref in BLEND_GREEN.items():
        _, green = product_by_xid(o, f"product_{green_ref}")
        for size, factor, bag, label in (("250", .25, "PK-001", "PK-003"), ("1K", 1.0, "PK-002", "PK-004")):
            for grind in ("G", "M"):
                tmpl, prod = product_by_xid(o, f"product_RC-{blend}-{size}{grind}")
                if not tmpl or not green:
                    continue
                lines = [(0, 0, {"product_id": green["id"], "product_qty": round(factor / EXPECTED_YIELD, 4), "product_uom_id": kg})]
                for ref in (bag, label, "PK-007"):
                    if pack.get(ref):
                        lines.append((0, 0, {"product_id": pack[ref]["id"], "product_qty": 1, "product_uom_id": unit}))
                ops = [(0, 0, {"name": "Torréfaction", "workcenter_id": roaster, "time_cycle_manual": round(0.6 * factor, 3), "sequence": 10}),
                       (0, 0, {"name": "Conditionnement", "workcenter_id": packing, "time_cycle_manual": 0.2, "sequence": 20})]
                o.upsert("mrp.bom", f"bom_RC-{blend}-{size}{grind}", {"product_tmpl_id": tmpl, "product_qty": 1, "type": "normal",
                         "bom_line_ids": [(5, 0, 0)] + lines, "operation_ids": [(5, 0, 0)] + ops}, module=M)
                n_bom += 1
    log("Manufacturing", "Bills of materials", f"{n_bom} BoMs: green kg = finished kg / 0.84 + bag + label + valve",
        "Expected yield 84% (16% roast loss). Roast loss is captured as extra green consumption (standard), not as a by-product")
    log("Manufacturing", "Routing", "Torréfaction (T1, 0.6 min/kg) -> Conditionnement (PACK)", "Gives work-centre cost and the roaster on the roast batch")
    log("Manufacturing", "Blend modelling", "Each blend roasted from one base origin", "Simplification for the demo; real post-roast blending would add a blending BoM level")

    # vendor prices with lead times from the migrated suppliers
    sup_delay = {}
    for code in set(GREEN_SUPPLIER.values()) | {"S004", "S005", "S008"}:
        pid = o.ref(f"migration.supplier_{code}")
        if pid:
            sup_delay[code] = (pid, o.search_read("res.partner", [("id", "=", pid)], ["comment"])[0]["comment"] or "")
    n_si = 0
    for ref, sup in list(GREEN_SUPPLIER.items()) + [(f"PK-{i:03d}", "S004" if i < 7 else "S008") for i in range(1, 9)] + \
            [(f"CAP-{i:02d}-{b}", "S005") for i in range(1, 9) for b in (10, 50)]:
        tmpl, prod = product_by_xid(o, f"product_{ref}")
        if not tmpl or sup not in sup_delay:
            continue
        pid, comment = sup_delay[sup]
        delay = int(comment.split("lead_time_days=")[1].split()[0]) if "lead_time_days=" in comment else 14
        o.upsert("product.supplierinfo", f"si_{ref}_{sup}", {"partner_id": pid, "product_tmpl_id": tmpl, "price": prod["standard_price"],
                 "delay": delay, "min_qty": 60 if ref.startswith("GC") else 0}, module=M)
        n_si += 1
    log("Purchase", "Vendor pricelists", f"{n_si} supplier prices with lead times", "Lead times taken from the legacy supplier file (e.g. '6 semaines' -> 42 days)")

    # reordering rules for the demo flow (min/max)
    wh = o.search_read("stock.warehouse", [], ["id", "lot_stock_id"], limit=1)[0]
    manuf, buy = o.ref("mrp.route_warehouse0_manufacture"), o.ref("purchase_stock.route_warehouse0_buy")
    rules = [("RC-01-1KG", 10, 40, "Manufacture finished Espresso Blend when forecast < 10", manuf),
             ("GC-001", 300, 600, "Safety stock = ~3 weeks of Brazil (lead time 21 days)", buy),
             ("PK-002", 200, 1000, "Bags", buy), ("PK-004", 200, 1000, "Labels", buy), ("PK-007", 300, 2000, "Valves", buy)]
    for ref, mn, mx, why, route in rules:
        tmpl, prod = product_by_xid(o, f"product_{ref}")
        if not prod:
            continue
        o.upsert("stock.warehouse.orderpoint", f"op_{ref}", {"product_id": prod["id"], "warehouse_id": wh["id"],
                 "location_id": wh["lot_stock_id"][0], "product_min_qty": mn, "product_max_qty": mx, "trigger": "auto", "route_id": route}, module=M)
        log("Inventory", f"Reordering rule {ref}", f"min {mn} / max {mx}, route {'Manufacture' if route == manuf else 'Buy'}", why)


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else "base"
    cfg = yaml.safe_load((ROOT / "migration" / "config.yaml").read_text()) if (ROOT / "migration" / "config.yaml").exists() \
        else yaml.safe_load((ROOT / "migration" / "config.example.yaml").read_text())
    o = Odoo(cfg["odoo"]["url"], cfg["odoo"]["db"], cfg["odoo"]["user"])
    print(f"Configuring {cfg['odoo']['url']} db={cfg['odoo']['db']} Odoo {o.version['server_version']} - phase {phase}")
    {"base": base, "manufacturing": manufacturing}[phase](o)
    write_log(phase, cfg.get("environment", "A"), o.version["server_version"])
    print(f"Logged {len(_rows)} settings to {LOG.relative_to(ROOT)}")
