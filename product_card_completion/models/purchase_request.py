# -*- coding: utf-8 -*-
from odoo import models


class PurchaseRequest(models.Model):
    _inherit = 'purchase.request'

    def button_approve(self):
        wiz = self.env['product.field.authorization']._pcc_guard_action(self, 
            'button_approve', self.mapped('line_ids.product_id'))
        if wiz:
            return wiz
        return super().button_approve()
