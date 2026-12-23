# -*- coding: utf-8 -*-
from odoo import fields, models


class SaleTenderTag(models.Model):
    _name = 'sale.tender.tag'
    _description = 'İhale Etiketi'
    _order = 'sequence, name'

    name = fields.Char(string='Etiket', required=True, translate=True)
    color = fields.Integer(string='Renk')
    sequence = fields.Integer(string='Sıra', default=10)
    active = fields.Boolean(string='Aktif', default=True)
