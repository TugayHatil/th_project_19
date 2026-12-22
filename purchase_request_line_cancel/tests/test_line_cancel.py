# -*- coding: utf-8 -*-
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestRequestLineCancel(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env['product.product'].create({
            'name': 'Test Product', 'default_code': 'TP-1'})
        cls.request = cls.env['purchase.request'].create({
            'line_ids': [
                (0, 0, {'product_id': cls.product.id, 'product_qty': 1.0}),
            ],
        })
        cls.line = cls.request.line_ids[0]

    def _approve(self):
        self.request.button_to_approve()
        self.request.button_approved()

    def _link_purchase_order(self):
        partner = self.env['res.partner'].search([], limit=1)
        if not partner:
            partner = self.env['res.partner'].create({'name': 'Vendor'})
        order = self.env['purchase.order'].create({
            'partner_id': partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'name': self.product.display_name,
                'product_qty': 1.0,
                'product_uom': self.product.uom_id.id,
                'price_unit': 1.0,
                'date_planned': '2026-12-31 00:00:00',
                'purchase_request_lines': [(4, self.line.id)],
            })],
        })
        return order

    def test_delete_approved_line(self):
        self._approve()
        product_name = self.line.product_id.display_name
        self.line.action_delete_line()
        self.assertFalse(self.request.line_ids)
        self.assertIn(
            product_name,
            self.request.message_ids[0].body or '')

    def test_approved_line_unlink_allowed(self):
        self._approve()
        self.line.unlink()
        self.assertFalse(self.request.line_ids)

    def test_delete_with_purchase_order_blocked(self):
        self._approve()
        self._link_purchase_order()
        with self.assertRaises(UserError):
            self.line.action_delete_line()
        self.assertTrue(self.line.exists())
        with self.assertRaises(UserError):
            self.line.unlink()

    def test_draft_line_delete_unchanged(self):
        self.assertEqual(self.request.state, 'draft')
        self.line.unlink()
        self.assertFalse(self.request.line_ids)

    def test_cancelled_line_excluded_from_order_wizard(self):
        self._approve()
        other = self.env['purchase.request.line'].create({
            'request_id': self.request.id,
            'product_id': self.product.id,
            'product_qty': 2.0,
        })
        self.line.cancelled = True
        wiz_model = self.env['purchase.request.line.make.purchase.order']
        items = wiz_model.get_items(self.request.line_ids.ids)
        self.assertEqual([item[2]['line_id'] for item in items], [other.id])

    def test_delete_wizard_confirm(self):
        self._approve()
        wizard = self.env['purchase.request.line.delete.wizard'].create({
            'line_ids': [(6, 0, self.line.ids)]})
        wizard.action_confirm()
        self.assertFalse(self.request.line_ids)

    def test_all_cancelled_selection_raises(self):
        self._approve()
        self.line.cancelled = True
        wiz_model = self.env['purchase.request.line.make.purchase.order']
        with self.assertRaises(UserError):
            wiz_model.get_items(self.request.line_ids.ids)
