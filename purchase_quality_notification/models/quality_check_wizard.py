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
        # move line and auto-passes the good remainder through a
        # brand-new check — which knows nothing about the send. Carry
        # the sent state over so the passed part does not look unsent,
        # and shrink the failed check's sent quantity to the part it
        # actually stands for now.
        for check in Check.search(
                domain + [('id', 'not in', before.ids)]).filtered(
                lambda c: c.quality_state == 'pass' and not c.pqn_sent):
            check.write({
                'pqn_sent': True,
                'pqn_sent_qty': (check.move_line_id.quantity
                                 or check.qty_line)})
        for check in self.check_ids.filtered(
                lambda c: c.quality_state == 'fail' and c.move_line_id):
            check.pqn_sent_qty = check.move_line_id.quantity
        return res
