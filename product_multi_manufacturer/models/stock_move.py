# -*- coding: utf-8 -*-
from odoo import fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    mpn_ids = fields.Many2many(
        related='purchase_line_id.mpn_ids',
        string='MPN',
    )
