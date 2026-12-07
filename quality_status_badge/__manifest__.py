# -*- coding: utf-8 -*-
{
    'name': "Quality Status Badge",

    'summary': "Transfer ve batch operasyon satırlarında ürün-bazlı kalite "
               "durumunu renkli etiket olarak gösterir",

    'description': """Ürün bazlı (measure_on='product') kalite kontrollerinin
durumunu stok transferi operasyon satırlarında ve batch operasyon
satırlarında renkli etiket olarak gösterir:

- Yapılacak  → turkuvaz
- Başarılı   → yeşil
- Başarısız  → kırmızı

Yalnızca görüntüleme katmanıdır; kalite akışını değiştirmez.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Quality',
    'version': '19.0.1.23.0',

    'depends': [
        'mail',
        'quality_control',
        'stock',
        'stock_picking_batch',
    ],

    'data': [
        'data/activity_type_data.xml',
        'data/stock_picking_type_data.xml',
        'data/mail_template_data.xml',
        'views/quality_check_views.xml',
        'views/quality_point_views.xml',
        'views/stock_picking_views.xml',
        'views/stock_picking_batch_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'quality_status_badge'
            '/static/src/services/qsb_notification_service.js',
            'quality_status_badge'
            '/static/src/scss/qsb_notification.scss',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
