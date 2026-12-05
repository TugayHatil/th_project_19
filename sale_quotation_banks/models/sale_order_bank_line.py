# -*- coding: utf-8 -*-
from odoo import fields, models


class SaleOrderBankLine(models.Model):
    _name = 'sale.order.bank.line'
    _description = 'Satış Siparişi Banka Bilgi Satırı'
    _order = 'sequence, id'

    sequence = fields.Integer('Sıra', default=10)
    order_id = fields.Many2one(
        'sale.order', 'Satış Siparişi', required=True, ondelete='cascade')
    show_on_report = fields.Boolean(
        'Çıktıda Göster', default=True,
        help='İşaretliyse bu satır teklif ve proforma PDF çıktılarında '
             'görünür.')
    bank_name = fields.Char('Banka Adı', required=True)
    branch = fields.Char('Şube')
    account_name = fields.Char('Hesap Adı')
    iban = fields.Char('IBAN')
    swift_code = fields.Char('SWIFT Kodu')
