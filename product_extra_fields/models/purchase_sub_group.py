# -*- coding: utf-8 -*-
from odoo import fields, models


class PurchaseSubGroup(models.Model):
    _name = 'purchase.sub.group'
    _description = 'Satınalma Alt Grubu'
    _inherit = 'product.extra.definition.mixin'

    name = fields.Char(string='Satınalma Alt Grup No')
    group_name = fields.Char(string='Satınalma Alt Grup Adı')

    _name_unique = models.Constraint(
        'unique(name)',
        'Bu Satınalma Alt Grup No zaten tanımlı.',
    )
