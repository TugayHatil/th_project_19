# -*- coding: utf-8 -*-
from odoo import api, fields, models

_INTERNAL_USAGES = ('internal', 'transit')


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    direction = fields.Selection(
        selection=[('in', 'Giriş'), ('out', 'Çıkış'), ('internal', 'İç Transfer')],
        string='Yön',
        compute='_compute_direction',
        store=True,
        index=True,
    )

    @api.depends('location_id', 'location_dest_id', 'location_id.usage', 'location_dest_id.usage')
    def _compute_direction(self):
        for line in self:
            src_internal = line.location_id.usage in _INTERNAL_USAGES
            dst_internal = line.location_dest_id.usage in _INTERNAL_USAGES
            if src_internal and dst_internal:
                line.direction = 'internal'
            elif dst_internal:
                line.direction = 'in'
            else:
                line.direction = 'out'
