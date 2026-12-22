# -*- coding: utf-8 -*-
from odoo import api, fields, models


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    main_production = fields.Char(
        string='Ana Üretim', compute='_compute_main_production',
        store=True, index=True,
        help='Parçalı işlemle bölünen üretim emrinin ait olduğu kök '
             'üretim emri referansı (örn. WH/MO/00039).')

    @api.depends('name', 'production_group_id', 'production_group_id.name')
    def _compute_main_production(self):
        for production in self:
            production.main_production = (
                production.production_group_id.name or production.name)
