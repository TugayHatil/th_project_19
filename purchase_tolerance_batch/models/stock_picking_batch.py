# -*- coding: utf-8 -*-
from odoo import api, fields, models


class StockPickingBatch(models.Model):
    _inherit = 'stock.picking.batch'

    tolerance_request_count = fields.Integer(
        string='Tolerans Talebi Sayısı',
        compute='_compute_tolerance_counts', compute_sudo=True)
    tolerance_return_count = fields.Integer(
        string='İade Transferi Sayısı',
        compute='_compute_tolerance_counts', compute_sudo=True)

    @api.depends('picking_ids')
    def _compute_tolerance_counts(self):
        pickings = self.picking_ids
        Request = self.env['purchase.tolerance.request'].sudo()
        counts = {
            picking.id: count
            for picking, count in Request._read_group(
                [('picking_id', 'in', pickings.ids)],
                groupby=['picking_id'], aggregates=['__count'])
        }
        Picking = self.env['stock.picking'].sudo()
        ret_counts = {
            picking.id: count
            for picking, count in Picking._read_group(
                [('tolerance_origin_picking_id', 'in', pickings.ids)],
                groupby=['tolerance_origin_picking_id'],
                aggregates=['__count'])
        }
        for batch in self:
            batch.tolerance_request_count = sum(
                counts.get(p.id, 0) for p in batch.picking_ids)
            batch.tolerance_return_count = sum(
                ret_counts.get(p.id, 0) for p in batch.picking_ids)

    def action_view_tolerance_requests(self):
        action = self.env['ir.actions.actions']._for_xml_id(
            'purchase_tolerance.action_purchase_tolerance_request')
        action['domain'] = [('picking_id', 'in', self.picking_ids.ids)]
        action['context'] = dict(self.env.context)
        return action

    def action_view_tolerance_returns(self):
        action = self.env['ir.actions.actions']._for_xml_id(
            'stock.action_picking_tree_all')
        action['domain'] = [
            ('tolerance_origin_picking_id', 'in', self.picking_ids.ids)]
        action['context'] = dict(self.env.context)
        if self.tolerance_return_count == 1:
            return_picking = self.env['stock.picking'].sudo().search([
                ('tolerance_origin_picking_id', 'in', self.picking_ids.ids)
            ], limit=1)
            action.update({
                'view_mode': 'form',
                'views': [(False, 'form')],
                'res_id': return_picking.id,
            })
        return action
