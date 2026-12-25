# -*- coding: utf-8 -*-
from odoo import models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def action_luna_label(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': '',
            'res_model': 'luna.product.label.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_product_tmpl_id': self.product_tmpl_id.id,
                'default_product_id': self.id,
                'dialog_size': 'medium',
            },
        }
