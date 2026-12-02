# -*- coding: utf-8 -*-
{
    'name': "Purchase Order Revision",

    'summary': "Onaylanan satınalma siparişlerinde revizyon numarası takibi",

    'description': """Onaylanıp sonradan revize edilen satınalma siparişlerinin
revizyon numarasını otomatik günceller ve sipariş üzerinde
gösterir.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Purchase',
    'version': '19.0.1.0.0',

    'depends': ['purchase'],

    'data': [
        'views/purchase_order_views.xml',
    ],
    'license': 'LGPL-3',
    'pre_init_hook': 'pre_init_hook',
    'installable': True,
    'auto_install': False,
}
