# -*- coding: utf-8 -*-
from odoo import api, fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    quality_send_ok = fields.Boolean(
        string='Kaliteye Gönder', copy=True,
        help='Kaliteye Gönder butonuna basıldığında bu satırın kontrolü '
             'kalite ekibine iletilir.')
    quality_purchase_ok = fields.Boolean(
        related='product_id.product_tmpl_id.quality_purchase_ok')
    quality_check_state = fields.Selection(
        selection=[
            ('no_checks', 'Kontrol Yok'),
            ('not_sent', 'Kaliteye Gönderilmedi'),
            ('in_progress', 'Yapılacak Kontroller Var'),
            ('pass', 'Tüm Kontroller Geçti'),
            ('fail', 'Başarısız Kontrol Var'),
        ],
        string='Kalite Kontrol', compute='_compute_quality_check_state')
    @api.depends('move_line_ids.check_state',
                 'move_line_ids.check_ids.pqn_sent',
                 'check_id.quality_state', 'check_id.pqn_sent',
                 'picking_id.check_ids.quality_state',
                 'picking_id.check_ids.pqn_sent')
    def _compute_quality_check_state(self):
        Check = self.env['quality.check']
        for move in self:
            states = set(move.move_line_ids.mapped('check_state'))
            states.discard('no_checks')
            # Product-measure checks carry no move/line link — match
            # them to this move by product on the same picking.
            checks = (move.move_line_ids.check_ids | move.check_id
                      | Check.search([
                          ('picking_id', '=', move.picking_id.id),
                          ('product_id', '=', move.product_id.id),
                          ('measure_on', '=', 'product'),
                          ('pqn_remainder', '=', False)]))
            check_states = set(checks.mapped('quality_state'))
            pending = checks.filtered(
                lambda c: c.quality_state == 'none')
            if 'fail' in states or 'fail' in check_states:
                move.quality_check_state = 'fail'
            elif 'in_progress' in states or pending:
                move.quality_check_state = (
                    'in_progress'
                    if any(c.pqn_sent for c in pending)
                    else 'not_sent')
            elif states or check_states:
                move.quality_check_state = 'pass'
            else:
                move.quality_check_state = 'no_checks'

    def _pqn_send_quality_checks(self):
        # Send the flagged moves' pending checks to quality; create a
        # check only when none exists (e.g. the product was flagged
        # after confirmation). Created checks are linked to the
        # product's auto quality point so the standard failure-location
        # flow applies.
        Check = self.env['quality.check']
        test_type = self.env['quality.point.test_type'].search(
            [('technical_name', '=', 'passfail')], limit=1)
        team = self.env['quality.alert.team'].search([], limit=1)
        fail_loc = self.env['stock.location'].search(
            [('is_failure_location', '=', True),
             ('usage', '=', 'internal')], limit=1)
        sent = Check
        for move in self:
            lines = move.move_line_ids.filtered(
                lambda l: l.state not in ('done', 'cancel')
                and not l.location_dest_id.is_failure_location)
            # Increasing the quantity after confirmation adds a
            # second move line (e.g. 100 + 5) and Odoo creates a
            # check per line. Merge lines that share the same lot
            # so both the transfer and the quality list show a
            # single line with the full quantity; serial-tracked
            # products keep one line per serial number.
            for lot_key in set(lines.mapped(
                    lambda l: l.lot_id.id or 0)):
                group = lines.filtered(
                    lambda l: (l.lot_id.id or 0) == lot_key)
                # A line already judged (pass/fail) is history —
                # folding fresh quantity into it inflates the
                # recorded passed amount and orphans the new
                # line's own check (which then re-docks onto an
                # unrelated line). Only merge lines with no
                # finished check.
                mergeable = group.filtered(
                    lambda l: not l.check_ids.filtered(
                        lambda c: c.quality_state
                        in ('pass', 'fail')))
                if len(mergeable) > 1:
                    keep = mergeable.sorted(
                        key=lambda l: l.quantity, reverse=True)[0]
                    keep.quantity = sum(mergeable.mapped('quantity'))
                    (mergeable - keep).unlink()
            lines = lines.exists()
            # The product's own quality point (managed manually in
            # Quality > Control Points) supplies the defaults for a
            # check created on send — when it exists.
            point = self.env['quality.point'].search(
                [('product_ids', 'in', move.product_id.id),
                 ('picking_type_ids', 'in',
                  move.picking_id.picking_type_id.id)], limit=1)
            base = {
                'point_id': point.id,
                'test_type_id': (point.test_type_id or test_type).id,
                'team_id': (point.team_id or team).id,
                'picking_id': move.picking_id.id,
                'product_id': move.product_id.id,
                'company_id': move.company_id.id,
                'failure_location_id': (
                    point.failure_location_ids[:1] or fail_loc).id,
                'measure_on': point.measure_on or 'move_line',
            }
            pending = Check.search([
                ('picking_id', '=', move.picking_id.id),
                ('product_id', '=', move.product_id.id),
                ('quality_state', '=', 'none'),
                '|', ('move_line_id', 'in', lines.ids),
                ('move_line_id', '=', False)])
            # Several moves can carry the same product on one
            # picking — e.g. the failure split moves the failed
            # part to its own move. A detached check then belongs
            # to whichever move left it behind: letting a sibling
            # move absorb it would dock the unsent remainder on a
            # finished line.
            siblings = move.picking_id.move_ids.filtered(
                lambda m: m.product_id == move.product_id
                and m.state not in ('done', 'cancel')) - move
            if siblings:
                pending = pending.filtered('move_line_id')
            if pending:
                # After the line merge each lot has one line; keep
                # a single pending check per surviving line and
                # reattach the checks the removed lines left
                # detached. Detached leftovers with no free line
                # are duplicates — drop them so no zero-quantity
                # rows reach the quality list. Remainder checks
                # stay detached by design.
                merged = Check
                for line in lines:
                    group = pending.filtered(
                        lambda c: c.move_line_id == line)
                    if group:
                        (group[1:]).unlink()
                        merged |= group[0]
                detached = pending.exists().filtered(
                    lambda c: not c.move_line_id)
                remainder = detached.filtered('pqn_remainder')
                for check in detached - remainder:
                    free = lines.filtered(
                        lambda l: l not in merged.mapped(
                            'move_line_id'))[:1]
                    if free:
                        check.move_line_id = free.id
                        merged |= check
                    elif check.pqn_sent or check.measure_on == 'product':
                        # Sent checks carry the proof of what was sent —
                        # park them instead of deleting (e.g. the line
                        # was zeroed out after the send). A
                        # product-measure check judges the product
                        # itself — it needs no line to live on.
                        merged |= check
                    else:
                        check.unlink()
                # Remember the quantity this send covers: on a
                # backorder the move line reverts to demand qty
                # and the check must keep showing what was sent.
                for check in merged:
                    if check.move_line_id:
                        check.pqn_sent_qty = check.move_line_id.quantity
                    elif check.measure_on == 'product':
                        check.pqn_sent_qty = move.product_uom_qty
                unsent = merged.filtered(lambda c: not c.pqn_sent)
                unsent.write({
                    'pqn_sent': True,
                    'pqn_sent_user_id': self.env.user.id})
                sent |= unsent
            else:
                merged = Check
                remainder = Check
                # Send only what quality has not covered yet. On a
                # re-send the receiver may have raised a checked
                # line (250 -> 275 after a 250 pass): the delta is
                # split onto its own line so the fresh check shows
                # the real quantity to test instead of re-testing
                # the whole line. A fully covered move sends
                # nothing — the caller reports the empty send.
                def _covered(line):
                    return sum(
                        (c.pqn_sent_qty or c.qty_to_test)
                        for c in line.check_ids
                        if c.quality_state != 'cancel')
                target = lines.filtered(
                    lambda l: not l.check_ids)[:1]
                if not target:
                    target = lines.filtered(
                        lambda l: l.quantity
                        - _covered(l) > 0.0001)[:1]
                if target:
                    covered = _covered(target)
                    if covered > 0:
                        new_line = target.copy(default={
                            'quantity': target.quantity - covered})
                        target.quantity = covered
                        target = new_line
                        lines = lines | new_line
                    new_check = Check.create(
                        dict(base, pqn_sent=True,
                             pqn_sent_user_id=self.env.user.id,
                             move_line_id=target.id))
                    new_check.pqn_sent_qty = new_check.qty_to_test
                    sent |= new_check
                    merged |= new_check
            # A product-measure check judges the product itself, not
            # a quantity — it is approved or not, no matter how much
            # of the demand was received. No remainder marker tracks
            # the unsent gap: the backorder gets a fresh check from
            # the point anyway.
            product_level = Check.search_count([
                ('picking_id', '=', move.picking_id.id),
                ('product_id', '=', move.product_id.id),
                ('quality_state', '=', 'none'),
                ('measure_on', '=', 'product')])
            if product_level:
                Check.search([
                    ('picking_id', '=', move.picking_id.id),
                    ('product_id', '=', move.product_id.id),
                    ('quality_state', '=', 'none'),
                    ('pqn_remainder', '=', True),
                    ('move_line_id', '=', False)]).unlink()
                continue
            # The part of the demand the warehouse did not send gets
            # its own unsent check — e.g. ordered 100, received 80:
            # one sent check for 80 and one pending remainder for 20.
            # Exceeding the demand (105) never splits. With sibling
            # moves the remainder is a product-level marker: the gap
            # is measured across all moves carrying the product.
            if siblings:
                rel = siblings | move
                rem_qty = sum(rel.mapped('product_uom_qty')) - sum(
                    l.quantity for l in rel.move_line_ids
                    if l.state not in ('done', 'cancel'))
            else:
                rem_qty = move.product_uom_qty - sum(
                    lines.mapped('quantity'))
            if rem_qty > 0:
                rem = (remainder or Check.search([
                    ('picking_id', '=', move.picking_id.id),
                    ('product_id', '=', move.product_id.id),
                    ('quality_state', '=', 'none'),
                    ('pqn_remainder', '=', True),
                    ('move_line_id', '=', False)]))[:1]
                if rem:
                    if rem.pqn_sent_qty != rem_qty:
                        rem.pqn_sent_qty = rem_qty
                    (remainder - rem).unlink()
                else:
                    Check.create(dict(
                        base, move_line_id=False, pqn_sent=False,
                        pqn_sent_qty=rem_qty, pqn_remainder=True))
            elif siblings:
                Check.search([
                    ('picking_id', '=', move.picking_id.id),
                    ('product_id', '=', move.product_id.id),
                    ('quality_state', '=', 'none'),
                    ('pqn_remainder', '=', True),
                    ('move_line_id', '=', False)]).unlink()
            elif remainder:
                rem = remainder[:1]
                free = lines.filtered(
                    lambda l: l not in merged.mapped(
                        'move_line_id'))[:1]
                if free and not merged and not rem.pqn_sent:
                    # The remainder is the line's only pending check
                    # (e.g. the unsent part rode to a backorder whose
                    # product has no quality point) — it takes the line
                    # over so this send covers it.
                    rem.write({
                        'move_line_id': free.id,
                        'pqn_remainder': False,
                        'pqn_sent': True,
                        'pqn_sent_user_id': self.env.user.id,
                        'pqn_sent_qty': free.quantity})
                    sent |= rem
                    merged |= rem
                    (remainder - rem).unlink()
                else:
                    remainder.unlink()
        return sent
