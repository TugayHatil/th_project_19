# -*- coding: utf-8 -*-
{
    'name': 'Purchase Request Line Cancel',
    'version': '19.0.1.7.0',
    'category': 'Purchases',
    'summary': 'Talep satırını doğrudan silme',
    'description': """
        Satınalma taleplerinde satır bazında doğrudan silme.
        Bağlı satınalma siparişi satırı olmayan talep satırları
        talep durumundan bağımsız (onaylı olsa bile) silinebilir.
        İşlemler talep geçmişine (chatter) not düşer.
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
