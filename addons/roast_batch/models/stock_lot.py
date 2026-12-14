from odoo import fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    roast_batch_ids = fields.One2many("roast.batch", "finished_lot_id", string="Roast batches (as finished lot)")
    green_roast_batch_ids = fields.One2many("roast.batch", "green_lot_id", string="Roast batches (as green lot)")
