# -*- coding: utf-8 -*-
from odoo import Command, api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    bank_line_ids = fields.One2many(
        'sale.order.bank.line', 'order_id', 'Bank Information', copy=True)

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        for order in orders:
            if not order.bank_line_ids:
                order._apply_bank_lines()
        return orders

    @api.onchange('pricelist_id', 'currency_id')
    def _onchange_currency_bank_lines(self):
        self._apply_bank_lines()

    def _get_quotation_bank_accounts(self):
        self.ensure_one()
        return self.env['res.partner.bank'].search([
            ('quotation_ok', '=', True),
            ('currency_id', '=', self.currency_id.id)])

    def _apply_bank_lines(self):
        for order in self:
            order.bank_line_ids = [Command.clear()] + [
                Command.create({'bank_account_id': account.id})
                for account in order._get_quotation_bank_accounts()]
