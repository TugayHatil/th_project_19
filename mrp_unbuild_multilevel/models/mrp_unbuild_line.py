# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

KEY_SEPARATOR = '/'


class MrpUnbuildLine(models.Model):
    _name = 'mrp.unbuild.line'
    _description = "Unbuild Component Line"
    _order = 'unbuild_id, sequence, id'
    _check_company_auto = True

    unbuild_id = fields.Many2one(
        'mrp.unbuild', 'Unbuild Order', required=True, index=True, ondelete='cascade')
    company_id = fields.Many2one(related='unbuild_id.company_id', store=True, index=True)
    state = fields.Selection(related='unbuild_id.state')
    sequence = fields.Integer('Sequence', default=10)
    key = fields.Char(
        'Hierarchy Key', required=True, readonly=True, copy=False,
        help="Technical path of BoM lines/MO moves leading to this component. "
             "Identifies the line by its branch, not only by its product.")
    parent_line_id = fields.Many2one(
        'mrp.unbuild.line', 'Parent Line', compute='_compute_parent_line_id', store=True,
        index='btree_not_null', ondelete='cascade')
    child_line_ids = fields.One2many('mrp.unbuild.line', 'parent_line_id', 'Child Lines')
    level = fields.Integer('Level', compute='_compute_level', store=True)
    product_id = fields.Many2one(
        'product.product', 'Product', required=True, readonly=True, check_company=True)
    bom_line_id = fields.Many2one('mrp.bom.line', 'BoM Line', readonly=True, check_company=True)
    origin_move_id = fields.Many2one(
        'stock.move', 'Manufacturing Order Move', readonly=True, check_company=True)
    bom_id = fields.Many2one(
        'mrp.bom', 'Bill of Material', readonly=True, check_company=True,
        help="Bill of material used to disassemble this semi-finished product.")
    product_qty = fields.Float('Quantity', digits='Product Unit', readonly=True)
    product_uom_id = fields.Many2one('uom.uom', 'Unit', required=True, readonly=True)
    component_type = fields.Selection([
        ('raw', 'H'),
        ('semi', 'Y'),
    ], string='Type', required=True, default='raw', readonly=True,
        help="H: raw material, Y: semi-finished product.")
    disassembly_action = fields.Selection([
        ('keep', 'Return as a Whole'),
        ('disassemble', 'Disassemble'),
    ], string='Disassembly Action', required=True, default='keep')
    is_disassemble = fields.Boolean(
        'Disassemble', compute='_compute_is_disassemble',
        inverse='_inverse_is_disassemble')
    scrap_qty = fields.Float('Scrap Quantity', digits='Product Unit', default=0.0)
    good_qty = fields.Float(
        'Good Quantity', digits='Product Unit',
        compute='_compute_good_qty', store=True)
    move_ids = fields.One2many('stock.move', 'unbuild_line_id', 'Stock Moves', readonly=True)

    @api.depends('key', 'unbuild_id.component_line_ids.key')
    def _compute_parent_line_id(self):
        for line in self:
            parent_key = line._parent_key()
            parent = self.browse()
            if parent_key:
                parent = line.unbuild_id.component_line_ids.filtered(lambda l: l.key == parent_key)[:1]
            line.parent_line_id = parent

    @api.depends('key')
    def _compute_level(self):
        for line in self:
            line.level = (line.key or '').count(KEY_SEPARATOR) + 1

    @api.depends('disassembly_action')
    def _compute_is_disassemble(self):
        for line in self:
            line.is_disassemble = line.disassembly_action == 'disassemble'

    def _inverse_is_disassemble(self):
        for line in self:
            if line.component_type != 'semi':
                continue
            line.disassembly_action = 'disassemble' if line.is_disassemble else 'keep'

    @api.depends('product_qty', 'scrap_qty', 'disassembly_action')
    def _compute_good_qty(self):
        for line in self:
            if line.disassembly_action == 'disassemble':
                line.good_qty = 0.0
            else:
                line.good_qty = max(line.product_qty - line.scrap_qty, 0.0)

    def _parent_key(self):
        self.ensure_one()
        if not self.key or KEY_SEPARATOR not in self.key:
            return False
        return self.key.rsplit(KEY_SEPARATOR, 1)[0]

    @api.constrains('scrap_qty', 'product_qty')
    def _check_scrap_qty(self):
        for line in self:
            uom = line.product_uom_id
            if uom.compare(line.scrap_qty, 0.0) < 0:
                raise ValidationError(_(
                    "%(product)s: the scrap quantity cannot be negative.",
                    product=line.product_id.display_name))
            if uom.compare(line.scrap_qty, line.product_qty) > 0:
                raise ValidationError(_(
                    "%(product)s: the scrap quantity (%(scrap)s) cannot be greater than "
                    "the component quantity (%(qty)s).",
                    product=line.product_id.display_name,
                    scrap=line.scrap_qty, qty=line.product_qty))

    @api.constrains('disassembly_action', 'component_type', 'bom_id')
    def _check_disassembly_action(self):
        for line in self:
            if line.component_type == 'raw' and line.disassembly_action != 'keep':
                raise ValidationError(_(
                    "%(product)s is a raw material: only its scrap quantity can be set.",
                    product=line.product_id.display_name))
            if line.disassembly_action == 'disassemble' and not line.bom_id:
                raise ValidationError(line._no_bom_message())

    @api.constrains('key', 'unbuild_id')
    def _check_unique_key(self):
        for unbuild in self.unbuild_id:
            keys = unbuild.component_line_ids.mapped('key')
            if len(keys) != len(set(keys)):
                raise ValidationError(_("Duplicate component lines on %(unbuild)s.", unbuild=unbuild.display_name))

    def _no_bom_message(self):
        self.ensure_one()
        return _(
            "%(product)s cannot be disassembled: no active manufacturing bill of material "
            "was found for this product.", product=self.product_id.display_name)

    @api.onchange('disassembly_action')
    def _onchange_disassembly_action(self):
        if self.disassembly_action == 'disassemble' and not self.bom_id:
            self.disassembly_action = 'keep'
            return {'warning': {'title': _("Disassembly not possible"), 'message': self._no_bom_message()}}
        if self.component_type == 'raw' and self.disassembly_action != 'keep':
            self.disassembly_action = 'keep'

    @api.onchange('scrap_qty')
    def _onchange_scrap_qty(self):
        uom = self.product_uom_id
        if not uom:
            return
        if uom.compare(self.scrap_qty, 0.0) < 0:
            self.scrap_qty = 0.0
            return {'warning': {'title': _("Invalid scrap quantity"),
                                'message': _("The scrap quantity cannot be negative.")}}
        if uom.compare(self.scrap_qty, self.product_qty) > 0:
            self.scrap_qty = self.product_qty
            return {'warning': {'title': _("Invalid scrap quantity"),
                                'message': _("The scrap quantity cannot be greater than the component quantity.")}}

    def _check_editable(self):
        if self.env.context.get('mrp_unbuild_ml_internal'):
            return
        if any(line.unbuild_id.state == 'done' for line in self):
            raise UserError(_("The components of a done unbuild order cannot be modified."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('product_uom_id') and vals.get('product_id'):
                vals['product_uom_id'] = self.env['product.product'].browse(vals['product_id']).uom_id.id
        lines = super().create(vals_list)
        lines._check_editable()
        return lines

    def write(self, vals):
        self._check_editable()
        res = super().write(vals)
        if not self.env.context.get('mrp_unbuild_ml_skip_sync') and \
                {'disassembly_action', 'is_disassemble', 'scrap_qty'} & set(vals):
            self.unbuild_id.exists()._sync_component_lines()
        return res

    def unlink(self):
        self._check_editable()
        return super().unlink()
