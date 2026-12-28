# -*- coding: utf-8 -*-
from odoo.fields import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestPushRuleOperationType(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env['stock.warehouse'].search(
            [('company_id', '=', cls.env.company.id)], limit=1)
        cls.stock_loc = cls.warehouse.lot_stock_id
        cls.supplier_loc = cls.env.ref('stock.stock_location_suppliers')
        cls.receipts_type = cls.warehouse.in_type_id
        cls.internal_type = cls.warehouse.int_type_id
        cls.product = cls.env['product.product'].create({
            'name': 'Push Filter Product',
            'is_storable': True,
            'uom_id': cls.env.ref('uom.product_uom_unit').id,
        })
        cls.loc_src = cls.env['stock.location'].create({
            'name': 'PushSrc', 'usage': 'internal',
            'location_id': cls.stock_loc.id,
        })
        cls.loc_dst = cls.env['stock.location'].create({
            'name': 'PushDst', 'usage': 'internal',
            'location_id': cls.stock_loc.id,
        })
        cls.loc_dst2 = cls.env['stock.location'].create({
            'name': 'PushDst2', 'usage': 'internal',
            'location_id': cls.stock_loc.id,
        })
        cls.route = cls.env['stock.route'].create({'name': 'Push Filter Route'})
        cls.rule = cls.env['stock.rule'].create({
            'name': 'Src to Dst push',
            'route_id': cls.route.id,
            'action': 'push',
            'location_src_id': cls.loc_src.id,
            'location_dest_id': cls.loc_dst.id,
            'picking_type_id': cls.internal_type.id,
            'auto': 'manual',
            'trigger_picking_type_id': cls.receipts_type.id,
        })
        # push kuralları ürün rotası üzerinden bulunur
        cls.product.write({'route_ids': [Command.link(cls.route.id)]})

    def _do_move(self, picking_type, src, dst, qty=1.0):
        move = self.env['stock.move'].create({
            'name': 'push filter test',
            'product_id': self.product.id,
            'product_uom': self.product.uom_id.id,
            'product_uom_qty': qty,
            'location_id': src.id,
            'location_dest_id': dst.id,
            'picking_type_id': picking_type.id,
        })
        move._action_confirm()
        move._action_assign()
        move.picked = True
        move._action_done()
        return move

    def test_matching_picking_type_creates_push(self):
        """Receipts hareketi, trigger=receipts kuralını çalıştırır."""
        move = self._do_move(self.receipts_type, self.supplier_loc, self.loc_src)
        pushed = move.move_dest_ids
        self.assertEqual(len(pushed), 1)
        self.assertEqual(pushed.location_id, self.loc_src)
        self.assertEqual(pushed.location_dest_id, self.loc_dst)

    def test_mismatched_picking_type_skips_rule(self):
        """Internal hareketi trigger=receipts kuralını çalıştırmaz."""
        self.env['stock.quant']._update_available_quantity(
            self.product, self.stock_loc, 10)
        move = self._do_move(self.internal_type, self.stock_loc, self.loc_src)
        self.assertFalse(move.move_dest_ids)
        self.assertEqual(move.location_dest_id, self.loc_src)

    def test_empty_trigger_keeps_standard_behavior(self):
        """Tetikleyici boşsa her operasyon türü kuralı çalıştırır."""
        self.rule.trigger_picking_type_id = False
        self.env['stock.quant']._update_available_quantity(
            self.product, self.stock_loc, 10)
        move = self._do_move(self.internal_type, self.stock_loc, self.loc_src)
        self.assertEqual(len(move.move_dest_ids), 1)
        self.assertEqual(move.move_dest_ids.location_dest_id, self.loc_dst)

    def test_manual_mode_new_move(self):
        """Manual modda ayrı bir stok hareketi oluşur."""
        move = self._do_move(self.receipts_type, self.supplier_loc, self.loc_src)
        pushed = move.move_dest_ids
        self.assertEqual(len(pushed), 1)
        self.assertEqual(move.location_dest_id, self.loc_src)
        self.assertEqual(pushed.picking_type_id, self.internal_type)

    def test_transparent_mode_rewrites_destination(self):
        """Transparent modda hareketin hedefi kuralın hedefine çekilir."""
        self.rule.auto = 'transparent'
        move = self._do_move(self.receipts_type, self.supplier_loc, self.loc_src)
        self.assertEqual(move.location_dest_id, self.loc_dst)
        self.assertFalse(move.move_dest_ids)

    def test_transparent_mode_respects_filter(self):
        """Transparent modda da operasyon türü eşleşmezse hedef değişmez."""
        self.rule.auto = 'transparent'
        self.env['stock.quant']._update_available_quantity(
            self.product, self.stock_loc, 10)
        move = self._do_move(self.internal_type, self.stock_loc, self.loc_src)
        self.assertEqual(move.location_dest_id, self.loc_src)

    def test_multiple_rules_fallback(self):
        """Eşleşmeyen kural atlanır, aynı lokasyondaki uygun kural devreye girer."""
        rule2 = self.env['stock.rule'].create({
            'name': 'Src to Dst2 push',
            'route_id': self.route.id,
            'action': 'push',
            'location_src_id': self.loc_src.id,
            'location_dest_id': self.loc_dst2.id,
            'picking_type_id': self.internal_type.id,
            'auto': 'manual',
            'trigger_picking_type_id': self.internal_type.id,
        })
        self.env['stock.quant']._update_available_quantity(
            self.product, self.stock_loc, 10)
        move = self._do_move(self.internal_type, self.stock_loc, self.loc_src)
        pushed = move.move_dest_ids
        self.assertEqual(len(pushed), 1)
        self.assertEqual(pushed.location_dest_id, self.loc_dst2)
        self.assertEqual(pushed.picking_type_id, self.internal_type)
        self.assertTrue(rule2)

    def test_chained_push_uses_new_move_type(self):
        """Zincirleme: oluşan hareketin tipi kural tipine göre değerlendirilir."""
        self.env['stock.rule'].create({
            'name': 'Dst to Dst2 push',
            'route_id': self.route.id,
            'action': 'push',
            'location_src_id': self.loc_dst.id,
            'location_dest_id': self.loc_dst2.id,
            'picking_type_id': self.internal_type.id,
            'auto': 'manual',
            'trigger_picking_type_id': self.internal_type.id,
        })
        move = self._do_move(self.receipts_type, self.supplier_loc, self.loc_src)
        pushed = move.move_dest_ids
        self.assertEqual(len(pushed), 1)
        self.env['stock.quant']._update_available_quantity(
            self.product, self.loc_src, 10)
        pushed._action_assign()
        pushed.picked = True
        pushed._action_done()
        chained = pushed.move_dest_ids
        self.assertEqual(len(chained), 1)
        self.assertEqual(chained.location_dest_id, self.loc_dst2)

    def test_chained_push_filtered_by_new_move_type(self):
        """Zincir adımı, oluşan hareketin kendi operasyon türüyle filtrelenir."""
        self.env['stock.rule'].create({
            'name': 'Dst to Dst2 receipts-only',
            'route_id': self.route.id,
            'action': 'push',
            'location_src_id': self.loc_dst.id,
            'location_dest_id': self.loc_dst2.id,
            'picking_type_id': self.internal_type.id,
            'auto': 'manual',
            'trigger_picking_type_id': self.receipts_type.id,
        })
        move = self._do_move(self.receipts_type, self.supplier_loc, self.loc_src)
        pushed = move.move_dest_ids
        self.env['stock.quant']._update_available_quantity(
            self.product, self.loc_src, 10)
        pushed._action_assign()
        pushed.picked = True
        pushed._action_done()
        self.assertFalse(pushed.move_dest_ids)

    # ---------- pull (çekme) kuralı testleri ----------

    def _make_pull_rule(self, trigger_type=None):
        route = self.env['stock.route'].create({'name': 'Pull Filter Route'})
        rule = self.env['stock.rule'].create({
            'name': 'Src to Dst pull',
            'route_id': route.id,
            'action': 'pull',
            'procure_method': 'make_to_order',
            'location_src_id': self.loc_src.id,
            'location_dest_id': self.loc_dst.id,
            'picking_type_id': self.internal_type.id,
            'trigger_picking_type_id': trigger_type and trigger_type.id or False,
        })
        return rule, route

    def _do_pull_move(self, picking_type, route):
        move = self.env['stock.move'].create({
            'name': 'pull filter test',
            'product_id': self.product.id,
            'product_uom': self.product.uom_id.id,
            'product_uom_qty': 1.0,
            'location_id': self.loc_dst.id,
            'location_dest_id': self.loc_dst2.id,
            'picking_type_id': picking_type.id,
            'route_ids': [Command.link(route.id)],
        })
        move._action_confirm()
        return move

    def test_pull_matching_picking_type_creates_move(self):
        """Trigger=receipts olan pull kuralı, receipts hareketi için çekme yapar."""
        rule, route = self._make_pull_rule(self.receipts_type)
        move = self._do_pull_move(self.receipts_type, route)
        self.assertTrue(move.move_orig_ids)
        self.assertEqual(move.move_orig_ids.location_id, self.loc_src)

    def test_pull_mismatched_picking_type_skips_rule(self):
        """Trigger=receipts olan pull kuralı, internal harekette atlanır."""
        rule, route = self._make_pull_rule(self.receipts_type)
        # tek kural filtrelendiğinde procurement kural bulamaz
        with self.assertRaises(Exception):
            self._do_pull_move(self.internal_type, route)

    def test_pull_fallback_to_untriggered_rule(self):
        """Trigger'lı kural atlanınca trigger'sız kural devreye girer."""
        rule, route = self._make_pull_rule(self.receipts_type)
        self.env['stock.rule'].create({
            'name': 'Src to Dst fallback pull',
            'route_id': route.id,
            'action': 'pull',
            'procure_method': 'make_to_order',
            'location_src_id': self.loc_src.id,
            'location_dest_id': self.loc_dst.id,
            'picking_type_id': self.internal_type.id,
            'sequence': 50,
        })
        move = self._do_pull_move(self.internal_type, route)
        self.assertTrue(move.move_orig_ids)

    def test_standard_two_step_receipt_unaffected(self):
        """Trigger'sız standart 2 adımlı mal kabul zinciri çalışmaya devam eder."""
        self.rule.unlink()
        self.warehouse.reception_steps = 'two_steps'
        input_loc = self.warehouse.wh_input_stock_loc_id
        move = self.env['stock.move'].create({
            'name': 'two step receipt',
            'product_id': self.product.id,
            'product_uom': self.product.uom_id.id,
            'product_uom_qty': 1.0,
            'location_id': self.supplier_loc.id,
            'location_dest_id': input_loc.id,
            'picking_type_id': self.receipts_type.id,
        })
        move._action_confirm()
        move._action_assign()
        move.picked = True
        move._action_done()
        pushed = move.move_dest_ids
        self.assertTrue(pushed)
        self.assertTrue(
            pushed.location_dest_id._child_of(self.stock_loc))
