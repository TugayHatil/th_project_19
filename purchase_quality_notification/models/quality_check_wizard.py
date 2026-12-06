# -*- coding: utf-8 -*-
from odoo import models


class QualityCheckWizard(models.TransientModel):
    _inherit = 'quality.check.wizard'

    def confirm_fail(self):
        # The internal fail path (and the auto pass for the good part)
        # must not reopen the dialog or hit the send guard.
        self = self.with_context(pqn_internal=True)
        Check = self.env['quality.check']
        domain = [
            ('picking_id', 'in', self.check_ids.picking_id.ids),
            ('product_id', 'in', self.check_ids.product_id.ids)]
        before = Check.search(domain)
        # Snapshot the unsent remainders: the create-time remainder
        # swap can mislabel the split's brand-new check as remainder
        # and unlink the real one.
        rem_rows = Check.search(
            domain + [('pqn_remainder', '=', True)]).read(
            ['picking_id', 'product_id', 'point_id', 'test_type_id',
             'team_id', 'company_id', 'failure_location_id',
             'pqn_sent_qty'])
        res = super().confirm_fail()
        # The failure split carves the failed quantity onto its own
        # move line and handles the remainder through a brand-new
        # check — which knows nothing about the send. Depending on
        # the split direction the new check can be the passed part
        # or the failed part; either way it was covered by the send,
        # so carry the sent state over. A check born by the split is
        # never a remainder — clear that flag if the swap set it.
        new_checks = Check.search(
            domain + [('id', 'not in', before.ids)]).filtered(
            lambda c: not c.pqn_sent)
        for check in new_checks:
            check.write({
                'pqn_sent': True,
                'pqn_sent_user_id': (
                    self.check_ids[:1].pqn_sent_user_id.id),
                'pqn_sent_qty': (check.move_line_id.quantity
                                 or check.qty_line),
                'pqn_remainder': False})
        # A remainder swallowed by the swap is recreated — the
        # not-received quantity still needs a pending check.
        def _m2o(v):
            return v[0] if isinstance(v, (list, tuple)) else v
        alive_pairs = set(
            (r.picking_id.id, r.product_id.id)
            for r in Check.search(
                domain + [('pqn_remainder', '=', True)]))
        for row in rem_rows:
            key = (_m2o(row['picking_id']), _m2o(row['product_id']))
            if key not in alive_pairs:
                Check.create({
                    'picking_id': _m2o(row['picking_id']),
                    'product_id': _m2o(row['product_id']),
                    'point_id': _m2o(row['point_id']),
                    'test_type_id': _m2o(row['test_type_id']),
                    'team_id': _m2o(row['team_id']),
                    'company_id': _m2o(row['company_id']),
                    'failure_location_id': _m2o(
                        row['failure_location_id']),
                    'measure_on': 'move_line',
                    'move_line_id': False,
                    'pqn_remainder': True,
                    'pqn_sent': False,
                    'pqn_sent_qty': row['pqn_sent_qty'],
                })
        for check in self.check_ids.filtered(
                lambda c: c.quality_state == 'fail' and c.move_line_id):
            check.pqn_sent_qty = check.move_line_id.quantity
        # Both sides of the split are finished checks — the sender
        # gets a result activity for each.
        (self.check_ids | new_checks).filtered(
            lambda c: c.quality_state in ('pass', 'fail')
        )._pqn_create_result_activity()
        return res
