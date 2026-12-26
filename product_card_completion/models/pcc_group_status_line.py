# -*- coding: utf-8 -*-
from odoo import fields, models, _

_STATUS_SELECTION = [
    ('not_started', 'Başlanmadı'),
    ('in_progress', 'Devam Ediyor'),
    ('done', 'Tamamlandı'),
]


class PccGroupStatusLine(models.TransientModel):
    """Kart tamamlanma diyaloğundaki grup satırı. 'Doldur' butonu
    kartın yalnızca bu grubun eksik alanlarını içeren mini formunu
    açar (pcc_fill_fields context'i -> get_view)."""
    _name = 'pcc.group.status.line'
    _description = 'Kart Grup Durum Satırı'

    res_model = fields.Char()
    res_id = fields.Integer()
    group_id = fields.Many2one('res.groups', string='Grup')
    status = fields.Selection(_STATUS_SELECTION, string='Durum')
    missing_names = fields.Char(string='Eksik Alanlar')

    def action_fill_fields(self):
        self.ensure_one()
        record = self.env[self.res_model].browse(self.res_id)
        return {
            'type': 'ir.actions.act_window',
            'name': _('%s — Eksik Alanlar', self.group_id.display_name),
            'res_model': record._name,
            'res_id': record.id,
            'views': [[False, 'form']],
            'target': 'new',
            'context': {
                'pcc_fill_fields':
                    record._card_fill_field_names(self.group_id),
            },
        }
