# -*- coding: utf-8 -*-
{
    'name': "MRP BoM Structure Export",

    'summary': "Reçete bileşenlerinde hammadde/yarı mamul etiketi ve çok seviyeli reçete ağacını Excel'e aktarma",

    'description': """Reçete (mrp.bom) formundaki Bileşenler listesine Tür sütunu ekler:
hammadde satırlarında gri H, yarı mamul satırlarında mavi Y etiketi gösterir.

Reçete formuna eklenen Excel butonu, reçete ağacını en üst seviyeden
en alttaki hammaddelere kadar açarak (yarı mamul kırılımları dahil)
.xlsx dosyası olarak indirir. Excel sütunları: Bileşen Kodu, Bileşen Adı,
Kullanım Miktarı, Ölçü Birimi. Miktarlar en üst ürünün 1 birimi için
kümülatif kullanım olarak hesaplanır.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Manufacturing/Manufacturing',
    'version': '19.0.1.0.3',

    'depends': [
        'mrp',
    ],

    'data': [
        'views/mrp_bom_views.xml',
    ],

    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
