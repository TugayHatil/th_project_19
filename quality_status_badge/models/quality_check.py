# -*- coding: utf-8 -*-
from odoo import _, fields, models


class QualityCheck(models.Model):
    _inherit = 'quality.check'

    qsb_result_activity_id = fields.Many2one(
        'mail.activity', readonly=True, copy=False,
        help='Kontrol tamamlandığında batch sorumlusu için '
             'oluşturulan sonuç aktivitesi.')

    def _qsb_notify_batch_result(self):
        # When a product check on a batched picking finishes, the
        # batch's responsible gets a same-day activity on the batch
        # and a sticky toast — clicking it opens the batch form.
        for check in self:
            if (check.quality_state not in ('pass', 'fail')
                    or check.qsb_result_activity_id):
                continue
            batch = check.picking_id.batch_id
            if not batch or not batch.user_id:
                continue
            activity = batch.activity_schedule(
                'quality_status_badge.qsb_activity_type_result',
                user_id=batch.user_id.id,
                date_deadline=fields.Date.context_today(self),
                summary=_(
                    'Kalite kontrolü tamamlandı: %s',
                    check.product_id.display_name),
                note=_(
                    '<p>%(check)s kontrolü tamamlandı.</p><ul>'
                    '<li>Ürün: %(product)s</li>'
                    '<li>Sonuç: %(result)s</li>'
                    '<li>Başarılı Miktar: %(passed)s</li>'
                    '<li>Başarısız Miktar: %(failed)s</li>'
                    '<li>Kaliteyi Yapan: %(user)s</li>'
                    '<li>Transfer: %(picking)s</li></ul>') % {
                        'check': check.display_name,
                        'product': check.product_id.display_name,
                        'result': dict(
                            check._fields['quality_state']
                            ._description_selection(self.env)
                        ).get(check.quality_state, check.quality_state),
                        'passed': check.qty_passed,
                        'failed': check.qty_failed,
                        'user': self.env.user.display_name,
                        'picking': (
                            check.picking_id.name or _('(Transfersiz)')),
                    })
            check.qsb_result_activity_id = activity[:1].id
            self.env['bus.bus']._sendone(
                batch.user_id.partner_id,
                'qsb_quality_result', {
                    'type': ('success' if check.quality_state == 'pass'
                             else 'danger'),
                    'sticky': True,
                    'lines': [_('Kalite Kontrol Yapıldı')],
                    'batch_id': batch.id,
                    'batch_name': batch.name,
                })

    def do_pass(self):
        res = super().do_pass()
        self._qsb_notify_batch_result()
        return res

    def do_fail(self):
        res = super().do_fail()
        self._qsb_notify_batch_result()
        return res
