# -*- coding: utf-8 -*-
from odoo import _, fields, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    qsb_last_check_ids = fields.Many2many(
        'quality.check', 'stock_picking_qsb_check_rel',
        string='Son Kaliteye Gönderilenler', copy=False)

    def _pre_action_done_hook(self):
        # Odoo'nun auto-pick'i "hic picked yoksa" calisir; karisik
        # durumda (bazi satirlar picked) miktar girilmis ama picked
        # olmayan satirlar backorder sihirbazini tetikler. Miktar
        # yazilmis satir islenmek istenmistir — onlari da isle.
        self.move_ids.filtered(
            lambda m: not m.picked
            and m.state not in ('done', 'cancel')
            and any(ml.quantity > 0 for ml in m.move_line_ids)
        ).picked = True
        return super()._pre_action_done_hook()

    def _qsb_quality_partners(self, company=None):
        company = company or self.company_id
        group = self.env.ref('quality.group_quality_user',
                             raise_if_not_found=False)
        users = (group.all_user_ids if group else self.env['res.users'])
        users = users.filtered(
            lambda u: u.active and not u.share
            and (not u.company_ids or company in u.company_ids))
        partners = self.env['res.partner']
        seen_emails = set()
        for partner in users.mapped('partner_id'):
            email = partner.email and partner.email.strip()
            if email and email.lower() not in seen_emails:
                seen_emails.add(email.lower())
                partners |= partner
        return partners

    def _qsb_send_marked(self, raise_errors=True, chatter_record=None,
                         send_mail=True):
        """Mark pending product checks of flagged moves and mail quality
        users. The mail's chatter message lands on chatter_record
        (defaults to the picking; a batch passes itself). With
        send_mail=False only marking happens — the caller sends a single
        merged mail (batch sends). Returns the checks sent. With
        raise_errors=False, pickings with nothing to send are silently
        skipped."""
        self.ensure_one()
        marked = self.move_ids.filtered(
            lambda m: m.qsb_send_ok and m.state not in ('done', 'cancel'))
        if not marked:
            if raise_errors:
                raise UserError(_(
                    'Kaliteye gönderilecek en az bir satırı "KK\'ya Gönder" '
                    'ile işaretleyin.'))
            return self.env['quality.check']
        checks = self.env['quality.check'].search([
            ('picking_id', '=', self.id),
            ('product_id', 'in', marked.product_id.ids),
            ('measure_on', '=', 'product'),
            ('quality_state', '=', 'none')])
        if not checks:
            if raise_errors:
                raise UserError(_(
                    'İşaretlenen satırlar için gönderilecek kalite kontrolü '
                    'yok — kontrolleri zaten gönderilmiş olabilir.'))
            return checks
        checks.qsb_sent = True
        marked.qsb_send_ok = False
        self.qsb_last_check_ids = checks
        if not send_mail:
            return checks
        template = self.env.ref(
            'quality_status_badge.mail_template_qsb_send',
            raise_if_not_found=False)
        if not template:
            raise UserError(_('Kalite bildirimi e-posta şablonu bulunamadı.'))
        partners = self._qsb_quality_partners()
        if not partners:
            raise UserError(_(
                'Quality / User grubunda e-posta adresi tanımlı üye '
                'bulunamadı.'))
        mail_id = template.send_mail(
            self.id, force_send=True, raise_exception=False,
            email_values={'recipient_ids': [(6, 0, partners.ids)]})
        mail = (self.env['mail.mail'].browse(mail_id)
                if isinstance(mail_id, int)
                else mail_id).exists()
        target = chatter_record or self
        if mail and mail.mail_message_id.exists():
            mail.mail_message_id.write(
                {'model': target._name, 'res_id': target.id})
        return checks

    def action_qsb_send_quality(self):
        self.ensure_one()
        self._qsb_send_marked()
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
