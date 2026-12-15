# -*- coding: utf-8 -*-
from odoo import api, Command, fields, models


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
        # zeroed, not dropped — the barcode app renders its product
        # list from move lines, so an unlinked line leaves the
        # receipt empty there. The doubled-line hazard that motivated
        # unlinking is handled in _set_quantity_done_prepare_vals,
        # which now writes the entered quantity into the zeroed line.
        manual = self.picking_id.filtered(
            lambda p: p.picking_type_code == 'incoming'
            and p.picking_type_id.reservation_method == 'manual')
        for line in manual.move_line_ids:
            qty = before.get(line.id)
            if qty is None:
                if line.product_id.tracking == 'serial':
                    line.unlink()
                else:
                    line.quantity = 0
            elif line.quantity != qty:
                line.quantity = qty
        return res

    def _set_quantity_done_prepare_vals(self, qty):
        res = super()._set_quantity_done_prepare_vals(qty)
        # Manual-reservation receipts keep a zero-quantity placeholder
        # line per move (see _action_assign). The base logic never
        # tops up a 0-quantity line and appends a Command.create for
        # the remainder — absorb it into the placeholder instead of
        # spawning a duplicate row.
        picking = self.picking_id
        if (picking.picking_type_code == 'incoming'
                and picking.picking_type_id.reservation_method == 'manual'
                and self.product_id.tracking != 'serial'):
            empty = self.move_line_ids.filtered(lambda l: not l.quantity)
            if empty:
                out = []
                for cmd in res:
                    if cmd[0] == 0 and empty:
                        line = empty[0]
                        empty -= line
                        out.append(Command.update(
                            line.id, {'quantity': cmd[2]['quantity']}))
                    else:
                        out.append(cmd)
                res = out
        return res
