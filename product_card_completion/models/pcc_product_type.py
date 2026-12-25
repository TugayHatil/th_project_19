# -*- coding: utf-8 -*-
from odoo import fields, models


class PccProductType(models.Model):
    _name = 'pcc.product.type'
    _description = 'Kart Yetkilendirme Ürün Tipi'
    _order = 'sequence, id'

    name = fields.Char(string='Ad', required=True, translate=True)
    code = fields.Selection(
        [('consu', 'Mal'), ('service', 'Hizmet'), ('combo', 'Kombo')],
        string='Ürün Tipi', required=True)
    sequence = fields.Integer(string='Sıra', default=10)
    active = fields.Boolean(string='Aktif', default=True)
