# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    show_quality_notify = fields.Boolean(
        compute='_compute_show_quality_notify')
    has_quality_send_mark = fields.Boolean(
        compute='_compute_show_quality_notify')
    quality_notified = fields.Boolean(
        string='Kaliteye Bildirildi', default=False, copy=False, readonly=True)
    pqn_last_send_check_ids = fields.Many2many(
        'quality.check', readonly=True, copy=False,
        help='Son "Kaliteye Gönder" aksiyonunda kaliteye iletilen '
             'kontroller — bildirim e-postası yalnızca bunları listeler.')
    quality_picking_url = fields.Char(compute='_compute_quality_picking_url')

    @api.depends('picking_type_code', 'state', 'move_ids.product_id',
                 'move_ids.quality_send_ok', 'move_ids.state',
                 'move_ids.product_id.product_tmpl_id.quality_purchase_ok')
    def _compute_show_quality_notify(self):
        for picking in self:
            picking.show_quality_notify = (
                picking.picking_type_code == 'incoming'
                and picking.state not in ('draft', 'cancel')
                and any(picking.move_ids.mapped(
                    lambda m: m.product_id.product_tmpl_id.quality_purchase_ok))
            )
            picking.has_quality_send_mark = any(picking.move_ids.filtered(
                lambda m: m.quality_send_ok and m.quality_purchase_ok
                and m.state not in ('done', 'cancel')))

    def _compute_quality_picking_url(self):
        base_url = self.get_base_url()
        for picking in self:
            picking.quality_picking_url = (
                f'{base_url}/mail/view?model=stock.picking&res_id={picking.id}'
                if picking.id else False)

    def _get_quality_notification_partners(self):
        group = self.env.ref('quality.group_quality_user',
                             raise_if_not_found=False)
        users = (group.all_user_ids if group else self.env['res.users'])
        company = self.company_id
        users = users.filtered(
            lambda u: u.active and not u.share
            and (not u.company_ids or company in u.company_ids))
        partners = self.env['res.partner']
        seen_emails = set()
        for partner in users.mapped('partner_id'):
            email = partner.email and partner.email.strip()
            if email and email.lower() not in seen_emails:
                seen_emails.add(email.lower())
                partners |= partner
        return partners

    def _pqn_dedupe_open_line_checks(self):
        # Odoo's point-driven check creation can arrive *after* a
        # send — e.g. the quantity raise after a failure split spawns
        # a fresh line whose auto-check materializes once our own
        # check is already sent. A line keeps exactly one open check:
        # the sent duplicate wins, the late unsent copy is dropped so
        # it neither double-books quality nor blocks validation.
        for line in self.move_line_ids:
            open_checks = line.check_ids.filtered(
                lambda c: c.quality_state == 'none')
            sent_open = open_checks.filtered('pqn_sent')
            if sent_open:
                (open_checks - sent_open).filtered(
                    lambda c: not c.pqn_remainder).unlink()

    def _pqn_assert_quality_checked(self):
        # A quality-controlled product must not be received into stock
        # while it has a pending check — and never without a check at
        # all. Quantities are left untouched: the warehouse user
        # blanks a line he wants to defer to the backorder himself.
        lines = self.move_line_ids.filtered(
            lambda l: l.quantity > 0
            and l._is_quality_controlled_receipt_line())
        # A check that lost its line when the quantity was zeroed is
        # re-attached to the new line — it counts as sent.
        Check = self.env['quality.check']
        # A product-measure check carries no line/move link at all —
        # it covers the product on this picking. Count it as coverage
        # too or the line reads "no check" while a pending check is
        # actually queued.
        # Remainder markers never count as coverage — they stand for
        # the NOT-yet-received quantity, not for checks on the line.
        prod_checks = Check.search([
            ('picking_id', 'in', self.ids),
            ('measure_on', '=', 'product'),
            ('pqn_remainder', '=', False)])

        def _line_cov(line):
            return line.check_ids | prod_checks.filtered(
                lambda c: c.product_id == line.product_id)
        for line in lines.filtered(lambda l: not _line_cov(l)):
            detached = Check.search([
                ('picking_id', '=', line.picking_id.id),
                ('product_id', '=', line.product_id.id),
                ('measure_on', '=', 'move_line'),
                ('move_line_id', '=', False),
                ('quality_state', '=', 'none'),
                ('pqn_remainder', '=', False)], limit=1)
            if detached:
                detached.move_line_id = line.id
        self._pqn_dedupe_open_line_checks()
        missing = lines.filtered(lambda l: not _line_cov(l))
        if missing:
            def _missing_row(line):
                # A leftover from a partial send / failure split has a
                # checkless extra line — name that line's quantity so
                # the user knows which row is at fault, and how much
                # quality already approved for the product.
                passed = sum(
                    (c.pqn_sent_qty or c.qty_passed)
                    for c in self.check_ids
                    if c.product_id == line.product_id
                    and c.quality_state == 'pass')
                base = '• %s (satır: %g)' % (
                    line.product_id.display_name, line.quantity)
                if passed:
                    return _(
                        '%(row)s — KK onaylı: %(qty)g '
                        '(satır miktarını en fazla bu değere indirin)') % {
                            'row': base, 'qty': passed}
                return base
            raise UserError(_(
                'Kalite Kontrolü Eksik\n\n'
                'Aşağıdaki ürünlerin satır miktarı kalite onaylı '
                'miktarı aşıyor ya da hiç kontrolü yok — depoya '
                'kabul işlemi yapılamaz:\n\n'
                '%s\n\n'
                'Satır miktarını KK onaylı değere indirin; fark '
                'miktarı da almak için ilgili satırda "KK\'ya Gönder" '
                'seçeneğini işaretleyip "Kaliteye Gönder" butonuyla '
                'yeni kontrol başlatın.',
                '\n'.join(_missing_row(l) for l in missing)))
        pending = lines.filtered(
            lambda l: _line_cov(l).filtered(
                lambda c: c.quality_state == 'none'))
        if pending:
            raise UserError(_(
                'Kalite Onayı Eksik\n\n'
                'Aşağıdaki ürünlerin kalite kontrolü henüz '
                'tamamlanmadığı için depoya kabul işlemi yapılamaz:\n\n'
                '%s\n\n'
                'Kalite ekibi kontrolleri tamamladığında satırları '
                'doğrulayabilirsiniz. Bekletmek istediğiniz ürünlerin '
                'satır miktarını sıfırlayıp tekrar deneyin; '
                'gönderilmemiş kontroller için ilgili satırda '
                '"KK\'ya Gönder" seçeneğini işaretleyin ve '
                '"Kaliteye Gönder" butonuna tıklayın.',
                '\n'.join('• %s' % n for n in dict.fromkeys(
                    pending.mapped('product_id.display_name')))))
        # A line may not receive more than what was actually sent to
        # quality — e.g. 80 of 100 sent: receiving the full 100 after
        # the check passes would bypass quality for the difference.
        # A product-measure check judges the product, not a quantity —
        # once it exists the line is covered at any amount.
        def _over_qty(line):
            cov = _line_cov(line)
            if any(c.measure_on == 'product'
                   and c.quality_state != 'cancel' for c in cov):
                return 0.0
            return line.quantity - sum(
                (c.pqn_sent_qty or c.qty_to_test)
                for c in cov if c.quality_state != 'cancel')
        over = lines.filtered(lambda l: _over_qty(l) > 0.0001)
        if over:
            def _over_row(line):
                sent = sum(
                    (c.pqn_sent_qty or c.qty_to_test)
                    for c in _line_cov(line)
                    if c.quality_state != 'cancel')
                return _(
                    '• %(name)s (satır: %(line_qty)g) — '
                    'kaliteye gönderilen: %(qty)g') % {
                        'name': line.product_id.display_name,
                        'line_qty': line.quantity, 'qty': sent}
            raise UserError(_(
                'Kaliteye Gönderilen Miktar Aşıldı\n\n'
                'Aşağıdaki ürünlerin satır miktarı, kaliteye '
                'gönderilen miktardan fazla olduğu için depoya '
                'kabul işlemi yapılamaz:\n\n'
                '%s\n\n'
                'Satır miktarını gönderilen değere indirin, ya da '
                'fark miktarı da kaliteye göndermek için "Kaliteye '
                'Tekrar Bildir" butonunu kullanın.',
                '\n'.join(_over_row(l) for l in over)))
        # A failure-bound line needs no fresh check — it is already
        # quarantined goods — but it may not carry more than what
        # quality actually failed. Raising the failed row past the
        # failed amount would sneak unchecked units into quarantine.
        fail_lines = self.move_line_ids.filtered(
            lambda l: l.quantity > 0
            and l.location_dest_id.is_failure_location
            and l.picking_code == 'incoming'
            and l.product_id.product_tmpl_id.quality_purchase_ok)
        # Per product: the failure-bound total may not exceed the
        # quantity quality actually failed — a checkless extra row
        # on the failure move counts against the same cap.
        fail_over = []
        for product in fail_lines.mapped('product_id'):
            total = sum(fail_lines.filtered(
                lambda l: l.product_id == product).mapped('quantity'))
            # qty_failed/qty_to_test follow the line quantity — raising
            # the failed row inflates them (50 -> 60) and would erase
            # the cap. pqn_sent_qty is the send-time record and the
            # split writes the failed portion onto it, so it stays 50.
            failed = sum(
                (c.pqn_sent_qty or c.qty_failed or c.qty_to_test)
                for c in self.check_ids
                if c.product_id == product
                and c.quality_state == 'fail')
            if total - failed > 0.0001:
                fail_over.append((product, total, failed))
        if fail_over:
            def _fail_row(product, total, failed):
                # Mirror the checkless-line bullet: the parenthesized
                # "satır" figure is the overflow amount, not the whole
                # row — total failure-bound qty minus the failed cap.
                base = '• %s (satır: %g)' % (
                    product.display_name, total - failed)
                if failed:
                    return _(
                        '%(row)s — KK başarısız: %(qty)g '
                        '(satır miktarını en fazla bu değere indirin)') % {
                            'row': base, 'qty': failed}
                return base
            raise UserError(_(
                'Arızalı Miktar Aşıldı\n\n'
                'Aşağıdaki ürünlerin arıza satırı miktarı, kalite '
                'tarafından başarısız onaylanan miktarı aşıyor — '
                'karantina girişi yapılamaz:\n\n'
                '%s\n\n'
                'Satır miktarlarını, arıza satırları toplamı KK '
                'başarısız değeri aşmayacak şekilde indirin.',
                '\n'.join(_fail_row(p, t, f)
                          for p, t, f in fail_over)))

    def _pre_action_done_hook(self):
        self._pqn_assert_quality_checked()
        res = super()._pre_action_done_hook()
        # A pending check whose whole line is left unreceived (quantity 0)
        # must ride to the backorder untouched — it was already sent to
        # quality, so the validation wizard should not pop for it.
        if isinstance(res, dict) and res.get('res_model') == 'quality.check.wizard':
            ctx = res.get('context') or {}
            ids = ctx.get('default_check_ids') or []
            pending_lines = self.env['quality.check'].browse(ids).filtered(
                lambda c: (not c.move_line_id
                           or not c.move_line_id.quantity)
                           or c._pqn_needs_send())
            keep = [i for i in ids if i not in pending_lines.ids]
            if not keep:
                return True
            if len(keep) != len(ids):
                ctx = dict(ctx, default_check_ids=keep,
                           default_current_check_id=keep[0])
                res = dict(res, context=ctx)
        return res

    def _action_done(self):
        self._pqn_assert_quality_checked()
        # Snapshot pending checks before validation: the backorder split
        # can unlink the move lines they point at, and the checks are
        # cascade-deleted with them. They are restored on the new lines.
        Check = self.env['quality.check']
        pending = Check.search([
            ('picking_id', 'in', self.ids),
            ('quality_state', '=', 'none')])
        snapshot = pending.read([
            'picking_id', 'product_id', 'test_type_id', 'team_id',
            'company_id', 'failure_location_id', 'measure_on', 'pqn_sent',
            'pqn_sent_qty', 'pqn_remainder', 'point_id'])
        # Standard Odoo refuses to validate a picking that still carries
        # a pending check. Checks parked on an emptied line — or on no
        # line at all (the unsent remainder, a detached product-level
        # check) — are detached first; the backorder sync links them to
        # the new picking afterwards.
        parked = pending.filtered(
            lambda c: not c.move_line_id or not c.move_line_id.quantity)
        parked.write({'picking_id': False})
        res = super()._action_done()
        self._pqn_sync_backorder_checks(pending, snapshot)
        return res

    def _pqn_sync_backorder_checks(self, pending, snapshot):
        # When a partial validation creates a backorder, the pending
        # quality check must follow its move line to the new picking —
        # the warehouse user already sent it to quality, no re-marking.
        Check = self.env['quality.check']
        alive = pending.exists()

        def m2o(value):
            return value[0] if isinstance(value, (list, tuple)) else value

        def cap_line(line, sent_qty):
            # The backorder line follows the quantity actually sent
            # to quality — whether Odoo re-serves it at full demand
            # or trims it down to the unsent remainder.
            if line and sent_qty and line.quantity != sent_qty:
                line.quantity = sent_qty

        for backorder in self.backorder_ids:
            stray = alive.filtered(
                lambda c: c.move_line_id
                and c.move_line_id.picking_id == backorder
                and c.picking_id != backorder)
            for check in stray:
                check.picking_id = backorder.id
                cap_line(check.move_line_id, check.pqn_sent_qty)
            open_lines = backorder.move_line_ids.filtered(
                lambda l: l.state not in ('done', 'cancel'))
            # Checks deleted with their split lines are recreated on the
            # backorder's line for the same product — unless standard
            # Odoo already re-created one from the quality point; then
            # only the sent state is carried over.
            for row in snapshot:
                if row['id'] in alive.ids:
                    continue
                product_id = m2o(row['product_id'])
                existing = Check.search([
                    ('picking_id', '=', backorder.id),
                    ('product_id', '=', product_id),
                    ('quality_state', '=', 'none'),
                    ('pqn_remainder', '=', row['pqn_remainder'])],
                    limit=1)
                if existing:
                    if row['pqn_remainder']:
                        continue
                    existing.pqn_sent = (
                        existing.pqn_sent or row['pqn_sent'])
                    if not existing.pqn_sent_qty:
                        existing.pqn_sent_qty = row['pqn_sent_qty']
                    cap_line(existing.move_line_id,
                             existing.pqn_sent_qty)
                    continue
                line = open_lines.filtered(
                    lambda l: l.product_id.id == product_id)[:1]
                if line or row['pqn_remainder']:
                    cap_line(line, row['pqn_sent_qty'])
                    Check.create({
                        'picking_id': backorder.id,
                        'move_line_id': (
                            False if row['pqn_remainder'] else line.id),
                        'measure_on': 'move_line',
                        'product_id': product_id,
                        'point_id': m2o(row['point_id']),
                        'test_type_id': m2o(row['test_type_id']),
                        'team_id': m2o(row['team_id']),
                        'company_id': m2o(row['company_id']),
                        'failure_location_id': m2o(row['failure_location_id']),
                        'pqn_sent': row['pqn_sent'],
                        'pqn_sent_qty': row['pqn_sent_qty'],
                        'pqn_remainder': row['pqn_remainder'],
                    })
            # Pending checks whose line was unlinked but survived get
            # re-attached to the backorder's line for the same product —
            # unless the backorder already holds a pending check for
            # that product (re-created from the point), which then
            # absorbs the sent state and the stray check is dropped.
            for check in alive.exists().filtered(
                    lambda c: not c.move_line_id
                    and (c.picking_id in self or not c.picking_id)):
                if check.pqn_remainder:
                    if not backorder.move_ids.filtered(
                            lambda m: m.product_id == check.product_id):
                        continue
                    # The unsent remainder follows the backorder as a
                    # detached check — it must not absorb into a line.
                    # When standard Odoo already re-created a line check
                    # from the quality point, that check covers the same
                    # unsent quantity and the remainder is dropped.
                    existing = Check.search([
                        ('picking_id', '=', backorder.id),
                        ('product_id', '=', check.product_id.id),
                        ('quality_state', '=', 'none'),
                        ('pqn_remainder', '=', False),
                        ('pqn_sent', '=', False),
                        ('id', '!=', check.id)], limit=1)
                    if existing:
                        check.unlink()
                    else:
                        check.picking_id = backorder.id
                    continue
                existing = Check.search([
                    ('picking_id', '=', backorder.id),
                    ('product_id', '=', check.product_id.id),
                    ('quality_state', '=', 'none'),
                    ('pqn_remainder', '=', False)], limit=1)
                if existing:
                    existing.pqn_sent = (
                        existing.pqn_sent or check.pqn_sent)
                    if not existing.pqn_sent_qty:
                        existing.pqn_sent_qty = check.pqn_sent_qty
                    cap_line(existing.move_line_id,
                             existing.pqn_sent_qty)
                    check.unlink()
                    continue
                line = open_lines.filtered(
                    lambda l: l.product_id == check.product_id)[:1]
                if line:
                    cap_line(line, check.pqn_sent_qty)
                    check.write({
                        'picking_id': backorder.id,
                        'move_line_id': line.id})
                elif backorder.move_ids.filtered(
                        lambda m: m.product_id == check.product_id):
                    check.picking_id = backorder.id
            # A flag the user set but had not sent yet also carries to the
            # remainder move created by the split.
            for move in backorder.move_ids:
                if not move.quality_send_ok and self.move_ids.filtered(
                        lambda m: m.product_id == move.product_id
                        and m.quality_send_ok):
                    move.quality_send_ok = True
        # A parked check that found no backorder to ride is re-anchored
        # to its original picking — it must not be left orphaned.
        orig = {row['id']: m2o(row['picking_id']) for row in snapshot}
        for check in alive.exists().filtered(lambda c: not c.picking_id):
            check.picking_id = orig.get(check.id) or self[:1].id

    def check_quality(self):
        res = super().check_quality()
        # The standard button only opens checks measured per operation /
        # product; our gated lines use measure_on='move_line' checks that
        # are otherwise reachable only via the per-line icon. Include them
        # in the wizard so the header button stays a single entry point.
        pending = self.check_ids.filtered(
            lambda c: c.quality_state == 'none'
            and c.measure_on == 'move_line'
            and c.pqn_sent
            and (not c.move_line_id
                 or c.move_line_id._is_quality_controlled_receipt_line()))
        if not pending:
            return res
        if isinstance(res, dict) and res.get('res_model') == 'quality.check.wizard':
            ctx = dict(res.get('context') or {})
            ids = list(ctx.get('default_check_ids') or [])
            ctx['default_check_ids'] = ids + [
                i for i in pending.ids if i not in ids]
            res['context'] = ctx
            return res
        action = self.env['ir.actions.actions']._for_xml_id(
            'quality_control.action_quality_check_wizard')
        action['context'] = {
            'default_check_ids': pending.ids,
            'default_current_check_id': pending[0].id,
            'default_qty_tested': pending[0].qty_to_test,
        }
        return action

    def action_send_quality_notification(self):
        self.ensure_one()
        if not self.show_quality_notify:
            raise UserError(_(
                'Bu transfer için kalite bildirimi gönderilemez.'))
        # Create quality checks only for the lines the warehouse user
        # flagged with the per-row "Kaliteye Gönder" checkbox — at
        # least one row must be marked before the button does anything.
        marked = self.move_ids.filtered(
            lambda m: m.quality_send_ok and m.quality_purchase_ok
            and m.state not in ('done', 'cancel'))
        if not marked:
            raise UserError(_(
                'Kaliteye gönderilecek en az bir satırı "KK\'ya Gönder" '
                'ile işaretleyin.'))
        checks = marked._pqn_send_quality_checks()
        if not checks:
            # Nothing was actually sent — e.g. the flagged rows have
            # zero received quantity or their checks were already sent.
            # Bail out instead of mailing the quality team an empty
            # request.
            raise UserError(_(
                'İşaretlenen satırlar için gönderilecek kalite kontrolü '
                'yok — satırların teslim alınan miktarı 0 ya da '
                'kontrolleri zaten kaliteye gönderilmiş.'))
        # The flag stays set — it marks which rows were sent to quality.
            self.message_post(body=_(
                '%(count)s satır kaliteye gönderildi: %(checks)s',
                count=len(checks),
                checks=', '.join(checks.mapped('display_name'))))
        template = self.env.ref(
            'purchase_quality_notification.mail_template_purchase_quality_notify',
            raise_if_not_found=False)
        if not template:
            raise UserError(_('Kalite bildirimi e-posta şablonu bulunamadı.'))
        partners = self._get_quality_notification_partners()
        if not partners:
            raise UserError(_(
                'Main Quality Team için e-posta adresi tanımlı üye bulunamadı. '
                'Kalite (Quality / User) grubundaki kullanıcıların e-posta '
                'adreslerini kontrol edin.'))
        # The mail lists only what this send actually pushed to
        # quality — the row flag stays set across sends, so moves
        # would re-report their full quantity every time.
        self.pqn_last_send_check_ids = [(6, 0, checks.ids)]
        template.send_mail(
            self.id, force_send=True, raise_exception=False,
            email_values={'recipient_ids': [(6, 0, partners.ids)]})
        self.quality_notified = True
        self._pqn_dedupe_open_line_checks()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Kalite bildirimi'),
                'message': _('Kalite ekibine bildirim gönderildi.'),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.client',
                         'tag': 'soft_reload'},
            },
        }
