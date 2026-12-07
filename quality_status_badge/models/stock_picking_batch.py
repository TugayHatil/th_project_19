# -*- coding: utf-8 -*-
from odoo import _, models
from odoo.exceptions import UserError


class StockPickingBatch(models.Model):
    _inherit = 'stock.picking.batch'

    def action_qsb_send_quality(self):
        self.ensure_one()
        sent = self.env['stock.picking']
        for picking in self.picking_ids.filtered(
                lambda p: p.picking_type_code == 'incoming'
                and p.state not in ('done', 'cancel')):
            if picking._qsb_send_marked(
                    raise_errors=False, chatter_record=self):
                sent |= picking
        if not sent:
            raise UserError(_(
                'İşaretlenen satırlar için gönderilecek kalite kontrolü '
                'yok — kontrolleri zaten gönderilmiş olabilir.'))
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
