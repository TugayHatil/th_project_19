# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase


class TestSaleQuotationBanks(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'Test Müşteri'})
        holder = cls.env.company.partner_id
        bank_a = cls.env['res.bank'].create({
            'name': 'Banka A', 'bic': 'BANKTRAA'})
        cls.account_a = cls.env['res.partner.bank'].create({
            'acc_number': 'TR330001000000000000000001',
            'partner_id': holder.id,
            'bank_id': bank_a.id,
            'branch': 'Merkez',
            'currency_id': cls.env.ref('base.TRY').id,
            'quotation_ok': True,
        })
        cls.account_b = cls.env['res.partner.bank'].create({
            'acc_number': 'TR440002000000000000000002',
            'partner_id': holder.id,
            'quotation_ok': True,
        })
        cls.template = cls.env['sale.bank.template'].create({
            'name': 'TL Hesapları',
            'line_ids': [
                (0, 0, {'bank_account_id': cls.account_a.id}),
                (0, 0, {'bank_account_id': cls.account_b.id}),
            ],
        })

    def test_template_line_related_fields(self):
        line = self.template.line_ids[0]
        self.assertEqual(line.bank_name, 'Banka A')
        self.assertEqual(line.branch, 'Merkez')
        self.assertEqual(line.account_name, 'TRY')
        self.assertEqual(line.swift_code, 'BANKTRAA')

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
        line = order.bank_line_ids[0]
        self.assertEqual(line.bank_name, 'Banka A')
        self.assertEqual(line.branch, 'Merkez')
        self.assertEqual(line.account_name, 'TRY')
        self.assertEqual(line.swift_code, 'BANKTRAA')
        self.assertEqual(line.iban, self.account_a.sanitized_acc_number)

    def test_onchange_template_fills_lines(self):
        with Form(self.env['sale.order']) as form:
            form.partner_id = self.partner
            form.bank_template_id = self.template
            order = form.save()
        self.assertEqual(len(order.bank_line_ids), 2)
        self.assertEqual(
            order.bank_line_ids[1].iban,
            self.account_b.sanitized_acc_number)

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
