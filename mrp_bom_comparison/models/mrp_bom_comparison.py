# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tools import float_is_zero


class MrpBomComparison(models.Model):
    _name = "mrp.bom.comparison"
    _description = "BoM Comparison"
    _order = "id desc"

    name = fields.Char(
        string="Referans", copy=False, readonly=True, default=_("Yeni"))
    state = fields.Selection(
        [("draft", "Taslak"), ("done", "Karşılaştırıldı")],
        default="draft", readonly=True, copy=False)
    company_id = fields.Many2one(
        "res.company", default=lambda self: self.env.company,
        required=True)

    bom_id_1 = fields.Many2one(
        "mrp.bom", string="1. Reçete", required=True, copy=False,
        domain="[('company_id', 'in', [company_id, False])]")
    bom_id_2 = fields.Many2one(
        "mrp.bom", string="2. Reçete", required=True, copy=False,
        domain="[('company_id', 'in', [company_id, False])]")
    product_tmpl_id_1 = fields.Many2one(
        related="bom_id_1.product_tmpl_id", string="Ürün")
    product_id_1 = fields.Many2one(
        related="bom_id_1.product_id", string="Varyant")
    product_qty_1 = fields.Float(
        related="bom_id_1.product_qty", string="Reçete Miktarı")
    product_uom_id_1 = fields.Many2one(
        related="bom_id_1.product_uom_id", string="Birim")
    qty_display_1 = fields.Char(
        compute="_compute_qty_display", string="Reçete Miktarı")
    product_tmpl_id_2 = fields.Many2one(
        related="bom_id_2.product_tmpl_id", string="Ürün")
    product_id_2 = fields.Many2one(
        related="bom_id_2.product_id", string="Varyant")
    product_qty_2 = fields.Float(
        related="bom_id_2.product_qty", string="Reçete Miktarı")
    product_uom_id_2 = fields.Many2one(
        related="bom_id_2.product_uom_id", string="Birim")
    qty_display_2 = fields.Char(
        compute="_compute_qty_display", string="Reçete Miktarı")

    qty_1 = fields.Float(
        string="Karşılaştırma Miktarı", default=1.0,
        digits="Product Unit", copy=False)
    qty_2 = fields.Float(
        string="Karşılaştırma Miktarı", default=1.0,
        digits="Product Unit", copy=False)
    multi_level = fields.Boolean(string="Çok Kademeli", copy=False)

    line_ids = fields.One2many(
        "mrp.bom.comparison.line", "comparison_id",
        string="Farklar", readonly=True, copy=False)
    line_count = fields.Integer(compute="_compute_line_count")

    @api.depends("line_ids")
    def _compute_line_count(self):
        for rec in self:
            rec.line_count = len(rec.line_ids)

    @api.depends(
        "product_qty_1", "product_uom_id_1",
        "product_qty_2", "product_uom_id_2")
    def _compute_qty_display(self):
        for rec in self:
            for side in ("1", "2"):
                qty = rec[f"product_qty_{side}"]
                uom = rec[f"product_uom_id_{side}"]
                rec[f"qty_display_{side}"] = (
                    f"{qty:g} {uom.name or ''}".strip())

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("name") or vals["name"] == _("Yeni"):
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "mrp.bom.comparison") or _("Yeni")
        return super().create(vals_list)

    @api.onchange("bom_id_1")
    def _onchange_bom_id_1(self):
        if self.bom_id_1:
            self.qty_1 = self.bom_id_1.product_qty

    @api.onchange("bom_id_2")
    def _onchange_bom_id_2(self):
        if self.bom_id_2:
            self.qty_2 = self.bom_id_2.product_qty

    @api.onchange("bom_id_1", "bom_id_2", "qty_1", "qty_2", "multi_level")
    def _onchange_reset_result(self):
        if self.state != "draft" or self.line_ids:
            self.state = "draft"
            self.update({"line_ids": [Command.clear()]})

    # ------------------------------------------------------------------
    # Comparison
    # ------------------------------------------------------------------
    def _collect_components(self, bom, qty):
        """Return {product.product: total qty in the product's own UoM}
        needed to produce `qty` (in the BoM's own UoM) of `bom`."""
        result = defaultdict(float)
        if not bom:
            return result
        if self.multi_level:
            self._explode(bom, qty, bom.product_uom_id, result, (bom.id,))
        else:
            factor = qty / (bom.product_qty or 1.0)
            for line in bom.bom_line_ids:
                result[line.product_id] += (
                    line.product_uom_id._compute_quantity(
                        line.product_qty * factor, line.product_id.uom_id))
        return result

    def _explode(self, bom, qty, uom, result, path):
        """Recursively explode `bom`; `qty` is expressed in `uom`."""
        factor = uom._compute_quantity(
            qty, bom.product_uom_id) / (bom.product_qty or 1.0)
        for line in bom.bom_line_ids:
            comp = line.product_id
            comp_qty = line.product_uom_id._compute_quantity(
                line.product_qty * factor, comp.uom_id)
            child = line.child_bom_id
            if child:
                if child.id in path:
                    raise UserError(_(
                        "Döngüsel ürün ağacı tespit edildi: %(bom)s "
                        "kendi içinde tekrar geçiyor.",
                        bom=child.display_name))
                self._explode(
                    child, comp_qty, comp.uom_id, result, path + (child.id,))
            else:
                result[comp] += comp_qty

    def action_compare(self):
        for rec in self:
            if not rec.bom_id_1 or not rec.bom_id_2:
                raise UserError(_(
                    "Karşılaştırma için iki reçete de seçilmelidir."))
            qty_1 = rec._collect_components(rec.bom_id_1, rec.qty_1)
            qty_2 = rec._collect_components(rec.bom_id_2, rec.qty_2)
            commands = [Command.clear()]
            for product in sorted(
                    qty_1.keys() | qty_2.keys(),
                    key=lambda p: (p.default_code or "", p.name or "")):
                q1 = qty_1.get(product, 0.0)
                q2 = qty_2.get(product, 0.0)
                diff = q1 - q2
                if float_is_zero(
                        diff,
                        precision_rounding=product.uom_id.rounding):
                    continue
                commands.append(Command.create({
                    "product_id": product.id,
                    "qty_1": q1,
                    "qty_2": q2,
                    "diff_qty": diff,
                    "action": "add" if diff > 0 else "remove",
                }))
            rec.line_ids = commands
            rec.state = "done"
        return True
