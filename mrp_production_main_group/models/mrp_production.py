# -*- coding: utf-8 -*-
from odoo import api, fields, models


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    main_production = fields.Char(
        string='Ana Üretim', compute='_compute_main_production',
        store=True, index=True,
        help='Parçalı işlemle bölünen üretim emrinin ait olduğu kök '
             'üretim emri referansı (örn. WH/MO/00039).')
    main_production_group = fields.Char(
        string='Ana Üretim (Ürün)', compute='_compute_main_production',
        store=True, index=True,
        help='Gruplama başlığı: ana üretim referansı + ürün adı.')
    qty_remaining = fields.Float(
        string='Kalan Miktar', compute='_compute_qty_remaining',
        store=True, digits='Product Unit',
        help='Planlanan miktardan üretilen miktar düşüldükten sonra kalan.')

    @api.depends('name', 'production_group_id', 'production_group_id.name',
                 'product_id', 'product_id.display_name')
    def _compute_main_production(self):
        for production in self:
            production.main_production = (
                production.production_group_id.name or production.name)
            product = production.product_id.display_name or ''
            production.main_production_group = '%s - %s' % (
                production.main_production, product)

    @api.depends('product_qty', 'qty_producing')
    def _compute_qty_remaining(self):
        for production in self:
            production.qty_remaining = (
                production.product_qty - production.qty_producing)
