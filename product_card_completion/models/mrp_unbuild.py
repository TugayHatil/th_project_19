# -*- coding: utf-8 -*-
from odoo import api, models, _


class MrpUnbuild(models.Model):
    _inherit = 'mrp.unbuild'

    def action_validate(self):
        wiz = self.env['product.field.authorization']._pcc_guard_action(self, 
            'action_validate',
            self.mapped('bom_id') | self.mapped('mo_id.bom_id'))
        if wiz:
            return wiz
        return super().action_validate()

    @api.onchange('bom_id')
    def _onchange_bom_card_completion(self):
        if self.bom_id:
            missing = self.bom_id._card_missing_descriptions()
            if missing:
                return {'warning': {
                    'title': _('Eksik reçete kartı'),
                    'message': _(
                        '%s reçetesi operasyonel kullanıma uygun değildir. '
                        'Eksik bilgiler: %s.',
                        self.bom_id.display_name, ', '.join(missing)),
                }}

    @api.model_create_multi
    def create(self, vals_list):
        unbuilds = super().create(vals_list)
        (unbuilds.mapped('bom_id')
         | unbuilds.mapped('mo_id.bom_id')).check_card_completion()
        return unbuilds

    def write(self, vals):
        result = super().write(vals)
        if 'bom_id' in vals:
            self.mapped('bom_id').check_card_completion()
        return result
