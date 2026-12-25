# -*- coding: utf-8 -*-
from odoo import models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_confirm(self):
        self.mapped('order_line.product_id').check_card_completion()
        return super().action_confirm()
