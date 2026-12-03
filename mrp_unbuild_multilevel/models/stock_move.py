# -*- coding: utf-8 -*-
from odoo import fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    unbuild_line_id = fields.Many2one(
        'mrp.unbuild.line', 'Unbuild Component Line',
        index='btree_not_null', copy=False, readonly=True, check_company=True)
