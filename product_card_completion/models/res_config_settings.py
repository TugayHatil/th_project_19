# -*- coding: utf-8 -*-
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pcc_enforcement = fields.Selection(
        [('warn', 'Uyarı'), ('block', 'Engel')],
        string='Eksik Kart Verisi', required=True, default='warn',
        config_parameter='product_card_completion.enforcement',
        help="Zorunlu kart alanları eksik kayıtlar operasyonlarda "
             "kullanıldığında davranışı belirler. Uyarı: kullanıcı "
             "uyarılır ve devam edebilir. Engel: işlem tamamen "
             "bloke edilir.")
