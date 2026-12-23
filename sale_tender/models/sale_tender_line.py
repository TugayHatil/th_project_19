# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SaleTenderLine(models.Model):
    _name = 'sale.tender.line'
    _description = 'İhale Satırı'
    _order = 'sequence, id'

    sequence = fields.Integer(string='Sıra', default=10)
    tender_id = fields.Many2one(
        'sale.tender', string='İhale', required=True, index=True,
        ondelete='cascade')
    product_id = fields.Many2one(
        'product.product', string='Ürün', required=True, index=True,
        domain="[('sale_ok', '=', True)]")
    product_uom_qty = fields.Float(
        string='Miktar', default=1.0, digits='Product Unit')
    product_uom_id = fields.Many2one(
        'uom.uom', string='Birim', compute='_compute_product_uom',
        store=True, readonly=False, required=True, precompute=True)
    competitor_id = fields.Many2one(
        'sale.tender.tag', string='Rakip', ondelete='restrict')
    lost_reason_id = fields.Many2one(
        'sale.tender.lost.reason', string='Kayıp Nedeni',
        ondelete='restrict')
    lost_price = fields.Float(
        string='Kaybedilen Fiyat', digits='Product Price')
    amount_total = fields.Monetary(
        string='Toplam Tutar', compute='_compute_amount_total')
    currency_id = fields.Many2one(
        'res.currency', related='tender_id.company_id.currency_id',
        store=True)

    @api.depends('product_id')
    def _compute_product_uom(self):
        for line in self:
            line.product_uom_id = line.product_id.uom_id

    @api.depends('product_uom_qty', 'lost_price')
    def _compute_amount_total(self):
        for line in self:
            line.amount_total = line.product_uom_qty * line.lost_price
