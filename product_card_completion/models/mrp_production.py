# -*- coding: utf-8 -*-
from odoo import api, models, _


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    def action_confirm(self):
        (self.mapped('product_id')
         | self.mapped('move_raw_ids.product_id')).check_card_completion()
        return super().action_confirm()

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
        productions = super().create(vals_list)
        productions.mapped('product_id').check_card_completion()
        return productions

    def write(self, vals):
        result = super().write(vals)
        if 'product_id' in vals:
            self.mapped('product_id').check_card_completion()
        return result
