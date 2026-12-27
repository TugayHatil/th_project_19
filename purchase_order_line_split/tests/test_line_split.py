# -*- coding: utf-8 -*-
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestPurchaseOrderLineSplit(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'Split Vendor'})
        cls.product = cls.env['product.product'].create({
            'name': 'Split Product', 'purchase_ok': True,
        })
        cls.order = cls.env['purchase.order'].create({
            'partner_id': cls.partner.id,
        })
        cls.line = cls.env['purchase.order.line'].create({
            'order_id': cls.order.id,
            'product_id': cls.product.id,
            'name': 'Split Product',
            'product_qty': 100,
            'price_unit': 10,
            'product_uom_id': cls.product.uom_id.id,
        })

    def _make_wizard(self, qtys, dates=None):
        wiz = self.env['purchase.order.line.split.wizard'].create({
            'line_id': self.line.id,
            'split_line_ids': [(0, 0, {
                'product_qty': qty,
                'date_planned': dates[i] if dates else False,
            }) for i, qty in enumerate(qtys)],
        })
        return wiz

    def test_split_two_parts(self):
        self._make_wizard([60, 40]).action_split()
        lines = self.order.order_line
        self.assertEqual(len(lines), 2)
        self.assertEqual(sorted(lines.mapped('product_qty')), [40, 60])
        self.assertEqual(sum(lines.mapped('product_qty')), 100)

    def test_split_three_parts(self):
        self._make_wizard([50, 20, 30]).action_split()
        lines = self.order.order_line
        self.assertEqual(len(lines), 3)
        self.assertEqual(sorted(lines.mapped('product_qty')), [20, 30, 50])

    def test_split_wrong_sum(self):
        with self.assertRaises(UserError):
            self._make_wizard([60, 30]).action_split()

    def test_split_zero_qty(self):
        with self.assertRaises(UserError):
            self._make_wizard([60, 0]).action_split()

    def test_split_single_part(self):
        with self.assertRaises(UserError):
            self._make_wizard([100]).action_split()

    def test_split_not_draft(self):
        self.order.button_confirm()
        with self.assertRaises(UserError):
            self.line.action_open_split_wizard()
