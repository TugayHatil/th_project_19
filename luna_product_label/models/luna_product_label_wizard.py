# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError


class LunaProductLabelWizard(models.TransientModel):
    _name = 'luna.product.label.wizard'
    _description = 'Luna Ürün Etiketi Sihirbazı'

    product_tmpl_id = fields.Many2one('product.template', readonly=True)
    product_id = fields.Many2one('product.product', string='Ürün', required=True)
    label_100x135 = fields.Boolean('100 x 135 mm Dikey Etiket', default=True)
    label_40x80 = fields.Boolean('40 x 80 mm Yatay Etiket')
    qty = fields.Float('Miktar', digits='Product Unit', default=1.0, required=True)
    uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', readonly=True)
    print_date = fields.Date('Tarih', default=fields.Date.context_today)

    @api.onchange('product_tmpl_id')
    def _onchange_product_tmpl_id(self):
        if self.product_tmpl_id and self.product_id.product_tmpl_id != self.product_tmpl_id:
            self.product_id = self.product_tmpl_id.product_variant_id

    @api.onchange('label_100x135')
    def _onchange_label_100x135(self):
        if self.label_100x135:
            self.label_40x80 = False

    @api.onchange('label_40x80')
    def _onchange_label_40x80(self):
        if self.label_40x80:
            self.label_100x135 = False

    def action_print(self):
        self.ensure_one()
        if self.label_40x80:
            return self.env.ref(
                'luna_product_label.action_report_luna_product_label_40x80'
            ).report_action(self)
        if not self.label_100x135:
            raise UserError('Lütfen bir etiket ölçüsü seçin.')
        return self.env.ref(
            'luna_product_label.action_report_luna_product_label_100x135'
        ).report_action(self)
