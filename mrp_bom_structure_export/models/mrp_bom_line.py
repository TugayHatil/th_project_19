# -*- coding: utf-8 -*-
from odoo import fields, models


class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'

    component_type = fields.Selection([
        ('raw', 'H'),
        ('semi', 'Y'),
    ], string='Type', compute='_compute_component_type',
        help="H: raw material, Y: semi-finished product.")

    def _compute_component_type(self):
        bom_model = self.env['mrp.bom']
        for line in self:
            line.component_type = 'raw'
            if line.product_id:
                bom = bom_model._bom_find(
                    line.product_id,
                    company_id=line.company_id.id or self.env.company.id,
                    bom_type='normal',
                ).get(line.product_id)
                if bom:
                    line.component_type = 'semi'
