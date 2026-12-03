# -*- coding: utf-8 -*-
from odoo import api, fields, models


class StockScrap(models.Model):
    _inherit = 'stock.scrap'

    unbuild_id = fields.Many2one(
        'mrp.unbuild', 'Unbuild Order',
        index='btree_not_null', check_company=True)

    @api.depends('unbuild_id')
    def _compute_location_id(self):
        remaining_scrap = self.browse()
        for scrap in self:
            if scrap.unbuild_id:
                scrap.location_id = scrap.unbuild_id.location_dest_id
            else:
                remaining_scrap |= scrap
        return super(StockScrap, remaining_scrap)._compute_location_id()

    def _prepare_move_values(self):
        vals = super()._prepare_move_values()
        if self.unbuild_id:
            vals['origin'] = vals['origin'] or self.unbuild_id.name
            vals['unbuild_id'] = self.unbuild_id.id
        return vals
