# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    can_split = fields.Boolean(compute='_compute_can_split')

    @api.depends('state', 'display_type')
    def _compute_can_split(self):
        for line in self:
            line.can_split = (
                line.state == 'draft' and not line.display_type)

    def action_open_split_wizard(self):
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_(
                'Satır parçalama yalnızca taslak (Teklif Talebi) '
                'durumundaki siparişlerde kullanılabilir.'))
        if self.display_type:
            raise UserError(_('Bölüm ve not satırları parçalanamaz.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Satırı Parçala'),
            'res_model': 'purchase.order.line.split.wizard',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
            'context': {'default_line_id': self.id},
        }
