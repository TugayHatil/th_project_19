# -*- coding: utf-8 -*-
from odoo import _, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def button_confirm(self):
        order = self._check_vendor_approved()
        if order:
            return order._action_vendor_approval_warning()
        return super().button_confirm()

    def button_approve(self, force=False):
        order = self._check_vendor_approved()
        if order:
            return order._action_vendor_approval_warning()
        return super().button_approve(force=force)

    def _check_vendor_approved(self):
        """Onaysız tedarikçili ilk siparişi döner; hepsi onaylıysa boş."""
        return self.filtered(
            lambda o: o.partner_id
            and not o.partner_id.vendor_approved)[:1]

    def _action_vendor_approval_warning(self):
        self.ensure_one()
        wizard = self.env['purchase.vendor.approval.wizard'].create({
            'order_id': self.id})
        return {
            'type': 'ir.actions.act_window',
            'name': _('Tedarikçi Onaysız'),
            'res_model': 'purchase.vendor.approval.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }
