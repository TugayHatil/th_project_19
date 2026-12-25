# -*- coding: utf-8 -*-
from odoo import api, models, _


class PurchaseRequestLine(models.Model):
    _inherit = 'purchase.request.line'

    @api.onchange('product_id')
    def _onchange_product_card_completion(self):
        if self.product_id:
            missing = self.product_id._card_missing_descriptions()
            if missing:
                return {'warning': {
                    'title': _('Eksik ürün kartı'),
                    'message': _(
                        '%s ürünü operasyonel kullanıma uygun değildir. '
                        'Eksik bilgiler: %s.',
                        self.product_id.display_name, ', '.join(missing)),
                }}

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines.mapped('product_id').check_card_completion()
        return lines

    def write(self, vals):
        result = super().write(vals)
        if 'product_id' in vals:
            self.mapped('product_id').check_card_completion()
        return result
