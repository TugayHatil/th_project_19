# -*- coding: utf-8 -*-
from odoo import Command, api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    bank_template_id = fields.Many2one(
        'sale.bank.template', 'Bank Info Template',
        default=lambda self: self.env['sale.bank.template'].search(
            [('is_default', '=', True)], limit=1))
    bank_line_ids = fields.One2many(
        'sale.order.bank.line', 'order_id', 'Bank Information', copy=True)

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        for order in orders:
            if order.bank_template_id and not order.bank_line_ids:
                order._apply_bank_template()
        return orders

    @api.onchange('bank_template_id')
    def _onchange_bank_template_id(self):
        self._apply_bank_template()

    def _apply_bank_template(self):
        for order in self:
            order.bank_line_ids = [Command.clear()] + [
                Command.create(line._prepare_order_bank_line_vals())
                for line in order.bank_template_id.line_ids
            ]
