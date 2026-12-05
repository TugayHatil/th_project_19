# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase


class TestSaleQuotationBanks(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'Test Müşteri'})
        cls.template = cls.env['sale.bank.template'].create({
            'name': 'TL Hesapları',
            'line_ids': [
                (0, 0, {
                    'bank_name': 'Banka A',
                    'branch': 'Merkez',
                    'account_name': 'Firma TL',
                    'iban': 'TR00 0000 0000 0000 0000 0000 00',
                    'swift_code': 'BANKTRIS',
                }),
                (0, 0, {
                    'bank_name': 'Banka B',
                    'iban': 'TR11 1111 1111 1111 1111 1111 11',
                }),
            ],
        })

    def test_default_template_constraint(self):
        self.template.is_default = True
        other = self.env['sale.bank.template'].create({'name': 'Diğer'})
        with self.assertRaises(ValidationError):
            other.is_default = True

    def test_order_gets_default_template(self):
        self.template.is_default = True
        order = self.env['sale.order'].create({'partner_id': self.partner.id})
        self.assertEqual(order.bank_template_id, self.template)
        self.assertEqual(len(order.bank_line_ids), 2)
        self.assertTrue(all(order.bank_line_ids.mapped('show_on_report')))
        self.assertEqual(order.bank_line_ids[0].bank_name, 'Banka A')

    def test_onchange_template_fills_lines(self):
        with Form(self.env['sale.order']) as form:
            form.partner_id = self.partner
            form.bank_template_id = self.template
            order = form.save()
        self.assertEqual(len(order.bank_line_ids), 2)
        self.assertEqual(
            order.bank_line_ids[1].iban, 'TR11 1111 1111 1111 1111 1111 11')

        with Form(order) as form:
            form.bank_template_id = self.env['sale.bank.template']
            order = form.save()
        self.assertFalse(order.bank_line_ids)

    def test_order_copy_keeps_bank_lines(self):
        self.template.is_default = True
        order = self.env['sale.order'].create({'partner_id': self.partner.id})
        order.bank_line_ids[0].show_on_report = False
        copied = order.copy()
        self.assertEqual(len(copied.bank_line_ids), 2)
        self.assertFalse(copied.bank_line_ids[0].show_on_report)
