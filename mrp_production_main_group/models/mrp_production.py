# -*- coding: utf-8 -*-
from odoo import api, fields, models


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    main_production = fields.Char(
        string='Ana Üretim', compute='_compute_main_production',
        store=True, index=True,
        help='Parçalı işlemle bölünen üretim emrinin ait olduğu kök '
             'üretim emri referansı (örn. WH/MO/00039).')
    product_label = fields.Char(
        string='Ürün', compute='_compute_product_label', store=True,
        aggregator='min',
        help='Grup satırlarında da görünmesi için ürün görünen adı.')
    qty_remaining = fields.Float(
        string='Kalan Miktar', compute='_compute_qty_remaining',
        store=True, digits='Product Unit',
        help='Planlanan miktardan üretilen miktar düşüldükten sonra kalan.')

    @api.depends('name', 'production_group_id', 'production_group_id.name')
    def _compute_main_production(self):
        for production in self:
            production.main_production = (
                production.production_group_id.name or production.name)

    @api.depends('product_id', 'product_id.display_name')
    def _compute_product_label(self):
        for production in self:
            production.product_label = (
                production.product_id.display_name or '')

    @api.depends('product_qty', 'qty_producing')
    def _compute_qty_remaining(self):
        for production in self:
            production.qty_remaining = (
                production.product_qty - production.qty_producing)
