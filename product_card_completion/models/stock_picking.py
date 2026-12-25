# -*- coding: utf-8 -*-
from odoo import models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        self.mapped('move_ids.product_id').check_card_completion()
        return super().button_validate()
