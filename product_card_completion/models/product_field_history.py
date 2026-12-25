# -*- coding: utf-8 -*-
from odoo import fields, models


class ProductFieldHistory(models.Model):
    _name = 'product.field.history'
    _description = 'Ürün Kartı Alan Geçmişi'
    _order = 'date desc, id desc'

    product_tmpl_id = fields.Many2one(
        'product.template', string='Ürün', ondelete='cascade',
        index=True)
    product_id = fields.Many2one(
        'product.product', string='Varyant', ondelete='cascade',
        index=True)
    field_id = fields.Many2one(
        'ir.model.fields', string='Alan', ondelete='cascade')
    old_value = fields.Char(string='Önceki Değer')
    new_value = fields.Char(string='Yeni Değer')
    user_id = fields.Many2one(
        'res.users', string='Değiştiren', readonly=True)
    date = fields.Datetime(
        string='Tarih', default=fields.Datetime.now, readonly=True)
