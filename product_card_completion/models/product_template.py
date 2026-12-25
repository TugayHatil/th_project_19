# -*- coding: utf-8 -*-
from odoo import models


class ProductTemplate(models.Model):
    _name = 'product.template'
    _inherit = ['product.template', 'product.card.mixin']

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
                '.product_template_card_completion_dialog').id, 'form')],
            'target': 'new',
        }
