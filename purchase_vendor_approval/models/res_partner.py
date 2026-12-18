# -*- coding: utf-8 -*-
from markupsafe import Markup

from odoo import _, fields, models
from odoo.exceptions import AccessError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    vendor_approved = fields.Boolean(
        string='Onaylı Tedarikçi', tracking=True, copy=False,
        help='İşaretliyse bu tedarikçi için satınalma siparişi '
             'onaylanabilir. Yalnızca Tedarikçi Onay Yetkilisi '
             'grubundaki kullanıcılar değiştirebilir.')
    vendor_approval_requested = fields.Boolean(
        string='Onay Talebi Gönderildi', copy=False, readonly=True,
        tracking=True)

    def write(self, vals):
        if ('vendor_approved' in vals and not self.env.su
                and not self.env.user.has_group(
                    'purchase_vendor_approval.group_vendor_approver')):
            raise AccessError(_(
                'Tedarikçi onayını yalnızca Tedarikçi Onay Yetkilisi '
                'grubundaki kullanıcılar değiştirebilir.'))
        return super().write(vals)

    def action_approve_vendor(self):
        self.ensure_one()
        self.write({
            'vendor_approved': True,
            'vendor_approval_requested': False,
        })
        self.message_post(body=Markup(
            _('Tedarikçi onaylandı.<br/><strong>Onaylayan:</strong> %s')
            % self.env.user.display_name))
        return True
