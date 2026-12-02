# -*- coding: utf-8 -*-
{
    'name': "Purchase Report Hide Zero Tax",

    'summary': "Vergisiz satınalma siparişi çıktılarında vergi sütunu ve satırını gizler",

    'description': """Satınalma Siparişi çıktısında, siparişin vergisi sıfır olduğunda
satır tablosundaki Vergiler sütununu ve alt toplamdaki vergi satırını gizler.
Vergi girilmiş siparişlerde görünüm değişmez.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Purchase',
    'version': '19.0.1.1.0',

    'depends': [
        'purchase',
    ],

    'data': [
        'views/report_templates.xml',
    ],
    'installable': True,
    'auto_install': False,
}
