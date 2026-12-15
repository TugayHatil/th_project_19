# -*- coding: utf-8 -*-
{
    'name': "Stock Location Label 100x135",

    'summary': "Konumlar için 100x135mm dikey QR etiketi",

    'description': """Stok konumları için 100mm x 135mm dikey QR etiketi.

- Üstte büyük konum adı (kısa ad), altında büyük QR kod
  (konumun barkodunu kodlar, mobil taramaya uygun).
- Konum listesi/form görünümünde Yazdır menüsüne eklenir.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Inventory',
    'version': '19.0.1.15.1',

    'depends': [
        'stock',
    ],

    'data': [
        'report/location_label_report.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
