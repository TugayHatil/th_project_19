# -*- coding: utf-8 -*-
from odoo import models, _
from odoo.exceptions import UserError


class MrpBom(models.Model):
    _name = 'mrp.bom'
    _inherit = ['mrp.bom', 'product.card.mixin']

    def check_card_completion(self):
        """Zorunlu kart alanları eksik olan her reçeteyi listeleyen
        UserError fırlatır. Üretim emri ve parçalama emri doğrulama
        noktalarından çağrılır.
        'warn' modunda sessizce geçer; onay aksiyonlarındaki uyarı
        _pcc_guard_action üzerinden yürür."""
        if self._card_enforcement() != 'block':
            return
        problems = []
        for bom in self:
            missing = bom._card_missing_descriptions()
            if missing:
                problems.append(_(
                    '- %s reçetesi operasyonel kullanıma uygun değildir. '
                    'Eksik bilgiler: %s.',
                    bom.display_name, ', '.join(missing)))
        if problems:
            raise UserError(_(
                'Eksik reçete kartları:\n%s', '\n'.join(problems)))

    def action_card_completion(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Reçete Kartı Tamamlanma',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(self.env.ref(
                'product_card_completion'
                '.mrp_bom_card_completion_dialog').id, 'form')],
            'target': 'new',
        }
