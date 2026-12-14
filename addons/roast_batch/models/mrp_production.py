from odoo import api, fields, models
from odoo.exceptions import UserError


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    roast_batch_ids = fields.One2many("roast.batch", "production_id", string="Roast batches")
    roast_batch_count = fields.Integer(compute="_compute_roast_batch_count")
    is_roast = fields.Boolean(related="product_id.product_tmpl_id.roast_tracked", string="Roasted product")

    @api.depends("roast_batch_ids")
    def _compute_roast_batch_count(self):
        for mo in self:
            mo.roast_batch_count = len(mo.roast_batch_ids)

    def _button_mark_done_sanity_checks(self):
        """A roasted-coffee MO needs a roast batch that names its green coffee lot (food-safety traceability)."""
        for mo in self.filtered("is_roast"):
            if not mo.roast_batch_ids.filtered("green_lot_id"):
                raise UserError(self.env._(
                    "%(mo)s cannot be marked as done: roasted coffee needs a roast batch with its green coffee lot.\n"
                    "Use the 'Roast batch' button, check the weights and save, then mark as done.", mo=mo.name))
        return super()._button_mark_done_sanity_checks()

    def action_create_roast_batch(self):
        self.ensure_one()
        batch = self.roast_batch_ids[:1] or self.env["roast.batch"].create(self.env["roast.batch"]._prefill_from_production(self))
        return {
            "type": "ir.actions.act_window", "res_model": "roast.batch", "res_id": batch.id,
            "view_mode": "form", "target": "current", "name": self.env._("Roast batch"),
        }

    def action_view_roast_batches(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("roast_batch.action_roast_batch")
        action["domain"] = [("production_id", "=", self.id)]
        action["context"] = {"default_production_id": self.id}
        return action
