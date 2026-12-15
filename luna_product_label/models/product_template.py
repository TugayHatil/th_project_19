# -*- coding: utf-8 -*-
from odoo import models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    def action_luna_label(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Luna Etiket',
            'res_model': 'luna.product.label.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_product_tmpl_id': self.id,
                'default_product_id': self.product_variant_id.id,
                'dialog_size': 'medium',
            },
        }
