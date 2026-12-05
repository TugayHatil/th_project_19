# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class QualityCheck(models.Model):
    _inherit = 'quality.check'

    pqn_sent = fields.Boolean(
        string='Kaliteye Gönderildi', default=False, copy=False,
        index=True, readonly=True,
        help='Depo "Kaliteye Gönder" ile kalite ekibine iletti. '
             'Yalnızca gönderilen kontroller işlem görebilir.')
    pqn_sent_qty = fields.Float(
        string='Kaliteye Gönderilen Miktar', readonly=True, copy=False,
        help='Depo "Kaliteye Gönder" dediği andaki satır miktarı. '
             'Ön teslimatta satır talep miktarına dönse bile '
             'kontrolün kapsamı bu miktar olarak korunur.')
    pqn_remainder = fields.Boolean(
        string='Kalan Miktar Kontrolü', readonly=True, copy=False,
        help='Gönderilen miktarın talepten eksik kalan kısmını temsil '
             'eden, henüz kaliteye gönderilmemiş bekleyen kontrol.')
    pqn_sent_user_id = fields.Many2one(
        'res.users', string='Kaliteye Gönderen', readonly=True,
        copy=False,
        help='Kontrolü "Kaliteye Gönder" ile kalite ekibine ileten '
             'depo kullanıcısı — sonuç aktivitesi bu kullanıcıya '
             'atanır.')
    pqn_result_activity_id = fields.Many2one(
        'mail.activity', readonly=True, copy=False,
        help='Kontrol tamamlandığında gönderen kullanıcı için '
             'oluşturulan sonuç aktivitesi.')
    pqn_receipt_label = fields.Char(
        string='Tedarik', compute='_compute_pqn_receipt_label',
        store=True, index=True,
        help='Satınalma siparişi / transfer / tedarikçi etiketi — '
             'depo bekleyen kontrolleri tek satırda gruplar.')
    # The line qty on a backorder reverts to demand; a check already
    # sent to quality keeps covering the quantity it was sent with.
    qty_line = fields.Float(compute='_compute_qty_line')

    @api.depends('production_id.qty_producing', 'move_line_id.quantity',
                 'pqn_sent', 'pqn_sent_qty', 'quality_state')
    def _compute_qty_line(self):
        for check in self:
            if check.production_id:
                check.qty_line = check.production_id.qty_producing
            elif check.move_line_id:
                # A sent check always shows the quantity it was sent
                # with — the line may revert to demand on a backorder
                # or be re-served in parts; neither changes what was
                # sent to quality. Once the check is done the failure
                # split has already carved the line into pass/fail
                # parts, so a finished check follows its own line.
                qty = check.move_line_id.quantity
                if (check.quality_state == 'none'
                        and check.pqn_sent and check.pqn_sent_qty):
                    qty = check.pqn_sent_qty
                check.qty_line = qty
            else:
                # A detached check keeps the quantity it stands for —
                # e.g. the unsent remainder of a partial receipt.
                check.qty_line = check.pqn_sent_qty or 0.0

    @api.depends('picking_id', 'picking_id.name',
                 'picking_id.purchase_id.name', 'picking_id.origin',
                 'picking_id.partner_id.name')
    def _compute_pqn_receipt_label(self):
        for check in self:
            picking = check.picking_id
            parts = [
                (picking.purchase_id or self.env['purchase.order']).name
                or picking.origin or '',
                picking.name or '',
                picking.partner_id.commercial_partner_id.name or '',
            ]
            check.pqn_receipt_label = (
                ' / '.join(p for p in parts if p) or _('(Transfersiz)'))

    @api.model_create_multi
    def create(self, vals_list):
        checks = super().create(vals_list)
        # Quantity edits before sending spawn extra move lines and
        # Odoo makes a check per line — until anything is actually
        # sent to quality a single unsent check per (product, lot)
        # is enough. The fresh check is kept and repointed to the
        # biggest line; older unsent duplicates are dropped. The
        # sent/remainder split still happens only at send time.
        for check in checks:
            if (check.quality_state != 'none' or check.pqn_sent
                    or check.pqn_remainder or not check.picking_id
                    or check.picking_id.picking_type_code != 'incoming'
                    or not check.product_id.product_tmpl_id
                            .quality_purchase_ok):
                continue
            lot_key = check.move_line_id.lot_id.id or 0
            # When a remainder already represents the not-sent part,
            # an extra line's fresh check adds nothing. Deleting the
            # record being created breaks Odoo's post-create handling
            # ("Kayıp Kayıt"), so turn the fresh check into the
            # remainder and drop the old remainder instead.
            rem = self.search([
                ('picking_id', '=', check.picking_id.id),
                ('product_id', '=', check.product_id.id),
                ('quality_state', '=', 'none'),
                ('pqn_remainder', '=', True),
                ('id', 'not in', checks.ids),
            ]).filtered(
                lambda c: (c.move_line_id.lot_id.id or 0) == lot_key)
            if rem:
                check.write({
                    'pqn_remainder': True,
                    'pqn_sent_qty': rem[0].pqn_sent_qty
                    or rem[0].qty_to_test,
                    'move_line_id': False,
                })
                rem.unlink()
                continue
            dup = self.search([
                ('picking_id', '=', check.picking_id.id),
                ('product_id', '=', check.product_id.id),
                ('quality_state', '=', 'none'),
                ('pqn_sent', '=', False),
                ('pqn_remainder', '=', False),
                ('id', 'not in', checks.ids),
            ]).filtered(
                lambda c: (c.move_line_id.lot_id.id or 0) == lot_key)
            if dup:
                big = (dup | check).filtered('move_line_id').sorted(
                    key=lambda c: c.move_line_id.quantity,
                    reverse=True)[:1]
                if big and big.move_line_id != check.move_line_id:
                    check.move_line_id = big.move_line_id
                dup.unlink()
        return checks

    def _pqn_needs_send(self):
        self.ensure_one()
        return (self.quality_state == 'none'
                and not self.pqn_sent
                and self.picking_id
                and self.picking_id.picking_type_code == 'incoming'
                and self.product_id.product_tmpl_id.quality_purchase_ok)

    def _pqn_assert_sent(self):
        # Only checks the warehouse user sent to quality may be worked
        # on; internal flows (failure split, wizard confirm) carry the
        # pqn_internal flag and bypass the guard.
        if self.env.context.get('pqn_internal'):
            return
        blocked = self.filtered(lambda c: c._pqn_needs_send())
        if blocked:
            raise UserError(_(
                'Bu kontrol henüz depo tarafından kaliteye '
                'gönderilmedi: %s',
                ', '.join(blocked.mapped('display_name'))))

    def _pqn_create_result_activity(self):
        # When a sent check finishes, the warehouse user who sent it
        # gets a same-day activity with the result details on the
        # transfer (or on the check itself when it lost its picking).
        for check in self:
            if (check.quality_state not in ('pass', 'fail')
                    or not check.pqn_sent_user_id
                    or check.pqn_result_activity_id):
                continue
            record = check.picking_id or check
            if 'activity_ids' not in record._fields:
                continue
            activity = record.activity_schedule(
                'purchase_quality_notification'
                '.pqn_activity_type_result',
                user_id=check.pqn_sent_user_id.id,
                date_deadline=fields.Date.context_today(self),
                summary=_(
                    'Kalite kontrolü tamamlandı: %s',
                    check.product_id.display_name),
                note=_(
                    '<p>%(check)s kontrolü tamamlandı.</p><ul>'
                    '<li>Ürün: %(product)s</li>'
                    '<li>Başarılı Miktar: %(passed)s</li>'
                    '<li>Başarısız Miktar: %(failed)s</li>'
                    '<li>Kaliteyi Yapan: %(user)s</li>'
                    '<li>Transfer: %(picking)s</li></ul>') % {
                        'check': check.display_name,
                        'product': check.product_id.display_name,
                        'passed': check.qty_passed,
                        'failed': check.qty_failed,
                        'user': self.env.user.display_name,
                        'picking': (
                            check.picking_id.name or _('(Transfersiz)')),
                    })
            check.pqn_result_activity_id = activity[:1].id
            # The activity only shows as a tiny counter — push a toast
            # to the sender's screen so the result is noticed at once.
            # Personal bus channels are keyed on the partner record.
            self.env['bus.bus']._sendone(
                check.pqn_sent_user_id.partner_id,
                'pqn_quality_result', {
                    'type': ('success' if check.quality_state == 'pass'
                             else 'danger'),
                    'sticky': True,
                    'title': _(
                        'Kalitesi tamamlanan ürünler depo girişi '
                        'bekliyor'),
                    'message': _(
                        '%(picking)s — %(product)s · '
                        'Başarılı: %(passed)s · Başarısız: %(failed)s · '
                        'Depo girişi için transferi açın.') % {
                            'picking': (check.picking_id.name
                                        or _('(Transfersiz)')),
                            'product': check.product_id.display_name,
                            'passed': check.qty_passed,
                            'failed': check.qty_failed,
                        },
                    'picking_id': check.picking_id.id or False,
                })

    def do_pass(self):
        self._pqn_assert_sent()
        res = super().do_pass()
        self._pqn_create_result_activity()
        return res

    def do_fail(self):
        if (self.env.context.get('pqn_internal')
                or self.env.context.get('from_failure_form')):
            return super().do_fail()
        self._pqn_assert_sent()
        # Failing a pending receipt check from the check form opens the
        # failure dialog (failed qty + failure location) instead of
        # failing the whole quantity — confirm_fail applies the split.
        line_checks = self.filtered(
            lambda c: c.quality_state == 'none'
            and c.picking_id
            and c.picking_id.picking_type_code == 'incoming'
            and c.measure_on == 'move_line')
        if not line_checks:
            return super().do_fail()
        first = line_checks[0]
        qty = first.qty_to_test or first.move_line_id.quantity or 1
        # The wizard record must exist before the dialog opens: the
        # failure form's fields are chained related values
        # (measure_on, potential_failure_location_ids, ...) that do
        # not resolve on an unsaved record.
        wizard = self.env['quality.check.wizard'].create({
            'check_ids': [(6, 0, line_checks.ids)],
            'current_check_id': first.id,
            'qty_tested': qty,
            'qty_failed': qty,
            'failure_location_id': (
                first.point_id.failure_location_ids
                or first.failure_location_id)[:1].id,
        })
        return {
            'name': _('Quality Check Failed'),
            'type': 'ir.actions.act_window',
            'res_model': 'quality.check.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'views': [(self.env.ref(
                'quality_control.quality_check_wizard_form_failure').id,
                'form')],
            'target': 'new',
            'context': dict(
                self.env.context,
                from_failure_form=True,
                hide_back_button=True),
        }
