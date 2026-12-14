from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    roast_tracked = fields.Boolean(
        "Roasted coffee",
        help="Manufacturing orders for this product need a roast batch (green lot, kg in/out) before they can be marked done.",
    )
    roast_expected_yield = fields.Float(
        "Expected roast yield (%)", default=84.0,
        help="Roasted kg out per 100 kg of green coffee in. Used to compute the cost impact of each batch.",
    )
