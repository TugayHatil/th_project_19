# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    quotation_ok = fields.Boolean(
        'Usable in Quotations', default=False,
        help='When checked, this account can be picked in quotation '
             'bank templates.')
    branch = fields.Char('Branch')

    @api.depends_context('partner_bank_iban_only')
    def _compute_display_name(self):
        if not self.env.context.get('partner_bank_iban_only'):
            return super()._compute_display_name()
        for bank in self:
            bank.display_name = (
                bank.sanitized_acc_number or bank.acc_number)
