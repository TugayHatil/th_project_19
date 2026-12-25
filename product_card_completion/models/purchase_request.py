# -*- coding: utf-8 -*-
from odoo import models


class PurchaseRequest(models.Model):
    _inherit = 'purchase.request'

    def button_approve(self):
        self.mapped('line_ids.product_id').check_card_completion()
        return super().button_approve()
