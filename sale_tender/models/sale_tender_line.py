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
    won_amount = fields.Monetary(
        string='Kazanılan Tutar', compute='_compute_won_amount',
        currency_field='currency_id')
    result = fields.Selection([
        ('pending', 'Beklemede'),
        ('won', 'Kazanıldı'),
        ('lost', 'Kaybedildi'),
    ], string='Sonuç', compute='_compute_result')
    amount_share = fields.Float(
        string='Oran', compute='_compute_amount_share')
    currency_id = fields.Many2one(
        'res.currency', related='tender_id.currency_id', store=True)

    @api.depends('product_id')
    def _compute_product_uom(self):
        for line in self:
            line.product_uom_id = line.product_id.uom_id

    @api.depends('product_uom_qty', 'lost_price')
    def _compute_amount_total(self):
        for line in self:
            line.amount_total = line.product_uom_qty * line.lost_price

    @api.depends('product_id', 'tender_id.sale_order_ids.state')
    def _compute_won_amount(self):
        for line in self:
            total = 0.0
            orders = line.tender_id.sale_order_ids.filtered(
                lambda o: o.state in ('sale', 'done'))
            for order in orders:
                for ol in order.order_line.filtered(
                        lambda l: not l.display_type):
                    if ol.product_id == line.product_id:
                        total += order.currency_id._convert(
                            ol.price_total, line.currency_id,
                            order.company_id,
                            fields.Date.to_date(order.date_order)
                            or fields.Date.today())
            line.won_amount = total

    @api.depends('lost_reason_id', 'competitor_id', 'lost_price',
                 'won_amount')
    def _compute_result(self):
        for line in self:
            if line.lost_reason_id or line.competitor_id \
                    or line.lost_price:
                line.result = 'lost'
            elif line.won_amount:
                line.result = 'won'
            else:
                line.result = 'pending'

    @api.depends('result', 'won_amount', 'amount_total',
                 'tender_id.agreed_total')
    def _compute_amount_share(self):
        for line in self:
            if line.result == 'won':
                effective = line.won_amount
            elif line.result == 'lost':
                effective = line.amount_total
            else:
                effective = 0.0
            total = line.tender_id.agreed_total
            line.amount_share = effective / total if total else 0.0
