# -*- coding: utf-8 -*-
from odoo.exceptions import AccessError
from odoo.fields import Command
from odoo.tests.common import TransactionCase


class TestVendorApproval(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.group = cls.env.ref(
            'purchase_vendor_approval.group_vendor_approver')
        cls.partner = cls.env['res.partner'].create({
            'name': 'Test Tedarikci',
            'supplier_rank': 1,
            'vendor_approved': False,
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Test Urun', 'type': 'consu', 'is_storable': True})
        cls.order = cls.env['purchase.order'].create({
            'partner_id': cls.partner.id,
            'order_line': [Command.create({
                'product_id': cls.product.id,
                'product_qty': 1.0,
                'price_unit': 10.0,
            })],
        })

    def test_unapproved_blocks_confirm(self):
        action = self.order.button_confirm()
        self.assertEqual(self.order.state, 'draft')
        self.assertEqual(action.get('res_model'),
                         'purchase.vendor.approval.wizard')
        self.assertEqual(action.get('target'), 'new')

    def test_approved_confirms(self):
        self.env.user.group_ids += self.group
        self.partner.action_approve_vendor()
        self.assertTrue(self.partner.vendor_approved)
        self.order.button_confirm()
        self.assertIn(self.order.state, ('purchase', 'to approve'))

    def test_write_guard(self):
        user = self.env['res.users'].with_context(
            no_reset_password=True).create({
            'name': 'Yetkisiz', 'login': 'yetkisiz_t',
            'password': 'x'})
        with self.assertRaises(AccessError):
            self.partner.with_user(user).write({'vendor_approved': True})
        self.assertFalse(self.partner.vendor_approved)

    def test_request_marks_flag_and_mails(self):
        self.env.user.group_ids += self.group
        if not self.env.user.email:
            self.env.user.partner_id.email = 'onayci@test.local'
        wizard = self.env['purchase.vendor.approval.wizard'].create({
            'order_id': self.order.id})
        result = wizard.action_send_approval_request()
        self.assertEqual(result.get('type'),
                         'ir.actions.act_window_close')
        self.assertTrue(self.partner.vendor_approval_requested)
        mail = self.env['mail.mail'].search(
            [('subject', 'ilike', self.partner.display_name)], limit=1)
        self.assertTrue(mail)
