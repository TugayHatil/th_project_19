# -*- coding: utf-8 -*-
from odoo import api, fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    qs_state = fields.Selection(
        [('none', 'Yapılacak'),
         ('pass', 'Başarılı'),
         ('fail', 'Başarısız')],
        string='Kalite', compute='_compute_qs_state')

    @api.depends('picking_id', 'product_id',
                 'picking_id.check_ids.quality_state')
    def _compute_qs_state(self):
        for move in self:
            states = set(move.picking_id.check_ids.filtered(
                lambda c: c.measure_on == 'product'
                and c.product_id == move.product_id
                and c.quality_state != 'cancel').mapped('quality_state'))
            if 'fail' in states:
                move.qs_state = 'fail'
            elif 'none' in states:
                move.qs_state = 'none'
            elif 'pass' in states:
                move.qs_state = 'pass'
            else:
                move.qs_state = False

    def _action_assign(self, *args, **kwargs):
        before = self.picking_id.move_line_ids.ids
        res = super()._action_assign(*args, **kwargs)
        # Manual-reservation receipts still get lines filled from
        # demand — start them at 0 so the warehouse user types the
        # quantity that actually arrived.
        manual = self.picking_id.filtered(
            lambda p: p.picking_type_code == 'incoming'
            and p.picking_type_id.reservation_method == 'manual')
        manual.move_line_ids.filtered(
            lambda l: l.id not in before).quantity = 0.0
        return res
