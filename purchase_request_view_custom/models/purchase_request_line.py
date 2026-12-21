# -*- coding: utf-8 -*-
from odoo import api, fields, models


class PurchaseRequestLine(models.Model):
    _inherit = 'purchase.request.line'

    remaining_qty = fields.Float(
        string='Remaining Quantity',
        digits='Product Unit',
        compute='_compute_remaining_qty',
    )
    purchase_group = fields.Selection(
        related='product_id.purchase_group',
        string='Satınalma Grubu',
    )
    mip_no = fields.Many2one(
        'mip.definition',
        related='product_id.mip_no',
        string='MİP No',
    )

    @api.depends('product_qty', 'purchased_qty')
    def _compute_remaining_qty(self):
        for rec in self:
            rec.remaining_qty = rec.product_qty - rec.purchased_qty
