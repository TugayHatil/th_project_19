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

    def test_cancel_and_delete_approved(self):
        self._approve()
        self.line.action_cancel_line()
        self.assertTrue(self.line.cancelled)
        product_name = self.line.product_id.display_name
        self.line.action_delete_line()
        self.assertFalse(self.request.line_ids)
        self.assertIn(
            product_name,
            self.request.message_ids[0].body or '')

    def test_delete_requires_cancel_first(self):
        self._approve()
        with self.assertRaises(UserError):
            self.line.action_delete_line()
        self.assertTrue(self.line.exists())

    def test_uncancelled_approved_line_not_deletable(self):
        self._approve()
        with self.assertRaises(UserError):
            self.line.unlink()

    def test_draft_line_delete_unchanged(self):
        self.assertEqual(self.request.state, 'draft')
        self.line.unlink()
        self.assertFalse(self.request.line_ids)
