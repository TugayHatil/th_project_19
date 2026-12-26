# -*- coding: utf-8 -*-
from odoo import models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_confirm(self):
        wiz = self.env['product.field.authorization']._pcc_guard_action(self, 
            'action_confirm', self.mapped('order_line.product_id'))
        if wiz:
            return wiz
        return super().action_confirm()
