# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.fields import Domain


class StockRule(models.Model):
    _inherit = 'stock.rule'

    trigger_picking_type_id = fields.Many2one(
        'stock.picking.type', 'Trigger Operation Type', check_company=True,
        help="If set, this rule only triggers on stock moves done through "
             "this operation type. Leave empty to trigger on any operation type.")

    @api.model
    def _get_push_rule(self, product_id, location_dest_id, values):
        rule = super()._get_push_rule(product_id, location_dest_id, values)
        trigger_move = self.env['stock.move'].browse(
            self.env.context.get('push_trigger_move_id') or [])
        excluded_ids = []
        while rule and not rule._trigger_picking_type_ok(trigger_move):
            excluded_ids.append(rule.id)
            domain = list(values.get('domain') or []) + [('id', 'not in', excluded_ids)]
            rule = super()._get_push_rule(
                product_id, location_dest_id, dict(values, domain=domain))
        return rule

    @api.model
    def _get_rule(self, product_id, location_id, values):
        rule = super()._get_rule(product_id, location_id, values)
        trigger_pt_id = values.get('trigger_picking_type_id')
        excluded_ids = []
        while rule and not rule._trigger_pull_picking_type_ok(trigger_pt_id):
            excluded_ids.append(rule.id)
            rule = super()._get_rule(
                product_id, location_id,
                dict(values, excluded_rule_ids=excluded_ids))
        return rule

    @api.model
    def _get_rule_domain(self, locations, values):
        domain = super()._get_rule_domain(locations, values)
        if values.get('excluded_rule_ids'):
            domain &= Domain('id', 'not in', values['excluded_rule_ids'])
        return domain

    def _trigger_picking_type_ok(self, move):
        self.ensure_one()
        if not self.trigger_picking_type_id:
            return True
        return bool(move) and move.picking_type_id == self.trigger_picking_type_id

    def _trigger_pull_picking_type_ok(self, trigger_pt_id):
        self.ensure_one()
        if not self.trigger_picking_type_id:
            return True
        return bool(trigger_pt_id) and self.trigger_picking_type_id.id == trigger_pt_id
