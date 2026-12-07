# -*- coding: utf-8 -*-
from odoo import _, models
from odoo.exceptions import UserError


class StockPickingBatch(models.Model):
    _inherit = 'stock.picking.batch'

    def action_qsb_send_quality(self):
        self.ensure_one()
        sent = self.env['stock.picking']
        marked_pickings = self.picking_ids.filtered(
            lambda p: p.picking_type_code == 'incoming'
            and p.state not in ('done', 'cancel')
            and p.move_ids.filtered(
                lambda m: m.qsb_send_ok
                and m.state not in ('done', 'cancel')))
        for picking in marked_pickings:
            picking._qsb_send_marked()
            sent |= picking
        if not sent:
            raise UserError(_(
                'Kaliteye gönderilecek en az bir satırı "KK\'ya Gönder" '
                'ile işaretleyin.'))
        self.message_post(body=_(
            '%(count)s transfer kaliteye gönderildi: %(names)s',
            count=len(sent),
            names=', '.join(sent.mapped('name'))))
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Kalite bildirimi'),
                'message': _('Kalite ekibine bildirim gönderildi.'),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.client',
                         'tag': 'soft_reload'},
            },
        }
