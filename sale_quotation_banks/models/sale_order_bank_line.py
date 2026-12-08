# -*- coding: utf-8 -*-
from odoo import api, fields, models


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
    bank_account_id = fields.Many2one(
        'res.partner.bank', 'IBAN - Banka', required=True,
        domain="[('quotation_ok', '=', True)]",
        help='Only bank accounts marked "Usable in Quotations" can be '
             'selected.')
    bank_name = fields.Char('Bank Name', compute='_compute_account_fields')
    branch = fields.Char('Branch', related='bank_account_id.branch')
    account_name = fields.Char(
        'Account Name', related='bank_account_id.currency_id.name')
    iban = fields.Char('IBAN', compute='_compute_account_fields')
    swift_code = fields.Char(
        'SWIFT Code', related='bank_account_id.bank_bic')

    @api.depends('bank_account_id')
    def _compute_account_fields(self):
        for line in self:
            account = line.bank_account_id
            line.bank_name = (
                account.bank_id.name or account.bank_name)
            line.iban = (
                account.sanitized_acc_number or account.acc_number)
