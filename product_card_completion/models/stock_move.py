# -*- coding: utf-8 -*-
from odoo import api, models, _


class StockMove(models.Model):
    _inherit = 'stock.move'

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
