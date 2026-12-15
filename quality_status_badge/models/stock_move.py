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
