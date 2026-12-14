from odoo import api, fields, models
from odoo.exceptions import ValidationError


class RoastBatch(models.Model):
    _name = "roast.batch"
    _description = "Roast batch"
    _inherit = ["mail.thread"]
    _order = "roast_date desc, id desc"
    _check_company_auto = True

    name = fields.Char("Batch", required=True, copy=False, readonly=True, default="New", index=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    production_id = fields.Many2one("mrp.production", "Manufacturing order", required=True, ondelete="cascade",
                                    index=True, check_company=True, tracking=True)
    product_id = fields.Many2one(related="production_id.product_id", store=True, string="Roasted product")
    finished_lot_id = fields.Many2one("stock.lot", "Finished lot", compute="_compute_finished_lot", store=True, index=True)
    green_lot_id = fields.Many2one("stock.lot", "Green coffee lot", tracking=True, index=True, check_company=True,
                                   domain="[('product_id.roast_tracked', '=', False)]")
    green_product_id = fields.Many2one(related="green_lot_id.product_id", store=True, string="Green coffee")
    supplier_id = fields.Many2one("res.partner", "Supplier", compute="_compute_supplier", store=True, readonly=False,
                                  help="Taken from the receipt of the green lot; can be corrected by hand.")
    machine_id = fields.Many2one("mrp.workcenter", "Roaster", check_company=True)
    roast_date = fields.Datetime("Roasted on", default=fields.Datetime.now, required=True)
    qty_in_kg = fields.Float("Green in (kg)", digits=(16, 3), tracking=True)
    qty_out_kg = fields.Float("Roasted out (kg)", digits=(16, 3), tracking=True)
    expected_yield_pct = fields.Float("Expected yield (%)", digits=(5, 2),
                                      compute="_compute_expected_yield", store=True, readonly=False)
    yield_pct = fields.Float("Yield (%)", digits=(5, 2), compute="_compute_kpis", store=True, aggregator="avg")
    loss_pct = fields.Float("Roast loss (%)", digits=(5, 2), compute="_compute_kpis", store=True, aggregator="avg")
    yield_gap_pct = fields.Float("Yield vs expected (pts)", digits=(5, 2), compute="_compute_kpis", store=True, aggregator="avg")
    green_cost_per_kg = fields.Monetary("Green cost / kg", compute="_compute_cost_per_kg", store=True, readonly=False)
    batch_cost = fields.Monetary("Batch cost", compute="_compute_kpis", store=True)
    cost_impact = fields.Monetary("Cost impact vs expected", compute="_compute_kpis", store=True,
                                  help="(expected yield - actual yield) x green kg in x green cost per kg. "
                                       "Positive = money lost to extra roasting loss.")
    notes = fields.Text()

    _qty_in_positive = models.Constraint("CHECK(qty_in_kg >= 0 AND qty_out_kg >= 0)", "Quantities cannot be negative.")

    # ------------------------------------------------------------------ computes
    @api.depends("production_id.lot_producing_ids")
    def _compute_finished_lot(self):
        for b in self:
            b.finished_lot_id = b.production_id.lot_producing_ids[:1]

    @api.depends("production_id.product_id")
    def _compute_expected_yield(self):
        for b in self:
            b.expected_yield_pct = b.production_id.product_id.product_tmpl_id.roast_expected_yield or 84.0

    @api.depends("green_lot_id")
    def _compute_supplier(self):
        MoveLine = self.env["stock.move.line"]
        for b in self:
            partner = False
            if b.green_lot_id:
                ml = MoveLine.search([("lot_id", "=", b.green_lot_id.id), ("state", "=", "done"),
                                      ("location_id.usage", "=", "supplier")], order="date", limit=1)
                picking = ml.picking_id or ml.move_id.picking_id
                partner = (picking.partner_id or ml.move_id.purchase_line_id.order_id.partner_id).commercial_partner_id
            b.supplier_id = partner or b.supplier_id

    @api.depends("green_product_id")
    def _compute_cost_per_kg(self):
        for b in self:
            prod = b.green_product_id
            cost = prod.standard_price if prod else 0.0
            # standard_price is per product UoM; convert to per kg when the UoM is not kg
            kg = self.env.ref("uom.product_uom_kgm", raise_if_not_found=False)
            if prod and kg and prod.uom_id != kg:
                cost = prod.uom_id._compute_price(cost, kg)
            b.green_cost_per_kg = cost

    @api.depends("qty_in_kg", "qty_out_kg", "expected_yield_pct", "green_cost_per_kg")
    def _compute_kpis(self):
        for b in self:
            if b.qty_in_kg:
                b.yield_pct = 100.0 * b.qty_out_kg / b.qty_in_kg
                b.loss_pct = 100.0 - b.yield_pct
            else:
                b.yield_pct = b.loss_pct = 0.0
            b.yield_gap_pct = b.yield_pct - b.expected_yield_pct if b.qty_in_kg else 0.0
            b.batch_cost = b.qty_in_kg * b.green_cost_per_kg
            b.cost_impact = (b.expected_yield_pct - b.yield_pct) / 100.0 * b.qty_in_kg * b.green_cost_per_kg if b.qty_in_kg else 0.0

    # ------------------------------------------------------------------ rules
    @api.constrains("qty_in_kg", "qty_out_kg")
    def _check_out_not_above_in(self):
        for b in self:
            if b.qty_in_kg and b.qty_out_kg > b.qty_in_kg:
                raise ValidationError(self.env._("%(b)s: roasted weight (%(o)s kg) cannot exceed green weight (%(i)s kg).",
                                                 b=b.name, o=b.qty_out_kg, i=b.qty_in_kg))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("roast.batch") or "New"
        return super().create(vals_list)

    # ------------------------------------------------------------------ helpers
    @api.model
    def _prefill_from_production(self, production):
        """Default values read from the MO: green lot and kg actually consumed, kg produced, roaster."""
        kg = self.env.ref("uom.product_uom_kgm")
        green_moves = production.move_raw_ids.filtered(
            lambda m: m.product_id.tracking == "lot" and not m.product_id.roast_tracked
            and kg in (m.product_id.uom_id, m.product_id.uom_id.relative_uom_id))
        qty_in, per_lot = 0.0, {}
        for m in green_moves:
            qty_in += m.product_uom._compute_quantity(m.quantity or m.product_uom_qty, kg)
            for ml in m.move_line_ids.filtered("lot_id"):
                per_lot[ml.lot_id] = per_lot.get(ml.lot_id, 0.0) + ml.quantity
        # main green lot = the lot that supplied most of the roast; all lots stay visible on the MO moves
        lot = max(per_lot, key=per_lot.get) if per_lot else self.env["stock.lot"]
        weight = production.product_id.weight or 0.0
        qty_out = (production.qty_producing or production.product_qty) * weight
        return {
            "production_id": production.id,
            "company_id": production.company_id.id,
            "green_lot_id": lot.id,
            "qty_in_kg": round(qty_in, 3),
            "qty_out_kg": round(qty_out, 3),
            "machine_id": production.workorder_ids.workcenter_id[:1].id or production.bom_id.operation_ids.workcenter_id[:1].id,
        }
