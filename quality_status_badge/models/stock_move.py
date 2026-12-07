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
        before = {l.id: l.quantity
                  for l in self.picking_id.move_line_ids}
        res = super()._action_assign(*args, **kwargs)
        # Manual-reservation receipts still get lines filled from
        # demand — restore the quantity the line had before assign
        # (0 for fresh or untouched rows, the user's entry otherwise):
        # confirm runs _action_assign twice and the to_update branch
        # tops any existing line back up to demand.
        manual = self.picking_id.filtered(
            lambda p: p.picking_type_code == 'incoming'
            and p.picking_type_id.reservation_method == 'manual')
        for line in manual.move_line_ids:
            qty = before.get(line.id, 0.0)
            if line.quantity != qty:
                line.quantity = qty
        return res
