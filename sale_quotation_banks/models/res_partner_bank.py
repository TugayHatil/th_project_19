# -*- coding: utf-8 -*-
from odoo import fields, models


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    quotation_ok = fields.Boolean(
        'Usable in Quotations', default=False,
        help='When checked, this account can be picked in quotation '
             'bank templates.')
    branch = fields.Char('Branch')
