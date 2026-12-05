# -*- coding: utf-8 -*-
from odoo import fields, models


class SaleOrderBankLine(models.Model):
    _name = 'sale.order.bank.line'
    _description = 'Sales Order Bank Info Line'
    _order = 'sequence, id'

    sequence = fields.Integer('Sequence', default=10)
    order_id = fields.Many2one(
        'sale.order', 'Sales Order', required=True, ondelete='cascade')
    show_on_report = fields.Boolean(
        'Show on Report', default=True,
        help='When checked, this line is printed on the quotation and '
             'pro-forma PDF reports.')
    bank_name = fields.Char('Bank Name', required=True)
    branch = fields.Char('Branch')
    account_name = fields.Char('Account Name')
    iban = fields.Char('IBAN')
    swift_code = fields.Char('SWIFT Code')
