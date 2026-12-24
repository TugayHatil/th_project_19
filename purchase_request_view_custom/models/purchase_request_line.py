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
    production_supervisor_no = fields.Many2one(
        'production.supervisor',
        related='product_id.production_supervisor_no',
        string='Production Supervisor No',
    )
    default_code = fields.Char(
        related='product_id.default_code',
        string='Internal Reference',
    )
    product_name = fields.Char(
        related='product_id.name',
        string='Product Name',
    )

    @api.depends('product_qty', 'purchased_qty')
    def _compute_remaining_qty(self):
        for rec in self:
            rec.remaining_qty = rec.product_qty - rec.purchased_qty
