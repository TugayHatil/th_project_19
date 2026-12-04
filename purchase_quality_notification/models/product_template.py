# -*- coding: utf-8 -*-
from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    quality_purchase_ok = fields.Boolean(
        related='categ_id.quality_purchase_ok', store=True,
        string='Satınalma KK',
        help='Ürün kategorisinden gelir; kategori üzerinden yönetilir. '
             'İşaretli kategorideki ürünlerin gelen transfer satırı '
             'kalite kontrolü yapılmadan depoya alınamaz.')
