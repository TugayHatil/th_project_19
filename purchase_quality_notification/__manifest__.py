# -*- coding: utf-8 -*-
{
    'name': "Purchase Quality Notification",

    'summary': "Satınalma KK işaretli ürünler için otomatik kalite kontrol noktası, "
               "arıza konumu senkronizasyonu ve gelen transferden kalite ekibine tek butonla bildirim",

    'description': """Ürün kartındaki "Satınalma KK" işaretine bağlı olarak Odoo standart
kalite kontrol mekanizmasını otomatikleştirir.

- Satınalma KK işaretlenen her ürün için tek bir otomatik kalite kontrol
  noktası (quality.point) oluşturulur; işaret kaldırılınca nokta arşivlenir,
  tekrar işaretlenince yeniden etkinleşir. Yeni ürün varyantları noktaya
  otomatik dahil edilir.
- Stok konumlarına "Arıza Konumu mu?" işareti eklenir; işaretli tüm dahili
  konumlar otomatik kalite kontrol noktalarının Arıza Lokasyonları alanıyla
  senkron tutulur.
- Satınalma KK kapsamındaki ürün içeren gelen transferlerde "Kaliteye Gönder"
  butonu görünür; buton kalite ekibine (Quality / User grubu üyeleri) düzenlenebilir
  e-posta şablonu üzerinden bildirim gönderir ve gönderimi transferin
  chatter alanına kaydeder.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Purchase',
    'version': '19.0.1.41.0',

    'depends': [
        'mail',
        'purchase',
        'quality_control',
        'stock',
        'stock_picking_batch',
    ],

    'data': [
        'data/mail_template_data.xml',
        'data/activity_type_data.xml',
        'views/product_category_views.xml',
        'views/product_template_views.xml',
        'views/stock_location_views.xml',
        'views/stock_picking_views.xml',
        'views/stock_picking_batch_views.xml',
        'views/quality_check_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'purchase_quality_notification'
            '/static/src/services/pqn_notification_service.js',
            'purchase_quality_notification'
            '/static/src/scss/pqn_notification.scss',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
