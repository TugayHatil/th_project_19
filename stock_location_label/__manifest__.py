# -*- coding: utf-8 -*-
{
    'name': "Stock Location Label 135x100",

    'summary': "Konumlar için 135x100mm yatay barkod etiketi",

    'description': """Stok konumları için 135mm x 100mm yatay barkod etiketi.

- Üst yarıda tam konum adı, alt yarıda okunabilir metinli Code128 barkod.
- Sol/sağ 10mm, üst/alt 5mm kenar boşluğu.
- Konum listesi/form görünümünde Yazdır menüsüne eklenir.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Inventory',
    'version': '19.0.1.11.0',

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
