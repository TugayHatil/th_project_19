# -*- coding: utf-8 -*-
from odoo import api, fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    qs_state = fields.Selection(
        [('none', 'Yapılacak'),
         ('sent', 'Gönderildi'),
         ('pass', 'Başarılı'),
         ('fail', 'Başarısız')],
        string='Kalite', compute='_compute_qs_state')
    qsb_send_ok = fields.Boolean(
        string="KK'ya Gönder", copy=False,
        help='Satırı kalite ekibine bildir — "Kaliteye Gönder" butonu '
             'işaretli satırları mail ile kalite sorumlusuna iletir.')

    @api.depends('picking_id', 'product_id',
                 'picking_id.check_ids.quality_state',
                 'picking_id.check_ids.qsb_sent')
    def _compute_qs_state(self):
        for move in self:
            checks = move.picking_id.check_ids.filtered(
                lambda c: c.measure_on == 'product'
                and c.product_id == move.product_id
                and c.quality_state != 'cancel')
            states = set(checks.mapped('quality_state'))
            if 'fail' in states:
                move.qs_state = 'fail'
            elif 'none' in states:
                pending = checks.filtered(
                    lambda c: c.quality_state == 'none')
                move.qs_state = ('sent' if all(c.qsb_sent for c in pending)
                                 else 'none')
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
        # (the user's entry otherwise): confirm runs _action_assign
        # twice and the to_update branch tops any existing line back
        # up to demand. Lines freshly created by this assign are
        # dropped instead of zeroed — a leftover 0 row makes the move's
        # quantity setter open a second line on user entry.
        manual = self.picking_id.filtered(
            lambda p: p.picking_type_code == 'incoming'
            and p.picking_type_id.reservation_method == 'manual')
        for line in manual.move_line_ids:
            qty = before.get(line.id)
            if qty is None:
                if not line.quantity_product_uom:
                    line.unlink()
                    continue
                qty = 0.0
            if line.quantity != qty:
                line.quantity = qty
        return res
