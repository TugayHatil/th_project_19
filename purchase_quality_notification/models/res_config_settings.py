# -*- coding: utf-8 -*-
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pqn_reference_point_id = fields.Many2one(
        'quality.point', string='Referans Kalite Noktası',
        config_parameter='purchase_quality_notification.reference_point_id',
        domain=[('auto_purchase_tmpl_id', '=', False)],
        help='Satınalma KK işaretli yeni ürünler için oluşturulan otomatik '
             'kalite kontrol noktalarının şablonu. Yeni nokta bu kaynaktaki '
             'test tipi, ekip, sorumlu, tolerans ve kontrol sıklığı gibi '
             'ayarları devralır; ürün, işlem tipi ve satır bazlı ölçüm '
             'bilgisi her zaman otomatik atanır.')
