# -*- coding: utf-8 -*-
from odoo import _, api, fields, models


class PurchaseRequestLineDeleteWizard(models.TransientModel):
    _name = 'purchase.request.line.delete.wizard'
    _description = 'Talep satırı silme onayı'

    line_ids = fields.Many2many('purchase.request.line', required=True)
    product_names = fields.Text(
        string='Silinecek Satırlar', compute='_compute_product_names',
        readonly=True)

    @api.depends('line_ids')
    def _compute_product_names(self):
        for wizard in self:
            wizard.product_names = '\n'.join(
                '- %s (%s)' % (line.product_id.display_name,
                               line.request_id.name)
                for line in wizard.line_ids)

    def action_confirm(self):
        self.mapped('line_ids').action_delete_line()
        return {'type': 'ir.actions.act_window_close'}

    def action_open(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Satırları Sil'),
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
