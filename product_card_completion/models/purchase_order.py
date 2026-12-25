# -*- coding: utf-8 -*-
from odoo import models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def button_confirm(self):
        self.mapped('order_line.product_id').check_card_completion()
        return super().button_confirm()
