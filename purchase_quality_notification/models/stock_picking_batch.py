# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class StockPickingBatch(models.Model):
    _inherit = 'stock.picking.batch'

    show_quality_notify = fields.Boolean(
        compute='_compute_show_quality_notify')
    has_quality_send_mark = fields.Boolean(
        compute='_compute_show_quality_notify')
    quality_notified = fields.Boolean(
        compute='_compute_show_quality_notify')
    pqn_check_ids = fields.Many2many(
        'quality.check', compute='_compute_pqn_checks')
    pqn_check_fail = fields.Boolean(compute='_compute_pqn_checks')
    pqn_check_todo = fields.Boolean(compute='_compute_pqn_checks')

    @api.depends('picking_ids.check_ids.quality_state')
    def _compute_pqn_checks(self):
        # quality_check_todo lives in quality_control_picking_batch —
        # not our dependency, so the batch gets its own pending flag.
        for batch in self:
            checks = batch.picking_ids.check_ids
            batch.pqn_check_ids = checks
            batch.pqn_check_fail = any(
                c.quality_state == 'fail' for c in checks)
            batch.pqn_check_todo = any(
                c.quality_state == 'none' for c in checks)

    @api.depends('picking_ids.picking_type_code', 'picking_ids.state',
                 'picking_ids.quality_notified', 'move_ids.state',
                 'move_ids.quality_send_ok', 'move_ids.product_id',
                 'move_ids.product_id.product_tmpl_id.quality_purchase_ok')
    def _compute_show_quality_notify(self):
        for batch in self:
            incoming = batch.picking_ids.filtered(
                lambda p: p.picking_type_code == 'incoming'
                and p.state not in ('draft', 'cancel'))
            moves = incoming.move_ids
            batch.show_quality_notify = any(
                m.product_id.product_tmpl_id.quality_purchase_ok
                for m in moves)
            batch.has_quality_send_mark = any(
                m.quality_send_ok and m.quality_purchase_ok
                and m.state not in ('done', 'cancel') for m in moves)
            batch.quality_notified = any(
                incoming.mapped('quality_notified'))

    def action_send_quality_notification(self):
        # Send every incoming transfer in the batch whose rows are
        # flagged — each picking keeps its own send logic and mails
        # the quality team the checks this send actually pushed.
        self.ensure_one()
        if not self.show_quality_notify:
            raise UserError(_(
                'Bu toplu transfer için kalite bildirimi '
                'gönderilemez.'))
        pickings = self.picking_ids.filtered(
            lambda p: p.show_quality_notify and p.has_quality_send_mark)
        errors = []
        sent = self.env['stock.picking']
        for picking in pickings:
            try:
                picking.action_send_quality_notification()
                sent |= picking
            except UserError as e:
                # A transfer whose flagged rows have zero received
                # quantity must not abort the rest of the batch.
                errors.append(e)
        if not sent:
            if errors:
                raise errors[0]
            raise UserError(_(
                'Kaliteye gönderilecek en az bir satırı "KK\'ya Gönder" '
                'ile işaretleyin.'))
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Kalite bildirimi'),
                'message': _(
                    '%(count)s transfer kalite ekibine bildirildi.',
                    count=len(sent)),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.client',
                         'tag': 'soft_reload'},
            },
        }

    def action_open_quality_check_batch(self):
        # Smart button: the batch's quality checks across all its
        # transfers — same list the picking stat button opens.
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id(
            'quality_control.quality_check_action_picking')
        action['domain'] = [('picking_id', 'in', self.picking_ids.ids)]
        return action
