# -*- coding: utf-8 -*-
from odoo import models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        wiz = self.env['product.field.authorization']._pcc_guard_action(self, 
            'button_validate', self.mapped('move_ids.product_id'))
        if wiz:
            return wiz
        return super().button_validate()
