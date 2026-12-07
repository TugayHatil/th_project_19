# -*- coding: utf-8 -*-
from odoo import models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def _action_assign(self):
        before = self.move_line_ids.ids
        res = super()._action_assign()
        # Manual-reservation receipts still get lines filled from
        # demand — start them at 0 so the warehouse user types the
        # quantity that actually arrived.
        manual = self.filtered(
            lambda p: p.picking_type_code == 'incoming'
            and p.picking_type_id.reservation_method == 'manual')
        manual.move_line_ids.filtered(
            lambda l: l.id not in before).quantity = 0.0
        return res
