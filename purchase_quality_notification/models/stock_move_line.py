# -*- coding: utf-8 -*-
from odoo import api, models


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    def _is_quality_controlled_receipt_line(self):
        return (
            self.picking_code == 'incoming'
            and self.product_id.product_tmpl_id.quality_purchase_ok
            and not self.location_dest_id.is_failure_location
        )

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        # Re-attach a pending check that lost its line (e.g. the user
        # zeroed the quantity and Odoo dropped the line) when a new
        # line appears for the same product on the same picking.
        Check = self.env['quality.check']
        for line in lines:
            if (line.state in ('done', 'cancel')
                    or not line._is_quality_controlled_receipt_line()):
                continue
            detached = Check.search([
                ('picking_id', '=', line.picking_id.id),
                ('product_id', '=', line.product_id.id),
                ('measure_on', '=', 'move_line'),
                ('move_line_id', '=', False),
                ('quality_state', '=', 'none'),
                ('pqn_remainder', '=', False),
            ], limit=1)
            if detached:
                existing = line.check_ids.filtered(
                    lambda c: c.quality_state == 'none'
                    and c.product_id == detached.product_id)[:1]
                if existing:
                    # The new line already got a check from the quality
                    # point — carry the sent state over instead of
                    # attaching a duplicate.
                    existing.pqn_sent = (
                        existing.pqn_sent or detached.pqn_sent)
                    detached.unlink()
                else:
                    detached.move_line_id = line.id
        lines._pqn_sync_remainder()
        return lines

    def write(self, vals):
        res = super().write(vals)
        if 'quantity' in vals:
            self._pqn_sync_remainder()
        return res

    def _pqn_sync_remainder(self):
        pairs = {
            (l.picking_id.id, l.product_id.id):
                (l.picking_id, l.product_id)
            for l in self}
        for picking, product in pairs.values():
            self._pqn_sync_remainder_one(picking, product)

    def _pqn_sync_remainder_one(self, picking, product):
        # The detached remainder check mirrors "demand minus received"
        # per product — a quantity edit (60 -> 50 on the fail row), a
        # zeroed/deleted line or a fresh line all shift that gap, and
        # the user should not have to press "Kaliteye Gönder" again
        # just to fix the pending figure.
        Check = self.env['quality.check']
        if (picking.picking_type_code != 'incoming'
                or picking.state in ('done', 'cancel')
                or not product.product_tmpl_id.quality_purchase_ok):
            return
        moves = picking.move_ids.filtered(
            lambda m: m.product_id == product
            and m.state not in ('done', 'cancel'))
        rem_qty = sum(moves.mapped('product_uom_qty')) - sum(
            l.quantity for l in moves.move_line_ids
            if l.state not in ('done', 'cancel'))
        rem = Check.search([
            ('picking_id', '=', picking.id),
            ('product_id', '=', product.id),
            ('quality_state', '=', 'none'),
            ('pqn_remainder', '=', True),
            ('move_line_id', '=', False)])
        # A product-measure check covers the product as a whole —
        # no remainder marker tracks the unreceived gap for it.
        if Check.search_count([
                ('picking_id', '=', picking.id),
                ('product_id', '=', product.id),
                ('quality_state', '=', 'none'),
                ('measure_on', '=', 'product')]):
            rem.unlink()
            return
        if rem_qty <= 0.0001:
            rem.unlink()
        elif rem:
            rem[0].pqn_sent_qty = rem_qty
            rem[1:].unlink()
        elif Check.search_count([
                ('picking_id', '=', picking.id),
                ('product_id', '=', product.id),
                ('pqn_sent', '=', True)]):
            # A send already ran for this product — restore the
            # marker for the gap the edit just opened.
            point = self.env['quality.point'].search([
                ('product_ids', 'in', product.id),
                ('picking_type_ids', 'in',
                 picking.picking_type_id.id)], limit=1)
            test_type = self.env['quality.point.test_type'].search(
                [('technical_name', '=', 'passfail')], limit=1)
            team = self.env['quality.alert.team'].search([], limit=1)
            fail_loc = self.env['stock.location'].search(
                [('is_failure_location', '=', True),
                 ('usage', '=', 'internal')], limit=1)
            Check.create({
                'point_id': point.id,
                'test_type_id': (point.test_type_id or test_type).id,
                'team_id': (point.team_id or team).id,
                'picking_id': picking.id,
                'product_id': product.id,
                'company_id': picking.company_id.id,
                'failure_location_id': (
                    point.failure_location_ids[:1] or fail_loc).id,
                'measure_on': 'move_line',
                'move_line_id': False,
                'pqn_sent': False,
                'pqn_sent_qty': rem_qty,
                'pqn_remainder': True,
            })

    def unlink(self):
        # Odoo deletes zero-quantity lines (user edits "Miktar" to 0, or
        # the backorder split rebuilds lines) and the quality module
        # removes the checks on them — unreserve included. Detach first:
        # pending checks survive to follow the new line, and
        # product-measure checks keep their verdict whatever the state —
        # they judge the product, not the line.
        # Scoped to quality-controlled receipt lines: other picking
        # types keep the standard delete-the-check behaviour.
        receipt = self.filtered(
            lambda l: l._is_quality_controlled_receipt_line())
        if receipt:
            pending = self.env['quality.check'].search([
                ('move_line_id', 'in', receipt.ids),
                '|', ('quality_state', '=', 'none'),
                     ('measure_on', '=', 'product'),
            ])
            if pending:
                pending.move_line_id = False
        # A removed line opens the covered gap back up — capture the
        # (picking, product) pairs now; after unlink the records are
        # gone and the remainder must be resynced without them.
        pairs = {
            (l.picking_id.id, l.product_id.id):
                (l.picking_id, l.product_id)
            for l in self if l.picking_code == 'incoming'}
        res = super().unlink()
        for picking, product in pairs.values():
            self._pqn_sync_remainder_one(picking, product)
        return res
