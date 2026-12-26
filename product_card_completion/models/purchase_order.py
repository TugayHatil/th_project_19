# -*- coding: utf-8 -*-
from odoo import models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def button_confirm(self):
        wiz = self.env['product.field.authorization']._pcc_guard_action(self, 
            'button_confirm', self.mapped('order_line.product_id'))
        if wiz:
            return wiz
        return super().button_confirm()
