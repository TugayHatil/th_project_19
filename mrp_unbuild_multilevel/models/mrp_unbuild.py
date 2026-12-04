# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .mrp_unbuild_line import KEY_SEPARATOR

SYNC_TRIGGER_FIELDS = {
    'product_id', 'bom_id', 'product_qty', 'product_uom_id', 'mo_id', 'company_id', 'component_line_ids',
}
LINE_VALUE_FIELDS = (
    'key', 'sequence', 'product_id', 'bom_line_id', 'origin_move_id', 'bom_id', 'product_qty',
    'product_uom_id', 'component_type', 'disassembly_action', 'scrap_qty',
)


class MrpUnbuild(models.Model):
    _inherit = 'mrp.unbuild'

    component_line_ids = fields.One2many(
        'mrp.unbuild.line', 'unbuild_id', 'Components', copy=False)
    scrap_location_id = fields.Many2one(
        'stock.location', 'Scrap Location',
        domain="[('usage', '=', 'inventory')]", check_company=True,
        compute='_compute_scrap_location_id', store=True, readonly=False, precompute=True,
        help="Location receiving the scrapped components and semi-finished products.")
    scrap_ids = fields.One2many('stock.scrap', 'unbuild_id', 'Scraps', copy=False)
    scrap_count = fields.Integer('Scraps', compute='_compute_scrap_count')

    @api.depends('scrap_ids')
    def _compute_scrap_count(self):
        for unbuild in self:
            unbuild.scrap_count = len(unbuild.scrap_ids)

    @api.depends('company_id')
    def _compute_scrap_location_id(self):
        Location = self.env['stock.location']
        for unbuild in self:
            company = unbuild.company_id
            if unbuild.scrap_location_id and unbuild.scrap_location_id.company_id in (company, Location.company_id):
                continue
            inventory_loss_id = self.env['ir.default'].sudo()._get(
                'product.template', 'property_stock_inventory', company_id=company.id)
            locations = Location.search([
                ('usage', '=', 'inventory'), ('company_id', 'in', [company.id, False]),
            ], order='company_id, id')
            unbuild.scrap_location_id = locations.filtered(lambda l: l.id != inventory_loss_id)[:1] or locations[:1]

    # ------------------------------------------------------------------
    # Component hierarchy
    # ------------------------------------------------------------------

    def _ml_find_boms(self, products):
        # same picking type restriction as bom.explode: a BoM pinned to another
        # operation type must not be used to disassemble this product
        return self.env['mrp.bom']._bom_find(
            products, picking_type=self.bom_id.picking_type_id,
            company_id=self.company_id.id, bom_type='normal')

    def _ml_is_manufactured(self, product):
        return bool(product.route_ids.rule_ids.filtered(lambda r: r.action == 'manufacture'))

    def _ml_root_components(self):
        """Level 1 components, mirroring what the standard unbuild produces."""
        self.ensure_one()
        components = []
        if not self.product_id or not self.product_qty or self.product_qty <= 0:
            return components
        if self.mo_id:
            if not self.mo_id.qty_produced:
                return components
            factor = self.product_qty / self.mo_id.product_uom_id._compute_quantity(
                self.mo_id.qty_produced, self.product_uom_id)
            for raw_move in self.mo_id.move_raw_ids.filtered(lambda m: m.state == 'done'):
                origin_id = raw_move._origin.id or raw_move.id
                components.append({
                    'segment': 'm%s' % origin_id,
                    'product': raw_move.product_id,
                    'qty': raw_move.quantity * factor,
                    'uom': raw_move.product_uom,
                    'bom_line': raw_move.bom_line_id,
                    'origin_move': raw_move,
                })
        elif self.bom_id and self.product_uom_id:
            factor = self.product_uom_id._compute_quantity(
                self.product_qty, self.bom_id.product_uom_id) / self.bom_id.product_qty
            components = self._ml_explode(self.bom_id, self.product_id, factor)
        return components

    def _ml_explode(self, bom, product, factor):
        _boms, lines = bom.explode(product, factor, picking_type=bom.picking_type_id)
        components = []
        for bom_line, line_data in lines:
            parent_line = line_data.get('parent_line')
            segment = 'b%s' % bom_line.id
            if parent_line:
                segment = 'b%s-%s' % (parent_line.id, bom_line.id)
            components.append({
                'segment': segment,
                'product': bom_line.product_id,
                'qty': line_data['qty'],
                'uom': bom_line.product_uom_id,
                'bom_line': bom_line,
                'origin_move': self.env['stock.move'],
            })
        return components

    def _ml_build_tree(self, previous, raise_error=True):
        """Compute the expected component lines.

        :param previous: dict key -> {'disassembly_action', 'scrap_qty'} of the current lines
        :return: (list of line values in display order, list of warning messages)
        """
        self.ensure_one()
        result = []
        warnings = []

        def fail(message):
            if raise_error:
                raise UserError(message)
            warnings.append(message)

        def walk(components, parent_key, ancestors):
            products = self.env['product.product'].concat(*[c['product'] for c in components])
            bom_by_product = self._ml_find_boms(products) if products else {}
            used_keys = defaultdict(int)
            for comp in components:
                product = comp['product']
                key = comp['segment']
                if parent_key:
                    key = parent_key + KEY_SEPARATOR + key
                used_keys[key] += 1
                if used_keys[key] > 1:
                    key = '%s#%s' % (key, used_keys[key])
                prev = previous.get(key, {})
                bom = bom_by_product.get(product) or self.env['mrp.bom']
                prev_bom_id = prev.get('bom_id')
                if prev_bom_id:
                    prev_bom = self.env['mrp.bom'].browse(prev_bom_id)
                    # a BoM the user picked for this line stays picked, as long
                    # as it still manufactures this product
                    if prev_bom.exists() and prev_bom.type == 'normal' \
                            and product in prev_bom.product_tmpl_id.product_variant_ids:
                        bom = prev_bom
                is_semi = bool(bom) or self._ml_is_manufactured(product)
                action = prev.get('disassembly_action') or 'keep'
                if action not in ('keep', 'disassemble') or not is_semi:
                    action = 'keep'
                qty = comp['qty']
                uom = comp['uom']
                if action == 'disassemble' and not bom:
                    fail(_("%(product)s cannot be disassembled: no active manufacturing bill of "
                           "material was found for this product.", product=product.display_name))
                    action = 'keep'
                if action == 'disassemble' and (product in ancestors or
                                                bom.bom_line_ids.product_id & (ancestors | product)):
                    fail(_("%(product)s cannot be disassembled: its bill of material %(bom)s "
                           "creates a circular (recursive) hierarchy.",
                           product=product.display_name, bom=bom.display_name))
                    action = 'keep'
                scrap_qty = 0.0 if action == 'disassemble' else (prev.get('scrap_qty') or 0.0)
                if uom.compare(scrap_qty, qty) > 0:
                    scrap_qty = qty
                if uom.compare(scrap_qty, 0.0) < 0:
                    scrap_qty = 0.0
                result.append({
                    'key': key,
                    'sequence': len(result) + 1,
                    'product_id': product.id,
                    'bom_line_id': comp['bom_line'].id,
                    'origin_move_id': comp['origin_move']._origin.id or comp['origin_move'].id,
                    'bom_id': bom.id,
                    'product_qty': qty,
                    'product_uom_id': uom.id,
                    'component_type': 'semi' if is_semi else 'raw',
                    'disassembly_action': action,
                    'scrap_qty': scrap_qty,
                })
                if action == 'disassemble':
                    factor = uom._compute_quantity(qty, bom.product_uom_id) / bom.product_qty
                    walk(self._ml_explode(bom, product, factor), key, ancestors | product)

        walk(self._ml_root_components(), False, self.product_id)
        return result, warnings

    @staticmethod
    def _ml_previous(lines):
        previous = {}
        for line in lines:
            if not line.key:
                continue
            # is_disassemble carries the pending checkbox value during onchanges,
            # before its inverse has written disassembly_action
            action = 'disassemble' if line.is_disassemble else 'keep'
            previous[line.key] = {
                'disassembly_action': action,
                'scrap_qty': line.scrap_qty,
                'bom_id': line.bom_id.id,
            }
        return previous

    @staticmethod
    def _ml_value(record, fname):
        value = record[fname]
        if isinstance(value, models.BaseModel):
            return value._origin.id or value.id
        return value

    @api.onchange('product_id', 'bom_id', 'mo_id', 'product_qty', 'product_uom_id', 'company_id',
                  'component_line_ids')
    def _onchange_component_lines(self):
        Line = self.env['mrp.unbuild.line']
        current = {line.key: line for line in self.component_line_ids if line.key}
        tree, warnings = self._ml_build_tree(self._ml_previous(self.component_line_ids), raise_error=False)
        lines = Line
        for vals in tree:
            line = current.get(vals['key'])
            if line:
                for fname, value in vals.items():
                    if self._ml_value(line, fname) != value:
                        line[fname] = value
            else:
                line = Line.new(vals)
            lines += line
        self.component_line_ids = lines
        if warnings:
            return {'warning': {'title': _("Disassembly not possible"), 'message': '\n'.join(warnings)}}

    def _sync_component_lines(self):
        """Server-side normalisation of the component hierarchy (same rules as the onchange)."""
        for unbuild in self.with_context(mrp_unbuild_ml_skip_sync=True, mrp_unbuild_ml_internal=True):
            if unbuild.state != 'draft':
                continue
            current = {line.key: line for line in unbuild.component_line_ids}
            tree, _warnings = unbuild._ml_build_tree(unbuild._ml_previous(unbuild.component_line_ids))
            commands = []
            expected_keys = set()
            for vals in tree:
                expected_keys.add(vals['key'])
                line = current.get(vals['key'])
                if line:
                    changes = {f: v for f, v in vals.items() if unbuild._ml_value(line, f) != v}
                    if changes:
                        commands.append(fields.Command.update(line.id, changes))
                else:
                    commands.append(fields.Command.create(vals))
            obsolete = unbuild.component_line_ids.filtered(lambda l: l.key not in expected_keys)
            # children first, so the cascading parent link does not delete them twice
            commands = [
                fields.Command.delete(line.id) for line in obsolete.sorted('level', reverse=True)
            ] + commands
            if commands:
                super(MrpUnbuild, unbuild).write({'component_line_ids': commands})
        return True

    @api.model_create_multi
    def create(self, vals_list):
        unbuilds = super(MrpUnbuild, self.with_context(mrp_unbuild_ml_skip_sync=True)).create(vals_list)
        unbuilds = unbuilds.with_env(self.env)
        for unbuild, vals in zip(unbuilds, vals_list):
            # an explicit bom_id passed at create time is discarded by the
            # product-driven bom compute; re-apply it so imports/API calls honor it
            if vals.get('bom_id') and not vals.get('mo_id') \
                    and unbuild.bom_id.id != vals['bom_id']:
                unbuild.bom_id = vals['bom_id']
        if not self.env.context.get('mrp_unbuild_ml_skip_sync'):
            unbuilds._sync_component_lines()
        return unbuilds

    def write(self, vals):
        if 'component_line_ids' in vals and any(u.state == 'done' for u in self) \
                and not self.env.context.get('mrp_unbuild_ml_internal'):
            raise UserError(_("The components of a done unbuild order cannot be modified."))
        res = super(MrpUnbuild, self.with_context(mrp_unbuild_ml_skip_sync=True)).write(vals)
        if SYNC_TRIGGER_FIELDS & set(vals) and not self.env.context.get('mrp_unbuild_ml_skip_sync'):
            self._sync_component_lines()
        return res

    # ------------------------------------------------------------------
    # Validation / stock moves
    # ------------------------------------------------------------------

    def action_view_scraps(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('stock.action_stock_scrap')
        action['domain'] = [('unbuild_id', '=', self.id)]
        action['context'] = dict(self.env.context, default_unbuild_id=self.id)
        return action

    def action_unbuild(self):
        self.ensure_one()
        if self.state == 'done':
            raise UserError(_("The unbuild order %(name)s is already done.", name=self.display_name))
        self._sync_component_lines()
        self._ml_check_before_unbuild()
        res = super().action_unbuild()
        self._ml_scrap_components()
        return res

    def _ml_scrap_components(self):
        """Route the scrapped part of every component line through the standard
        scrap flow: a stock.scrap order validated once the recovered components
        have reached the destination location."""
        self.ensure_one()
        Scrap = self.env['stock.scrap']
        for line in self.component_line_ids:
            if line.disassembly_action == 'disassemble' or line.product_uom_id.is_zero(line.scrap_qty):
                continue
            scrap = Scrap.create({
                'unbuild_id': self.id,
                'product_id': line.product_id.id,
                'product_uom_id': line.product_uom_id.id,
                'scrap_qty': line.scrap_qty,
                'location_id': self.location_dest_id.id,
                'scrap_location_id': self.scrap_location_id.id,
                'origin': self.name,
                'company_id': self.company_id.id,
            })
            scrap.action_validate()

    def _ml_check_before_unbuild(self):
        self.ensure_one()
        lines = self.component_line_ids
        needs_scrap = lines.filtered(
            lambda l: l.disassembly_action != 'disassemble' and not l.product_uom_id.is_zero(l.scrap_qty))
        if needs_scrap and not self.scrap_location_id:
            raise UserError(_("Please set a scrap location to scrap components."))
        tracked = lines.filtered(lambda l: l.level > 1 and l.product_id.tracking != 'none')
        if tracked:
            raise UserError(_(
                "Lot/serial tracked components cannot be recovered from a disassembled "
                "semi-finished product: %(products)s",
                products=', '.join(tracked.product_id.mapped('display_name'))))

    def _generate_produce_moves(self):
        moves = super()._generate_produce_moves()
        result = self.env['stock.move']
        for unbuild in self:
            unbuild_moves = moves.filtered(lambda m: m.unbuild_id == unbuild)
            if unbuild.component_line_ids:
                unbuild_moves = unbuild._ml_apply_component_lines(unbuild_moves)
            result |= unbuild_moves
        return result

    def _ml_apply_component_lines(self, moves):
        """Replace the standard level 1 produce moves according to the component lines."""
        self.ensure_one()
        roots = self.component_line_ids.filtered(lambda l: not l.parent_line_id).sorted('sequence')
        if len(roots) != len(moves):
            raise UserError(_("The component lines of %(name)s are outdated, please reload the "
                              "unbuild order.", name=self.display_name))
        result = self.env['stock.move']
        remaining = moves
        for line in roots:
            if line.origin_move_id:
                move = remaining.filtered(lambda m: m.origin_returned_move_id == line.origin_move_id)[:1]
            else:
                move = remaining.filtered(lambda m: m.bom_line_id == line.bom_line_id
                                          and m.product_id == line.product_id)[:1]
            if not move:
                raise UserError(_("The component lines of %(name)s are outdated, please reload the "
                                  "unbuild order.", name=self.display_name))
            remaining -= move
            result |= self._ml_apply_line(line, move)
        return result

    def _ml_apply_line(self, line, move):
        move.unbuild_line_id = line
        if line.disassembly_action == 'disassemble':
            # The semi-finished product never enters the stock: its own move is
            # replaced by the moves of its components.
            move.unlink()
            moves = self.env['stock.move']
            for child in line.child_line_ids.sorted('sequence'):
                child_move = self._generate_move_from_bom_line(
                    child.product_id, child.product_uom_id, child.product_qty,
                    bom_line_id=child.bom_line_id.id)
                moves |= self._ml_apply_line(child, child_move)
            return moves
        # The whole line quantity is recovered to the destination location;
        # the scrapped part leaves the stock afterwards through a stock.scrap
        # order (see _ml_scrap_components).
        return move
