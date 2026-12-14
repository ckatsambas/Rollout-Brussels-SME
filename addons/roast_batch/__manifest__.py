{
    "name": "Roast Batch Traceability",
    "summary": "Roasting yield, loss and cost impact per roast, linked to the green coffee lot and supplier",
    "description": """
Roast Batch Traceability (Rollout-Brussels-SME, P-06)
=================================================
Built only for the gap left by standard Odoo (see docs/D2_fit_gap.md):

* standard Odoo already traces lots green coffee -> manufacturing order -> finished lot -> delivery;
* this module adds the roast batch record: green lot + supplier, kg in/out, yield and loss %,
  batch cost and the cost impact versus the expected yield, with list/pivot/graph and a PDF report;
* a roasted-coffee manufacturing order cannot be marked done without a batch that names its green lot.
""",
    "version": "19.0.1.0.0",
    "category": "Manufacturing/Manufacturing",
    "author": "Christos Katsampas",
    "license": "LGPL-3",
    "depends": ["mrp", "purchase_stock"],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_sequence.xml",
        "views/roast_batch_views.xml",
        "views/mrp_production_views.xml",
        "views/product_template_views.xml",
        "report/roast_batch_report.xml",
    ],
    "installable": True,
    "application": False,
}
