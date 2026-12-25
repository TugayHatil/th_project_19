# -*- coding: utf-8 -*-
from odoo import models


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    def action_confirm(self):
        (self.mapped('product_id')
         | self.mapped('move_raw_ids.product_id')).check_card_completion()
        return super().action_confirm()
