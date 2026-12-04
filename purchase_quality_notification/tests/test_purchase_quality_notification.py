# -*- coding: utf-8 -*-
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase


class TestPurchaseQualityNotification(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env['product.template'].create({
            'name': 'KK Test Ürünü',
            'is_storable': True,
            'quality_purchase_ok': True,
        })
        cls.stock_location = cls.env.ref('stock.stock_location_stock')
        cls.supplier = cls.env['res.partner'].create({'name': 'KK Tedarikçi'})

    def _incoming_picking(self, tmpl=None):
        tmpl = tmpl or self.product
        return self.env['stock.picking'].create({
            'picking_type_id': self.env.ref('stock.picking_type_in').id,
            'partner_id': self.supplier.id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.stock_location.id,
            'move_ids': [(0, 0, {
                'name': 'move',
                'product_id': tmpl.product_variant_id.id,
                'product_uom_qty': 5,
                'location_id': self.env.ref('stock.stock_location_suppliers').id,
                'location_dest_id': self.stock_location.id,
            })],
        })

    def test_failure_location_requires_internal(self):
        supplier_loc = self.env['stock.location'].create({
            'name': 'Dahili Olmayan',
            'usage': 'view',
            'location_id': self.stock_location.id,
        })
        with self.assertRaises(ValidationError):
            supplier_loc.is_failure_location = True

    def test_show_quality_notify_visibility(self):
        picking = self._incoming_picking()
        self.assertTrue(picking.show_quality_notify)
        self.assertFalse(picking.quality_notified)
        outgoing = self.env['stock.picking'].create({
            'picking_type_id': self.env.ref('stock.picking_type_out').id,
            'partner_id': self.supplier.id,
            'location_id': self.stock_location.id,
            'location_dest_id': self.env.ref('stock.stock_location_customers').id,
        })
        self.assertFalse(outgoing.show_quality_notify)

    def test_checks_unsent_on_confirm(self):
        # With an active auto quality point the standard confirmation
        # hook creates pending checks — but they start unsent and can
        # only be worked on after "Kaliteye Gönder".
        picking = self._incoming_picking()
        picking.action_confirm()
        checks = self.env['quality.check'].search(
            [('picking_id', '=', picking.id)])
        self.assertTrue(checks)
        self.assertTrue(checks.point_id)
        self.assertFalse(any(checks.mapped('pqn_sent')))

    def test_checks_created_only_for_marked_moves(self):
        other = self.env['product.template'].create({
            'name': 'KK Test Ürünü 2',
            'is_storable': True,
            'quality_purchase_ok': True,
        })
        picking = self._incoming_picking()
        picking.write({'move_ids': [(0, 0, {
            'name': 'move2',
            'product_id': other.product_variant_id.id,
            'product_uom_qty': 3,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.stock_location.id,
        })]})
        picking.action_confirm()
        move1, move2 = picking.move_ids
        move2.quality_send_ok = True
        sent = picking.move_ids.filtered(
            'quality_send_ok')._pqn_send_quality_checks()
        self.assertTrue(sent)
        self.assertTrue(all(sent.mapped('pqn_sent')))
        # move1's check stays pending but unsent
        check1 = self.env['quality.check'].search([
            ('picking_id', '=', picking.id),
            ('product_id', '=', move1.product_id.id),
            ('quality_state', '=', 'none')])
        self.assertFalse(any(check1.mapped('pqn_sent')))
        # re-running does not duplicate pending checks
        before = self.env['quality.check'].search_count(
            [('picking_id', '=', picking.id)])
        again = move2._pqn_send_quality_checks()
        self.assertFalse(again)
        self.assertEqual(self.env['quality.check'].search_count(
            [('picking_id', '=', picking.id)]), before)

    def test_reference_point_template(self):
        # Inventory settings hold a reference quality point used as the
        # template for auto purchase points: presentation/config fields
        # are inherited, mechanical fields stay under sync control.
        team = self.env['quality.alert.team'].search([], limit=1)
        test_type = self.env['quality.point.test_type'].search(
            [('technical_name', '=', 'passfail')], limit=1)
        fail_loc = self.env['stock.location'].create({
            'name': 'Şablon Arıza Konumu',
            'usage': 'internal',
            'location_id': self.stock_location.id,
        })
        ref = self.env['quality.point'].create({
            'name': 'Referans Nokta',
            'team_id': team.id,
            'test_type_id': test_type.id,
            'test_report_type': 'pdf',
            'measure_on': 'product',
            'measure_frequency_type': 'all',
            'picking_type_ids': [
                (6, 0, self.env.ref('stock.picking_type_in').ids)],
            'failure_location_ids': [(6, 0, fail_loc.ids)],
            'company_id': self.env.company.id,
            'title': 'Referans Başlık',
            'note': '<p>şablon notu</p>',
            'user_id': self.env.user.id,
        })
        self.env['ir.config_parameter'].set_param(
            'purchase_quality_notification.reference_point_id', ref.id)
        tmpl = self.env['product.template'].create({
            'name': 'Şablonlu Ürün',
            'is_storable': True,
            'quality_purchase_ok': True,
        })
        point = self.env['quality.point'].search(
            [('auto_purchase_tmpl_id', '=', tmpl.id)])
        self.assertEqual(point.title, 'Referans Başlık')
        self.assertEqual(point.note, '<p>şablon notu</p>')
        self.assertEqual(point.user_id, self.env.user)
        # mechanical fields still come from the sync, not the template
        self.assertEqual(point.measure_on, 'move_line')
        self.assertEqual(point.product_ids, tmpl.product_variant_ids)
        self.assertTrue(point.picking_type_ids.filtered(
            lambda t: t.code == 'incoming'))
        # the reference's failure location is inherited on top of the
        # flagged-location set
        self.assertIn(fail_loc, point.failure_location_ids)
