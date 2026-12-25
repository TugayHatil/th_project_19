# -*- coding: utf-8 -*-
from odoo import fields, models, _
from odoo.exceptions import UserError


class ProductProduct(models.Model):
    _name = 'product.product'
    _inherit = ['product.product', 'product.card.mixin']

    auth_history_ids = fields.One2many(
        'product.field.history', 'product_id',
        string='Alan Geçmişi', readonly=True)

    def check_card_completion(self):
        """Zorunlu kart alanları eksik olan her ürünü listeleyen
        UserError fırlatır. Operasyonel doğrulama noktalarından
        (satış/satınalma/talep/üretim/transfer) çağrılır."""
        problems = []
        for product in self:
            missing = product._card_missing_descriptions()
            if missing:
                problems.append(_(
                    '- %s ürünü operasyonel kullanıma uygun değildir. '
                    'Eksik bilgiler: %s.',
                    product.display_name, ', '.join(missing)))
        if problems:
            raise UserError(_(
                'Eksik ürün kartları:\n%s', '\n'.join(problems)))

    def action_card_completion(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Ürün Kartı Tamamlanma',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(self.env.ref(
                'product_card_completion'
                '.product_product_card_completion_dialog').id, 'form')],
            'target': 'new',
        }
