# -*- coding: utf-8 -*-
from odoo import fields, models


class MrpBomComparisonLine(models.Model):
    _name = "mrp.bom.comparison.line"
    _description = "BoM Comparison Line"
    _order = "id"

    comparison_id = fields.Many2one(
        "mrp.bom.comparison", required=True, ondelete="cascade")
    product_id = fields.Many2one(
        "product.product", string="Bileşen", required=True)
    product_code = fields.Char(
        related="product_id.default_code", string="Bileşen Kodu")
    product_name = fields.Char(
        related="product_id.name", string="Bileşen Adı")
    qty_1 = fields.Float(
        string="1. Reçete Miktarı", digits="Product Unit")
    qty_2 = fields.Float(
        string="2. Reçete Miktarı", digits="Product Unit")
    diff_qty = fields.Float(
        string="Fark", digits="Product Unit")
    uom_id = fields.Many2one(
        related="product_id.uom_id", string="Birim")
    component_type = fields.Selection(
        [("raw", "H"), ("semi", "Y")], string="Tür")
    action = fields.Selection(
        [("add", "Eklenmeli"), ("remove", "Çıkarılacak")],
        string="Aksiyon")

    def action_open_product(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "product.product",
            "res_id": self.product_id.id,
            "view_mode": "form",
            "target": "current",
        }
