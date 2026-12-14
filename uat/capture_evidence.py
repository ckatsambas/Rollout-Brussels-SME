"""Screenshot the key Odoo screens of the UAT run into evidence/env_A/ and export the Peppol UBL file.

    python uat/capture_evidence.py          (needs: pip install playwright && playwright install chromium)
"""
from __future__ import annotations

import base64
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "migration"))
import yaml  # noqa: E402
from odoo_client import Odoo  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

cfg = yaml.safe_load((ROOT / "migration" / "config.yaml").read_text())
URL = cfg["odoo"]["url"].rstrip("/")
o = Odoo(URL, cfg["odoo"]["db"], cfg["odoo"]["user"])
OUT = ROOT / "evidence" / f"env_{cfg.get('environment', 'A')}"
OUT.mkdir(parents=True, exist_ok=True)
flow = json.loads((ROOT / "output" / "uat_results.json").read_text())["flow"]


def rid(model, name_field, value):
    r = o.search_read(model, [(name_field, "=", value)], ["id"], limit=1)
    return r[0]["id"] if r else None


# ---- Peppol UBL export (the structured invoice itself)
inv = o.search_read("account.move", [("name", "=", flow["invoice"])], ["id", "ubl_cii_xml_id"], limit=1)[0]
if inv["ubl_cii_xml_id"]:
    att = o.search_read("ir.attachment", [("id", "=", inv["ubl_cii_xml_id"][0])], ["name", "datas"])[0]
    (OUT / "T-007_peppol_ubl_bis3.xml").write_bytes(base64.b64decode(att["datas"]))
    print("saved", att["name"])

shots = [
    ("T-001_sales_order", f"/odoo/sale.order/{rid('sale.order', 'name', flow['so'])}"),
    ("T-003_manufacturing_order", f"/odoo/mrp.production/{rid('mrp.production', 'name', flow['mo'])}"),
    ("T-003_purchase_order", f"/odoo/purchase.order/{rid('purchase.order', 'name', flow['po'])}"),
    ("T-004_receipt_with_lot", f"/odoo/stock.picking/{rid('stock.picking', 'name', flow['receipt'])}"),
    ("T-005_roast_batch", f"/odoo/roast.batch/{rid('roast.batch', 'name', flow['batch']['name'])}"),
    ("T-005_roast_yield_pivot", "/odoo/action-roast_batch.action_roast_batch_analysis"),
    ("T-006_customer_invoice", f"/odoo/account.move/{rid('account.move', 'name', flow['invoice'])}"),
    ("T-011_delivery_lots", f"/odoo/stock.picking/{rid('stock.picking', 'name', flow['delivery'])}"),
    ("CFG_reordering_rules", "/odoo/action-stock.action_orderpoint"),
    ("CFG_customer_peppol", f"/odoo/res.partner/{o.ref('migration.customer_C0002')}"),
    ("MIG_products", "/odoo/action-stock.product_template_action_product"),
]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    pg.goto(f"{URL}/web/login?db={cfg['odoo']['db']}")
    pg.fill("input[name=login]", cfg["odoo"]["user"])
    pg.fill("input[name=password]", os.environ["ODOO_PASSWORD"])
    pg.click("button[type=submit]")
    pg.wait_for_selector(".o_main_navbar, .o_home_menu", timeout=60000)
    for name, path in shots:
        try:
            pg.goto(URL + path)
            pg.wait_for_selector(".o_form_view, .o_list_view, .o_pivot, .o_kanban_view", timeout=20000)
            pg.wait_for_timeout(1200)
            pg.screenshot(path=str(OUT / f"{name}.png"))
            print("shot", name)
        except Exception as e:  # keep going: one missing screen must not lose the others
            print("FAILED", name, str(e)[:120])
    b.close()
