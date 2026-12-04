# -*- coding: utf-8 -*-
from odoo import fields, models


class ProductCategory(models.Model):
    _inherit = 'product.category'

    quality_purchase_ok = fields.Boolean(
        string='Satınalma KK', default=False, copy=True,
        help='Bu kategorideki ürünler satınalma kalite kontrol '
             'kapsamına girer; gelen transfer satırı kalite '
             'kontrolü yapılmadan depoya alınamaz.')
