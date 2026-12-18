# -*- coding: utf-8 -*-
from markupsafe import Markup

from odoo import _, fields, models
from odoo.exceptions import UserError


class PurchaseVendorApprovalWizard(models.TransientModel):
    _name = 'purchase.vendor.approval.wizard'
    _description = 'Tedarikçi Onay Uyarısı'

    order_id = fields.Many2one(
        'purchase.order', string='Satınalma Siparişi',
        required=True, readonly=True)
    partner_id = fields.Many2one(
        related='order_id.partner_id', string='Tedarikçi')

    def action_send_approval_request(self):
        self.ensure_one()
        partner = self.partner_id
        approvers = self.env.ref(
            'purchase_vendor_approval.group_vendor_approver').user_ids
        recipients = approvers.partner_id.filtered(
            lambda p: p.active and p.email)
        if not recipients:
            raise UserError(_(
                'Tedarikçi Onay Yetkilisi grubunda e-posta adresi '
                'tanımlı kullanıcı bulunamadı.'))

        base_url = self.env['ir.config_parameter'].sudo().get_param(
            'web.base.url')
        view_url = '%s/web#id=%d&model=res.partner&view_type=form' % (
            base_url, partner.id)
        approve_url = '%s/vendor_approval/approve/%d' % (
            base_url, partner.id)

        button_style = ('display:inline-block;padding:10px 20px;margin-right:8px;'
                        'color:#ffffff;text-decoration:none;border-radius:4px;'
                        'font-weight:bold;')
        body = Markup("""
            <p>%(intro)s</p>
            <p>
                <strong>%(vendor_label)s:</strong> %(vendor)s<br/>
                <strong>%(order_label)s:</strong> %(order)s<br/>
                <strong>%(user_label)s:</strong> %(user)s
            </p>
            <p>
                <a href="%(view_url)s"
                   style="%(style)sbackground-color:#714B67;">%(view)s</a>
                <a href="%(approve_url)s"
                   style="%(style)sbackground-color:#28a745;">%(approve)s</a>
            </p>
            <p><small>%(note)s</small></p>
        """) % {
            'intro': _('Aşağıdaki tedarikçi için onay talebi gönderildi:'),
            'vendor_label': _('Tedarikçi'),
            'vendor': partner.display_name,
            'order_label': _('Sipariş'),
            'order': self.order_id.display_name,
            'user_label': _('Talep Eden'),
            'user': self.env.user.display_name,
            'view_url': view_url,
            'approve_url': approve_url,
            'style': button_style,
            'view': _('Görüntüle'),
            'approve': _('Onayla'),
            'note': _('"Onayla" bağlantısı yalnızca Tedarikçi Onay Yetkilisi '
                      'grubundaki kullanıcılar için çalışır.'),
        }

        self.env['mail.mail'].sudo().create({
            'subject': _('Tedarikçi Onay Talebi: %s', partner.display_name),
            'body_html': body,
            'email_to': ','.join(recipients.mapped('email')),
            'auto_delete': True,
        }).send()

        partner.write({'vendor_approval_requested': True})
        partner.message_post(body=Markup(_(
            'Tedarikçi onay talebi gönderildi.<br/>'
            '<strong>Talep Eden:</strong> %(user)s<br/>'
            '<strong>İlgili Sipariş:</strong> %(order)s')) % {
            'user': self.env.user.display_name,
            'order': self.order_id.display_name})
        self.order_id.message_post(body=Markup(_(
            '%(vendor)s tedarikçisi onaylı olmadığı için sipariş '
            'onaylanamadı; onay talebi yetkililere gönderildi.',
            vendor=partner.display_name)))
        return {'type': 'ir.actions.act_window_close'}
