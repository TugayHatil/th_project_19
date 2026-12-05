# -*- coding: utf-8 -*-
{
    'name': "Purchase Report Custom",

    'summary': "Satınalma çıktıları için özel görünüm düzenlemeleri",

    'description': """Satınalma çıktıları (Teklif Talebi, Satınalma Siparişi)
için özel görünüm düzenlemeleri bu modülde toplanır.

- Vergi sıfır olduğunda satır tablosundaki Vergiler sütununu ve
  alt toplamdaki Vergi Hariç / vergi satırlarını gizler.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Purchase',
    'version': '19.0.1.1.1',

    'depends': [
        'purchase',
    ],

    'data': [
        'views/report_templates.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
