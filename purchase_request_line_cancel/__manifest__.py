# -*- coding: utf-8 -*-
{
    'name': 'Purchase Request Line Cancel',
    'version': '19.0.1.0.0',
    'category': 'Purchases',
    'summary': 'Onaylı talep satırını iptal etme ve silme',
    'description': """
        Onaylanmış satınalma taleplerinde satır bazında iptal ve silme.
        Bağlı satınalma siparişi satırı olmayan talep satırları
        "Satırı İptal Et" ile iptal edilir; iptal edilmiş satırlar
        talep onaylı olsa bile silinebilir. İşlemler talep
        geçmişine (chatter) not düşer.
    """,
    'author': 'Projet Solutions',
    'website': 'https://www.projetsolutions.com',
    'license': 'LGPL-3',
    'depends': ['purchase_request'],
    'data': [
        'views/purchase_request_line_cancel_views.xml',
    ],
    'installable': True,
    'application': False,
}
