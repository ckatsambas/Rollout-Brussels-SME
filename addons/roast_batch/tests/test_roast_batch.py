from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install", "roast_batch")
class TestRoastBatch(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # work orders (the roaster operation) need the "Work Orders" setting, as in production
        cls.env.user.group_ids += cls.env.ref("mrp.group_mrp_routings")
        cls.kg = cls.env.ref("uom.product_uom_kgm")
        cls.unit = cls.env.ref("uom.product_uom_unit")
        cls.stock = cls.env.ref("stock.warehouse0").lot_stock_id
        cls.supplier = cls.env["res.partner"].create({"name": "Green Beans Antwerp NV (test)"})
        cls.green = cls.env["product.product"].create({
            "name": "Green test Brazil", "type": "consu", "is_storable": True, "tracking": "lot",
            "uom_id": cls.kg.id, "standard_price": 7.40,
        })
        cls.roasted = cls.env["product.product"].create({
            "name": "Espresso Blend 1 kg (test)", "type": "consu", "is_storable": True, "tracking": "lot",
            "uom_id": cls.unit.id, "weight": 1.0, "roast_tracked": True, "roast_expected_yield": 85.0,
        })
        cls.roaster = cls.env["mrp.workcenter"].create({"name": "Roaster T1 (test)"})
        cls.bom = cls.env["mrp.bom"].create({
            "product_tmpl_id": cls.roasted.product_tmpl_id.id, "product_qty": 1, "type": "normal",
            "bom_line_ids": [Command.create({"product_id": cls.green.id, "product_qty": 1.19, "product_uom_id": cls.kg.id})],
            "operation_ids": [Command.create({"name": "Roast", "workcenter_id": cls.roaster.id, "time_cycle_manual": 15})],
        })

    # ------------------------------------------------------------------ helpers
    def _receive_green(self, lot_name, qty):
        """Receive green coffee from the supplier so the lot has a real incoming move."""
        picking_type = self.env.ref("stock.picking_type_in")
        lot = self.env["stock.lot"].create({"name": lot_name, "product_id": self.green.id})
        picking = self.env["stock.picking"].create({
            "picking_type_id": picking_type.id, "partner_id": self.supplier.id,
            "location_id": self.env.ref("stock.stock_location_suppliers").id, "location_dest_id": self.stock.id,
            "move_ids": [Command.create({
                "product_id": self.green.id, "product_uom_qty": qty, "product_uom": self.kg.id,
                "location_id": self.env.ref("stock.stock_location_suppliers").id, "location_dest_id": self.stock.id,
            })],
        })
        picking.action_confirm()
        picking.move_ids.move_line_ids.unlink()
        picking.move_ids.write({"move_line_ids": [Command.create({
            "product_id": self.green.id, "lot_id": lot.id, "quantity": qty, "product_uom_id": self.kg.id, "picking_id": picking.id,
            "location_id": picking.location_id.id, "location_dest_id": self.stock.id,
        })]})
        picking.move_ids.picked = True
        picking.button_validate()
        return lot

    def _mo(self, qty=10):
        f = Form(self.env["mrp.production"])
        f.product_id = self.roasted
        f.bom_id = self.bom
        f.product_qty = qty
        mo = f.save()
        mo.action_confirm()
        mo.action_assign()
        mo.lot_producing_ids = self.env["stock.lot"].create({"name": f"RB-TEST-{mo.id}", "product_id": self.roasted.id})
        mo.qty_producing = qty
        mo.set_qty_producing()
        mo.move_raw_ids.picked = True
        return mo

    # ------------------------------------------------------------------ tests
    def test_01_kpis_match_the_brief_example(self):
        """100 kg in, 84 kg out, expected 85% -> yield 84, loss 16, impact = 1 pt x 100 kg x cost."""
        lot = self._receive_green("GL-T-01", 200)
        mo = self._mo()
        batch = self.env["roast.batch"].create({
            "production_id": mo.id, "green_lot_id": lot.id, "qty_in_kg": 100, "qty_out_kg": 84, "expected_yield_pct": 85,
        })
        self.assertAlmostEqual(batch.yield_pct, 84.0)
        self.assertAlmostEqual(batch.loss_pct, 16.0)
        self.assertAlmostEqual(batch.yield_gap_pct, -1.0)
        self.assertAlmostEqual(batch.green_cost_per_kg, 7.40)
        self.assertAlmostEqual(batch.batch_cost, 740.0)
        self.assertAlmostEqual(batch.cost_impact, 7.40, places=2)
        self.assertTrue(batch.name.startswith("RB/"))

    def test_02_supplier_comes_from_green_lot_receipt(self):
        lot = self._receive_green("GL-T-02", 60)
        batch = self.env["roast.batch"].create({"production_id": self._mo().id, "green_lot_id": lot.id, "qty_in_kg": 10, "qty_out_kg": 8.4})
        self.assertEqual(batch.supplier_id, self.supplier)

    def test_03_mo_blocked_without_batch(self):
        """N-007: roasted MO cannot be marked done without a batch naming the green lot."""
        self._receive_green("GL-T-03", 60)
        mo = self._mo()
        with self.assertRaises(UserError):
            mo.button_mark_done()
        self.assertNotEqual(mo.state, "done")

    def test_04_mo_done_with_prefilled_batch(self):
        """T-005: the prefilled batch reads the consumed lot and kg from the MO; MO then completes."""
        lot = self._receive_green("GL-T-04", 60)
        mo = self._mo(10)
        mo.action_create_roast_batch()
        batch = mo.roast_batch_ids
        self.assertEqual(len(batch), 1)
        self.assertEqual(batch.green_lot_id, lot)
        self.assertAlmostEqual(batch.qty_in_kg, 11.9, places=3)
        self.assertAlmostEqual(batch.qty_out_kg, 10.0, places=3)
        self.assertEqual(batch.machine_id, self.roaster)
        mo.button_mark_done()
        self.assertEqual(mo.state, "done")
        self.assertEqual(batch.finished_lot_id, mo.lot_producing_ids)
        self.assertIn(batch, batch.finished_lot_id.roast_batch_ids)
        self.assertIn(batch, lot.green_roast_batch_ids)

    def test_05_non_roasted_mo_not_blocked(self):
        other = self.env["product.product"].create({"name": "Gift box", "type": "consu", "is_storable": True})
        bom = self.env["mrp.bom"].create({"product_tmpl_id": other.product_tmpl_id.id, "product_qty": 1,
                                          "bom_line_ids": [Command.create({"product_id": self.green.id, "product_qty": 0.25})]})
        self._receive_green("GL-T-05", 10)
        f = Form(self.env["mrp.production"]); f.product_id = other; f.bom_id = bom; f.product_qty = 2
        mo = f.save(); mo.action_confirm(); mo.action_assign()
        mo.qty_producing = 2; mo.set_qty_producing(); mo.move_raw_ids.picked = True
        mo.button_mark_done()
        self.assertEqual(mo.state, "done")

    def test_06_out_cannot_exceed_in(self):
        lot = self._receive_green("GL-T-06", 10)
        with self.assertRaises(ValidationError):
            self.env["roast.batch"].create({"production_id": self._mo().id, "green_lot_id": lot.id, "qty_in_kg": 10, "qty_out_kg": 11})
