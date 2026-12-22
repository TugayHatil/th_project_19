# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PurchaseRequestLine(models.Model):
    _inherit = 'purchase.request.line'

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

    @api.depends('purchase_lines')
    def _compute_line_permissions(self):
        for line in self:
            line.can_delete = not line.purchase_lines

    def _can_be_deleted(self):
        """Bağlı satınalma siparişi satırı olmayan satırlar
        talep durumundan bağımsız silinebilir."""
        self.ensure_one()
        if not self.purchase_lines:
            return True
        return super()._can_be_deleted()

    def action_delete_line(self):
        for line in self:
            if line.purchase_lines:
                raise UserError(_(
                    '"%(product)s" talep satırına bağlı satınalma siparişi '
                    'satırı bulunduğu için silinemez.',
                    product=line.product_id.display_name))
        for line in self:
            product = line.product_id.display_name
            request = line.request_id
            line.unlink()
            request.message_post(
                body=_('"%s" talep satırı silindi.', product))
        return {'type': 'ir.actions.act_window_close'}
