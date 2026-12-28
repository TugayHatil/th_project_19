# -*- coding: utf-8 -*-
from odoo import models


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _push_apply(self):
        new_moves = self.env['stock.move']
        for move in self:
            new_moves |= super(
                StockMove, move.with_context(push_trigger_move_id=move.id)
            )._push_apply()
        return new_moves

    def _prepare_procurement_values(self):
        values = super()._prepare_procurement_values()
        values['trigger_picking_type_id'] = self.picking_type_id.id
        return values
