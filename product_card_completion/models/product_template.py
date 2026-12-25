# -*- coding: utf-8 -*-
from odoo import fields, models


class ProductTemplate(models.Model):
    _name = 'product.template'
    _inherit = ['product.template', 'product.card.mixin']

    auth_history_ids = fields.One2many(
        'product.field.history', 'product_tmpl_id',
        string='Alan Geçmişi', readonly=True)
