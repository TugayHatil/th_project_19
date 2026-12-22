# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PurchaseRequestLine(models.Model):
    _inherit = 'purchase.request.line'

    can_cancel = fields.Boolean(
        compute='_compute_line_permissions', compute_sudo=True)
    can_delete = fields.Boolean(
        compute='_compute_line_permissions', compute_sudo=True)
    display_state = fields.Selection(
        selection='_selection_display_state', compute='_compute_display_state',
        string='Talep Durumu')

    @api.model
    def _selection_display_state(self):
        states = list(
            self.env['purchase.request']._fields['state']
            .get_description(self.env)['selection'])
        return states + [('cancelled', 'İptal Edildi')]

    @api.depends('cancelled', 'request_state')
    def _compute_display_state(self):
        for line in self:
            line.display_state = (
                'cancelled' if line.cancelled else line.request_state)

    @api.depends('cancelled', 'purchase_lines', 'request_state')
    def _compute_line_permissions(self):
        for line in self:
            line.can_cancel = (
                not line.cancelled
                and not line.purchase_lines
                and line.request_state not in ('draft', 'cancel'))
            line.can_delete = line.cancelled and not line.purchase_lines

    def _can_be_deleted(self):
        """İptal edilmiş ve bağlı sipariş satırı olmayan satırlar
        talep onaylıyken de silinebilir."""
        self.ensure_one()
        if self.cancelled and not self.purchase_lines:
            return True
        return super()._can_be_deleted()

    def action_cancel_line(self):
        for line in self:
            if line.purchase_lines:
                raise UserError(_(
                    '"%(product)s" talep satırına bağlı satınalma siparişi '
                    'satırı bulunduğu için iptal edilemez.',
                    product=line.product_id.display_name))
            if line.request_state in ('draft', 'cancel'):
                raise UserError(_(
                    '"%(product)s" satırı için iptal işlemi gerekmiyor; '
                    'talep taslağında doğrudan silinebilir.',
                    product=line.product_id.display_name))
        self.write({'cancelled': True})
        for line in self:
            line.request_id.message_post(
                body=_('"%(product)s" talep satırı iptal edildi.',
                       product=line.product_id.display_name))
        return True

    def action_delete_line(self):
        self.ensure_one()
        if not self.cancelled:
            raise UserError(_(
                'Satırı silmeden önce iptal etmeniz gerekir.'))
        product = self.product_id.display_name
        request = self.request_id
        self.unlink()
        request.message_post(
            body=_('"%s" talep satırı silindi.', product))
        return {'type': 'ir.actions.act_window_close'}
