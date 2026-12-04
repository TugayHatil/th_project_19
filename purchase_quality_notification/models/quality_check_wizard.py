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
        res = super().confirm_fail()
        # The failure split carves the failed quantity onto its own
        # move line and handles the remainder through a brand-new
        # check — which knows nothing about the send. Depending on
        # the split direction the new check can be the passed part
        # or the failed part; either way it was covered by the send,
        # so carry the sent state over.
        new_checks = Check.search(
            domain + [('id', 'not in', before.ids)]).filtered(
            lambda c: not c.pqn_sent and not c.pqn_remainder)
        for check in new_checks:
            check.write({
                'pqn_sent': True,
                'pqn_sent_user_id': (
                    self.check_ids[:1].pqn_sent_user_id.id),
                'pqn_sent_qty': (check.move_line_id.quantity
                                 or check.qty_line)})
        for check in self.check_ids.filtered(
                lambda c: c.quality_state == 'fail' and c.move_line_id):
            check.pqn_sent_qty = check.move_line_id.quantity
        # Both sides of the split are finished checks — the sender
        # gets a result activity for each.
        (self.check_ids | new_checks).filtered(
            lambda c: c.quality_state in ('pass', 'fail')
        )._pqn_create_result_activity()
        return res
