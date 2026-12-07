# -*- coding: utf-8 -*-
from odoo import _, models
from odoo.exceptions import UserError


class StockPickingBatch(models.Model):
    _inherit = 'stock.picking.batch'

    def action_qsb_send_quality(self):
        self.ensure_one()
        checks = self.env['quality.check']
        for picking in self.picking_ids.filtered(
                lambda p: p.picking_type_code == 'incoming'
                and p.state not in ('done', 'cancel')):
            checks |= picking._qsb_send_marked(
                raise_errors=False, send_mail=False)
        if not checks:
            raise UserError(_(
                'İşaretlenen satırlar için gönderilecek kalite kontrolü '
                'yok — kontrolleri zaten gönderilmiş olabilir.'))
        template = self.env.ref(
            'quality_status_badge.mail_template_qsb_send_batch',
            raise_if_not_found=False)
        if not template:
            raise UserError(_('Kalite bildirimi e-posta şablonu bulunamadı.'))
        partners = self.env['stock.picking']._qsb_quality_partners(
            company=self.company_id)
        if not partners:
            raise UserError(_(
                'Quality / User grubunda e-posta adresi tanımlı üye '
                'bulunamadı.'))
        template.send_mail(
            self.id, force_send=True, raise_exception=False,
            email_values={'recipient_ids': [(6, 0, partners.ids)]})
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
