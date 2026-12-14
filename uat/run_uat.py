"""Execute the end-to-end business transaction and the test plan (T-001..T-012, N-001..N-007) against Odoo.

    python uat/run_uat.py            # writes output/uat_results.json and output/uat_results.md

Every test records: ID, scenario, steps, expected, actual, result, evidence (record references),
environment and Odoo version. Nothing is typed by hand into the results: they come from this run.
Tests that need Environment B (Enterprise trial) are recorded as NOT RUN with the reason.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import time
import xmlrpc.client
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "migration"))
import yaml  # noqa: E402
from odoo_client import Odoo  # noqa: E402

cfg = yaml.safe_load((ROOT / "migration" / "config.yaml").read_text())
o = Odoo(cfg["odoo"]["url"], cfg["odoo"]["db"], cfg["odoo"]["user"])
ENV = cfg.get("environment", "A")
VER = o.version["server_version"]
RESULTS: list[dict] = []
FLOW: dict = {}


def rec(tid, scenario, steps, expected, actual, ok, evidence="", issue="", resolution="", env=ENV, status=None):
    r = {"id": tid, "scenario": scenario, "steps": steps, "expected": expected, "actual": actual,
         "result": status or ("PASS" if ok else "FAIL"), "evidence": evidence, "issue": issue, "resolution": resolution,
         "env": env, "odoo_version": VER if env == ENV else "–", "run_at": datetime.now().isoformat(timespec="seconds")}
    RESULTS.append(r)
    print(f"{r['result']:8} {tid}  {scenario} -> {actual}")
    return ok


def one(model, domain, fields, **kw):
    r = o.search_read(model, domain, fields, limit=1, **kw)
    return r[0] if r else None


def mig(xid):
    return o.ref(f"migration.{xid}")


def product(ref):
    return one("product.product", [("default_code", "=", ref)], ["id", "name", "qty_available", "virtual_available", "lst_price", "standard_price"])


def run_cron(xmlid):
    cid = o.ref(xmlid)
    o.button("ir.cron", "method_direct_trigger", [cid])


WIZARD_STEP = {"stock.backorder.confirmation": "process", "confirm.stock.sms": "dont_send_sms",
               "mrp.consumption.warning": "action_confirm", "mrp.production.backorder": "action_close_mo",
               "stock.immediate.transfer": "process"}


def drive(action, seen=None):
    """Answer the confirmation wizards a user would click through (backorder: yes; SMS: don't send...)."""
    seen = seen or []
    while isinstance(action, dict) and action.get("res_model") in WIZARD_STEP:
        model, ctx = action["res_model"], action.get("context", {})
        wid = action.get("res_id") or o.call(model, "create", {}, context=ctx)
        seen.append(model)
        action = o.button(model, WIZARD_STEP[model], [wid], context=ctx)
    return seen


def expect_fault(fn):
    try:
        fn()
        return None
    except xmlrpc.client.Fault as e:
        msg = [m for m in e.faultString.strip().splitlines() if m.strip()]
        key = [m for m in msg if "cannot" in m.lower() or "error" in m.lower()]
        return " ".join((key or msg)[-2:]) if msg else e.faultString


# =========================================================================== flow
QTY = 100
customer = mig("customer_C0002")
cust = one("res.partner", [("id", "=", customer)], ["name", "vat", "property_product_pricelist", "property_account_position_id", "peppol_verification_state"])
espresso = product("RC-01-1KG")
green = product("GC-001")
FLOW["customer"] = cust["name"]
FLOW["product"] = espresso["name"]
FLOW["start_stock"] = {"finished": espresso["qty_available"], "green_kg": green["qty_available"]}

# ---- T-001 quotation with the right pricelist and price
pl = cust["property_product_pricelist"]
so_id = o.call("sale.order", "create", {"partner_id": customer, "pricelist_id": pl[0],
                                        "sale_order_template_id": o.ref("golive.qt_b2b"),
                                        "order_line": [(0, 0, {"product_id": espresso["id"], "product_uom_qty": QTY})]})
so = one("sale.order", [("id", "=", so_id)], ["name", "amount_untaxed", "amount_tax", "amount_total", "pricelist_id", "state"])
line = one("sale.order.line", [("order_id", "=", so_id)], ["price_unit", "discount", "price_subtotal", "tax_ids"])
list_price = espresso["lst_price"]
eff_unit = line["price_subtotal"] / QTY
exp_unit = round(list_price * 0.92, 2)
FLOW["so"] = so["name"]
rec("T-001", "Create B2B sales quotation", f"New quotation for {cust['name']} (template 'Offre B2B standard'), {QTY} x {espresso['name']}",
    f"Customer's pricelist Horeca; unit price = list {list_price:.2f} - 8% = {exp_unit:.2f}",
    f"{so['name']}: pricelist '{so['pricelist_id'][1]}', net unit {eff_unit:.2f}, untaxed {so['amount_untaxed']:.2f}, VAT {so['amount_tax']:.2f}",
    "Horeca" in so["pricelist_id"][1] and abs(eff_unit - exp_unit) < 0.011, evidence=f"sale.order {so['name']}")

# ---- T-002 confirm: stock reserved
o.button("sale.order", "action_confirm", [so_id])
pick = one("stock.picking", [("sale_id", "=", so_id)], ["id", "name", "state"])
mv = one("stock.move", [("picking_id", "=", pick["id"])], ["product_uom_qty", "quantity", "state"])
FLOW["delivery"] = pick["name"]
rec("T-002", "Confirm sales order", f"Confirm {so['name']}",
    f"Delivery created; available finished stock ({espresso['qty_available']:.0f}) reserved, rest waiting",
    f"{pick['name']} state '{pick['state']}', reserved {mv['quantity']:.0f} of {mv['product_uom_qty']:.0f}",
    abs(mv["quantity"] - min(espresso["qty_available"], QTY)) < 1e-6, evidence=f"stock.picking {pick['name']}")

# ---- T-003 replenishment: MO for finished goods, then PO for green coffee
run_cron("stock.ir_cron_scheduler_action")
mo = one("mrp.production", [("product_id", "=", espresso["id"]), ("state", "in", ("confirmed", "progress"))], ["id", "name", "product_qty", "origin", "state"])
run_cron("stock.ir_cron_scheduler_action")
green_v = product("GC-001")
po_line = one("purchase.order.line", [("product_id", "=", green["id"]), ("order_id.state", "in", ("draft", "sent", "to approve"))], ["order_id", "product_qty", "price_unit", "partner_id"])
FLOW["mo"] = mo and mo["name"]
FLOW["po"] = po_line and po_line["order_id"][1]
rec("T-003", "Shortage triggers replenishment", "Run the replenishment scheduler (reordering rules RC-01-1KG min 10/max 40, GC-001 min 300/max 600)",
    "MO for the finished blend, then an RFQ for green coffee to the main supplier",
    (f"MO {mo['name']} for {mo['product_qty']:.0f} units (origin {mo['origin']}); " if mo else "no MO; ") +
    (f"RFQ {po_line['order_id'][1]} {po_line['product_qty']:.0f} kg to {po_line['partner_id'][1]} at {po_line['price_unit']:.2f}/kg; forecast green after MO {green_v['virtual_available']:.1f} kg" if po_line else "no RFQ"),
    bool(mo and po_line), evidence=f"mrp.production {mo and mo['name']}; purchase.order {po_line and po_line['order_id'][1]}")

# ---- T-004 confirm + receive PO with a green lot
po_id = po_line["order_id"][0]
o.button("purchase.order", "button_confirm", [po_id])
po = one("purchase.order", [("id", "=", po_id)], ["name", "state", "amount_total", "partner_id"])
if po["state"] == "to approve":
    o.button("purchase.order", "button_approve", [po_id])
receipt = one("stock.picking", [("purchase_id", "=", po_id), ("state", "not in", ("done", "cancel"))], ["id", "name"])
rmove = one("stock.move", [("picking_id", "=", receipt["id"])], ["id", "product_uom_qty", "product_uom"])
new_lot = "GL-27-001-01"
lot_id = o.call("stock.lot", "create", {"name": new_lot, "product_id": green["id"]})
o.call("stock.move.line", "unlink", o.call("stock.move.line", "search", [("move_id", "=", rmove["id"])]))
o.call("stock.move", "write", [rmove["id"]], {"move_line_ids": [(0, 0, {"product_id": green["id"], "lot_id": lot_id, "quantity": rmove["product_uom_qty"],
                                                               "product_uom_id": rmove["product_uom"][0], "picking_id": receipt["id"],
                                                               "location_id": o.ref("stock.stock_location_suppliers"),
                                                               "location_dest_id": o.ref("golive.loc_green")})], "picked": True})
o.button("stock.picking", "button_validate", [receipt["id"]])
rdone = one("stock.picking", [("id", "=", receipt["id"])], ["state"])
lot_q = one("stock.quant", [("lot_id", "=", lot_id), ("location_id.usage", "=", "internal")], ["quantity", "location_id"])
FLOW["receipt"] = receipt["name"]
FLOW["green_lot_received"] = new_lot
rec("T-004", "Confirm and receive purchase order", f"Confirm {po['name']} ({po['amount_total']:.2f} EUR, under the 5,000 approval threshold), receive with lot {new_lot}",
    "Receipt done; green coffee lot recorded in WH/Stock/Café vert",
    f"{po['name']} '{po['state']}'; {receipt['name']} '{rdone['state']}'; lot {new_lot} {lot_q['quantity'] if lot_q else 0:.1f} kg in {lot_q['location_id'][1] if lot_q else '-'}",
    rdone["state"] == "done" and bool(lot_q), evidence=f"purchase.order {po['name']}; stock.picking {receipt['name']}; stock.lot {new_lot}")

# ---- N-007 then T-005 manufacturing with roast batch
mo_id = mo["id"]
o.button("mrp.production", "action_assign", [mo_id])
fin_lot = o.call("stock.lot", "create", {"name": f"RB-27-{mo_id:03d}", "product_id": espresso["id"]})
o.call("mrp.production", "write", [mo_id], {"lot_producing_ids": [(6, 0, [fin_lot])], "qty_producing": mo["product_qty"]})
o.button("mrp.production", "set_qty_producing", [mo_id])
raw = o.search_read("stock.move", [("raw_material_production_id", "=", mo_id)], ["id", "product_id", "product_uom_qty", "quantity"])
# operator weighs the green actually loaded in the roaster (UAT input): yield 83.2% instead of the 84% in the BoM
green_move = next(m for m in raw if m["product_id"][0] == green["id"])
actual_green = round(mo["product_qty"] * 1.0 / 0.832, 3)
gml = o.search_read("stock.move.line", [("move_id", "=", green_move["id"])], ["id", "quantity", "lot_id"])
if gml:
    extra = actual_green - sum(m["quantity"] for m in gml)
    o.call("stock.move.line", "write", [gml[0]["id"]], {"quantity": gml[0]["quantity"] + extra})
o.call("stock.move", "write", [m["id"] for m in raw], {"picked": True})
err = expect_fault(lambda: o.call("mrp.production", "button_mark_done", [mo_id]))
st = one("mrp.production", [("id", "=", mo_id)], ["state"])["state"]
rec("N-007", "Complete roast MO without green coffee lot", f"Mark {mo['name']} as done before any roast batch exists",
    "Blocked by roast_batch validation", f"Blocked: \"{(err or 'no error')[:150]}\"; MO state '{st}'",
    bool(err) and "roast batch" in (err or "").lower() and st != "done", evidence=f"mrp.production {mo['name']}")

o.button("mrp.production", "action_create_roast_batch", [mo_id])
batch = one("roast.batch", [("production_id", "=", mo_id)], ["id", "name", "green_lot_id", "supplier_id", "qty_in_kg", "qty_out_kg",
                                                              "yield_pct", "loss_pct", "expected_yield_pct", "batch_cost", "cost_impact", "machine_id", "green_cost_per_kg"])
drive(o.button("mrp.production", "button_mark_done", [mo_id]))   # consumption warning: actual > BoM, confirmed
mo_done = one("mrp.production", [("id", "=", mo_id)], ["state", "lot_producing_ids"])
batch = one("roast.batch", [("id", "=", batch["id"])], ["name", "green_lot_id", "supplier_id", "qty_in_kg", "qty_out_kg", "yield_pct", "loss_pct",
                                                        "expected_yield_pct", "batch_cost", "cost_impact", "machine_id", "finished_lot_id", "green_cost_per_kg"])
FLOW["batch"] = batch
fin = product("RC-01-1KG")
rec("T-005", "Complete manufacturing order", f"Open roast batch from {mo['name']} (prefilled from consumed moves), mark done",
    "Finished lot in stock; roast batch with green lot, supplier, yield, loss and cost",
    f"MO '{mo_done['state']}'; {batch['name']}: lot {batch['green_lot_id'][1]} from {batch['supplier_id'][1] if batch['supplier_id'] else '?'}, "
    f"{batch['qty_in_kg']:.3f} kg in / {batch['qty_out_kg']:.3f} kg out, yield {batch['yield_pct']:.1f}% (expected {batch['expected_yield_pct']:.0f}%), "
    f"cost {batch['batch_cost']:.2f}, impact {batch['cost_impact']:.2f} EUR; finished on hand {fin['qty_available']:.0f}",
    mo_done["state"] == "done" and bool(batch["green_lot_id"]) and batch["yield_pct"] > 0, evidence=f"roast.batch {batch['name']}; stock.lot {batch['finished_lot_id'] and batch['finished_lot_id'][1]}")

# ---- delivery (needed for T-006/T-011)
o.button("stock.picking", "action_assign", [pick["id"]])
dmv = o.search_read("stock.move", [("picking_id", "=", pick["id"])], ["id", "quantity", "product_uom_qty"])
o.call("stock.move", "write", [m["id"] for m in dmv], {"picked": True})
FLOW["delivery_wizards"] = drive(o.button("stock.picking", "button_validate", [pick["id"]]))
dl = one("stock.picking", [("id", "=", pick["id"])], ["state", "name"])
FLOW["delivery_state"] = dl["state"]
dlots = o.search_read("stock.move.line", [("picking_id", "=", pick["id"])], ["lot_id", "quantity"])
FLOW["delivered_lots"] = [(m["lot_id"][1] if m["lot_id"] else None, m["quantity"]) for m in dlots]

# ---- T-006 invoice with Belgian VAT and fiscal position
ctx_inv = {"active_model": "sale.order", "active_ids": [so_id], "active_id": so_id}
adv = o.call("sale.advance.payment.inv", "create", {"advance_payment_method": "delivered"}, context=ctx_inv)
o.button("sale.advance.payment.inv", "create_invoices", [adv], context=ctx_inv)
inv_id = o.call("account.move", "search", [("invoice_origin", "=", so["name"]), ("move_type", "=", "out_invoice")], limit=1)[0]
o.button("account.move", "action_post", [inv_id])
inv = one("account.move", [("id", "=", inv_id)], ["name", "amount_untaxed", "amount_tax", "amount_total", "fiscal_position_id", "state", "invoice_date_due"])
itax = o.search_read("account.move.line", [("move_id", "=", inv_id), ("display_type", "=", "product")], ["tax_ids"])
tax_ids = sorted({t for l in itax for t in l["tax_ids"]})
tax_names = sorted(x["name"] for x in o.search_read("account.tax", [("id", "in", tax_ids)], ["name"]))
FLOW["invoice"] = inv["name"]
rec("T-006", "Validate customer invoice", f"Create invoice from {so['name']} (delivered qty) and post",
    "6% Belgian VAT on coffee; fiscal position Domestic; amounts consistent",
    f"{inv['name']} posted: untaxed {inv['amount_untaxed']:.2f} + VAT {inv['amount_tax']:.2f} = {inv['amount_total']:.2f}; taxes {tax_names}; "
    f"fiscal position '{inv['fiscal_position_id'][1] if inv['fiscal_position_id'] else '-'}'",
    inv["state"] == "posted" and tax_names == ["6%"] and abs(inv["amount_tax"] - round(inv["amount_untaxed"] * .06, 2)) < .02
    and bool(inv["fiscal_position_id"]) and "Domestic" in inv["fiscal_position_id"][1], evidence=f"account.move {inv['name']}")

# ---- T-007 Peppol (demo mode = simulated)
wiz = o.call("account.move.send.wizard", "create", {"move_id": inv_id}, context={"active_model": "account.move", "active_ids": [inv_id]})
wz = one("account.move.send.wizard", [("id", "=", wiz)], ["sending_methods"])
send_err = expect_fault(lambda: o.button("account.move.send.wizard", "action_send_and_print", [wiz], allow_fallback_pdf=True))
for _ in range(3):
    run_cron("account_peppol.ir_cron_peppol_get_message_status")
    time.sleep(1)
pinv = one("account.move", [("id", "=", inv_id)], ["peppol_move_state", "peppol_message_uuid", "ubl_cii_xml_id"])
xml_ok = bool(pinv.get("ubl_cii_xml_id"))
FLOW["peppol"] = {"state": pinv["peppol_move_state"], "uuid": pinv["peppol_message_uuid"], "ubl": xml_ok}
rec("T-007", "Send structured invoice via Peppol", f"Send & Print {inv['name']} with method(s) {wz['sending_methods']}",
    "Demo mode: exchange completes and is labelled SIMULATED (test mode = real test-network exchange, not available in this workspace)",
    f"SIMULATED exchange: Peppol state '{pinv['peppol_move_state']}', message {pinv['peppol_message_uuid']}, UBL BIS 3 XML attached: {xml_ok}"
    + (f"; error: {send_err[:120]}" if send_err else ""),
    pinv["peppol_move_state"] in ("processing", "done") and xml_ok, evidence=f"account.move {inv['name']} (Peppol tab)",
    issue="Demo mode only" , resolution="Repeat in test mode on the Docker install (account_peppol.edi.mode=test before registration)")

# ---- T-008 CODA
rec("T-008", "Import CODA file", "Import a CODA bank statement", "Bank transactions imported",
    "Not run in Environment A: Belgian CODA import (l10n_be_coda) is not in Odoo 19.0 Community (checked in the source tree). "
    "Run in Environment B (Enterprise trial) or with the OCA module account_statement_import_coda (branch 19.0 exists).",
    False, env="B", status="NOT RUN", issue="Edition", resolution="Week 4: Enterprise trial window")

# ---- T-009 payment
pw = o.call("account.payment.register", "create", {"journal_id": o.call("account.journal", "search", [("type", "=", "bank")], limit=1)[0]},
            context={"active_model": "account.move", "active_ids": [inv_id]})
o.button("account.payment.register", "action_create_payments", [pw], context={"active_model": "account.move", "active_ids": [inv_id]})
paid = one("account.move", [("id", "=", inv_id)], ["payment_state", "amount_residual"])
rec("T-009", "Reconcile payment", f"Register the customer's bank payment against {inv['name']}",
    "Invoice status = paid", f"payment_state '{paid['payment_state']}', residual {paid['amount_residual']:.2f}",
    paid["payment_state"] in ("paid", "in_payment") and paid["amount_residual"] == 0,
    evidence=f"account.move {inv['name']}",
    issue="" if paid["payment_state"] == "paid" else "Community shows 'in payment' until a bank statement line is matched",
    resolution="" if paid["payment_state"] == "paid" else "Statement matching = CODA flow in Env B")

# ---- T-010 re-run migration
before = {m: o.call(m, "search_count", []) for m in ("res.partner", "product.template", "stock.lot", "account.move")}
qty_before = {q["product_id"][1]: q["quantity"] for q in o.call("stock.quant", "read_group", [("location_id.usage", "=", "internal")], ["quantity:sum"], ["product_id"])}
proc = subprocess.run([sys.executable, str(ROOT / "migration" / "pipeline.py")], capture_output=True, text=True, env={**__import__("os").environ})
after = {m: o.call(m, "search_count", []) for m in before}
qty_after = {q["product_id"][1]: q["quantity"] for q in o.call("stock.quant", "read_group", [("location_id.usage", "=", "internal")], ["quantity:sum"], ["product_id"])}
stock_changed = [k for k in set(qty_before) | set(qty_after) if abs(qty_before.get(k, 0) - qty_after.get(k, 0)) > 1e-6]
summ = json.loads((ROOT / "output" / "summary.json").read_text())
created = sum(v["created"] for v in summ["odoo_stats"].values())
rec("T-010", "Re-run migration", "Run migration/pipeline.py again on the same files, AFTER the flow has moved stock",
    "No duplicate records created (idempotency) and no live stock overwritten",
    f"created {created}; record counts before = after ({after}); products whose stock changed: {len(stock_changed)}",
    created == 0 and before == after and not stock_changed, evidence="output/import_summary.md, output/runs/",
    issue="I-01 (first UAT run): re-running reset 4 live quants to the opening count",
    resolution="Opening stock now loaded once; --reload-stock only before go-live; --no-update after go-live")

# ---- T-011 trace delivered lot back to green lot and supplier
chain = []
for lot_name, q in FLOW["delivered_lots"]:
    if not lot_name:
        continue
    lot = one("stock.lot", [("name", "=", lot_name), ("product_id", "=", espresso["id"])], ["id"])
    b = one("roast.batch", [("finished_lot_id", "=", lot["id"])], ["name", "green_lot_id", "supplier_id", "production_id"])
    if b:
        chain.append(f"{dl['name']} lot {lot_name} ({q:.0f}) -> {b['production_id'][1]} -> {b['name']} -> green lot {b['green_lot_id'][1]} -> {b['supplier_id'][1] if b['supplier_id'] else 'supplier ?'}")
    else:
        chain.append(f"{dl['name']} lot {lot_name} ({q:.0f}) -> opening stock (migrated, pre-go-live roast)")
FLOW["trace"] = chain
rec("T-011", "Trace a delivered lot back", f"From delivery {dl['name']} follow lot -> MO -> roast batch -> green lot -> supplier",
    "Full chain visible", f"Delivery {dl['state']}: " + " | ".join(chain), dl["state"] == "done" and any("green lot" in c for c in chain),
    evidence="roast.batch, stock.lot traceability")

rec("T-012", "Produce Belgian VAT return", "Generate the periodic VAT declaration / Intervat XML", "Report generated / exported",
    "Not run in Environment A: Belgian tax report export is Enterprise (Accounting reports). To run in Environment B.",
    False, env="B", status="NOT RUN", issue="Edition", resolution="Week 4: Enterprise trial window")

# =========================================================================== negative tests from the migration run
rej = list(csv.DictReader((ROOT / "output" / "rejected.csv").open(encoding="utf-8-sig")))
dups = list(csv.DictReader((ROOT / "output" / "duplicates.csv").open(encoding="utf-8-sig")))


def rej_rows(rules):
    return [r for r in rej if r["rule"] in rules]


r1 = rej_rows({"vat_checksum", "vat_format"})
rec("N-001", "Import customer with invalid VAT number", "Pipeline on customers_old.xlsx", "Rejected and listed in rejected.csv",
    f"{len(r1)} rejected: " + ", ".join(f"{r['key']} {r['value']}" for r in r1[:4]), bool(r1), evidence="output/rejected.csv")
r2 = rej_rows({"partner_missing", "partner_rejected"})
rec("N-002", "Import invoice for missing customer/supplier", "Pipeline on open_invoices.xlsx", "Rejected (referential integrity)",
    f"{len(r2)} rejected: " + ", ".join(f"{r['key']} -> {r['value']} ({r['rule']})" for r in r2), bool(r2), evidence="output/rejected.csv")

# N-003 insufficient stock
acc = next(p for p in o.search_read("product.product", [("default_code", "=like", "CAP-%"), ("sale_ok", "=", True)],
                                    ["id", "name", "qty_available", "default_code"], order="default_code") if p["qty_available"] > 0)
so2 = o.call("sale.order", "create", {"partner_id": customer, "order_line": [(0, 0, {"product_id": acc["id"], "product_uom_qty": acc["qty_available"] + 5})]})
o.button("sale.order", "action_confirm", [so2])
p2 = one("stock.picking", [("sale_id", "=", so2)], ["id", "name", "state"])
o.button("stock.picking", "action_assign", [p2["id"]])
m2 = o.search_read("stock.move", [("picking_id", "=", p2["id"])], ["id", "quantity", "product_uom_qty"])
o.call("stock.move", "write", [m["id"] for m in m2], {"picked": True})
wizards = drive(o.button("stock.picking", "button_validate", [p2["id"]]))
wizmodel = ", ".join(wizards) or "none"
bo = one("stock.picking", [("backorder_id", "=", p2["id"])], ["name", "state"])
p2s = one("stock.picking", [("id", "=", p2["id"])], ["state"])
rec("N-003", "Confirm delivery with insufficient stock", f"Order {acc['qty_available'] + 5:.0f} x {acc['name']} with {acc['qty_available']:.0f} on hand; validate delivery",
    "Blocked / backorder", f"Validation opened '{wizmodel}'; shipped available qty ({p2s['state']}); backorder {bo['name'] if bo else '-'} '{bo['state'] if bo else ''}' for the rest",
    bool(bo), evidence=f"stock.picking {p2['name']} / {bo['name'] if bo else ''}")

r4 = rej_rows({"uom_unknown"})
rec("N-004", "Product with unknown unit of measure", "Pipeline on products_old.xlsx", "Rejected",
    f"{len(r4)} rejected: " + ", ".join(f"{r['key']} '{r['value']}'" for r in r4), bool(r4), evidence="output/rejected.csv")
r5 = [r for r in rej_rows({"tax_rate_not_be"}) if r["entity"] == "open_invoices"]
rec("N-005", "Invoice with invalid tax rate", "Pipeline on open_invoices.xlsx", "Rejected",
    f"{len(r5)} rejected: " + ", ".join(f"{r['key']} {r['value']}" for r in r5), bool(r5), evidence="output/rejected.csv")
rec("N-006", "Duplicate migration record", "Pipeline on customers/suppliers with duplicate VAT and look-alike names", "Merged or flagged, not duplicated",
    f"{len(dups)} merged ({sum(1 for d in dups if d['method'].startswith('exact'))} exact VAT, {sum(1 for d in dups if d['method'].startswith('fuzzy'))} fuzzy); "
    f"T-010 re-run created 0 records", bool(dups) and created == 0, evidence="output/duplicates.csv")

# =========================================================================== write
out = ROOT / "output"
order = [f"T-{i:03d}" for i in range(1, 13)] + [f"N-{i:03d}" for i in range(1, 8)]
RESULTS.sort(key=lambda r: order.index(r["id"]))
(out / "uat_results.json").write_text(json.dumps({"env": ENV, "odoo_version": VER, "db": cfg["odoo"]["db"], "flow": FLOW, "results": RESULTS},
                                                 indent=2, ensure_ascii=False, default=str), encoding="utf-8")
md = ["# UAT results (generated by uat/run_uat.py)", "", f"Environment {ENV} · Odoo {VER} Community · database `{cfg['odoo']['db']}` · {datetime.now():%Y-%m-%d %H:%M}", "",
      "| ID | Scenario | Expected | Actual | Result | Env |", "|---|---|---|---|---|---|"]
md += [f"| {r['id']} | {r['scenario']} | {r['expected']} | {r['actual']} | **{r['result']}** | {r['env']} |" for r in RESULTS]
cnt = {k: sum(1 for r in RESULTS if r["result"] == k) for k in ("PASS", "FAIL", "NOT RUN")}
md += ["", f"**{cnt['PASS']} passed · {cnt['FAIL']} failed · {cnt['NOT RUN']} not run (Environment B)**", ""]
(out / "uat_results.md").write_text("\n".join(md), encoding="utf-8")
print(cnt)
