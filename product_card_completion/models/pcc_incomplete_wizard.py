# -*- coding: utf-8 -*-
from odoo import fields, models, _
from odoo.exceptions import UserError

ALLOWED_METHODS = {
    'action_confirm', 'button_confirm', 'button_approve',
    'button_validate', 'action_validate',
}


class PccIncompleteWizard(models.TransientModel):
    _name = 'pcc.incomplete.wizard'
    _description = 'Kart Tamamlanma Uyarısı'

    message = fields.Html(readonly=True)
    res_model = fields.Char(readonly=True)
    res_ids = fields.Char(readonly=True)
    method = fields.Char(readonly=True)

    def action_proceed(self):
        self.ensure_one()
        if self.method not in ALLOWED_METHODS:
            raise UserError(_('Geçersiz işlem.'))
        ids = [int(i) for i in (self.res_ids or '').split(',') if i]
        records = self.env[self.res_model].browse(ids)
        return getattr(records.with_context(pcc_skip_warn=True),
                       self.method)()
