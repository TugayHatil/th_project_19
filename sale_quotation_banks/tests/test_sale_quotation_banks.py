# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase


class TestSaleQuotationBanks(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'Test Müşteri'})
        holder = cls.env.company.partner_id
        usd = cls.env.ref('base.USD')
        eur = cls.env['res.currency'].search(
            [('name', '=', 'EUR')], limit=1)
        if not eur:
            eur = cls.env['res.currency'].create({
                'name': 'EUR', 'symbol': '€', 'rounding': 0.01,
                'decimal_places': 2})
        bank_a = cls.env['res.bank'].create({
            'name': 'Banka A', 'bic': 'BANKTRAA'})
        cls.account_usd = cls.env['res.partner.bank'].create({
            'acc_number': 'TR330001000000000000000001',
            'partner_id': holder.id,
            'bank_id': bank_a.id,
            'branch': 'Merkez',
            'currency_id': usd.id,
            'quotation_ok': True,
        })
        cls.account_eur = cls.env['res.partner.bank'].create({
            'acc_number': 'TR440002000000000000000002',
            'partner_id': holder.id,
            'currency_id': eur.id,
            'quotation_ok': True,
        })
        # İşaretsiz + para birimsiz hesaplar tabloya girmemeli
        cls.account_plain = cls.env['res.partner.bank'].create({
            'acc_number': 'TR550003000000000000000003',
            'partner_id': holder.id,
            'currency_id': usd.id,
        })
        cls.account_nocur = cls.env['res.partner.bank'].create({
            'acc_number': 'TR660004000000000000000004',
            'partner_id': holder.id,
            'quotation_ok': True,
        })
        cls.pricelist_usd = cls.env['product.pricelist'].create({
            'name': 'USD Liste', 'currency_id': usd.id})
        cls.pricelist_eur = cls.env['product.pricelist'].create({
            'name': 'EUR Liste', 'currency_id': eur.id})

    def _new_order(self, pricelist):
        return self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'pricelist_id': pricelist.id,
        })

    def test_order_fills_currency_matched_accounts(self):
        order = self._new_order(self.pricelist_usd)
        self.assertEqual(
            order.bank_line_ids.bank_account_id, self.account_usd)
        line = order.bank_line_ids
        self.assertEqual(line.bank_name, 'Banka A')
        self.assertEqual(line.branch, 'Merkez')
        self.assertEqual(line.account_name, 'USD')
        self.assertEqual(line.swift_code, 'BANKTRAA')
        self.assertEqual(line.iban, self.account_usd.sanitized_acc_number)
        self.assertTrue(line.show_on_report)

    def test_currency_filter_excludes_others(self):
        order = self._new_order(self.pricelist_eur)
        self.assertEqual(
            order.bank_line_ids.bank_account_id, self.account_eur)

    def test_manual_line_add(self):
        order = self._new_order(self.pricelist_usd)
        line = self.env['sale.order.bank.line'].create({
            'order_id': order.id,
            'bank_account_id': self.account_usd.id,
        })
        self.assertIn(line, order.bank_line_ids)
        self.assertEqual(line.bank_name, 'Banka A')

    def test_order_copy_keeps_bank_lines(self):
        order = self._new_order(self.pricelist_usd)
        order.bank_line_ids.show_on_report = False
        copied = order.copy()
        self.assertEqual(len(copied.bank_line_ids), 1)
        self.assertFalse(copied.bank_line_ids.show_on_report)
