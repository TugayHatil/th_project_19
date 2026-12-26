# -*- coding: utf-8 -*-
{
    'name': "Barcode Product Search",

    'summary': "Barkod uygulamasında ürün kodu/ada göre ürün arama ve "
               "satıra ekleme",

    'description': """Barkod operasyon ekranındaki satır listesinin üstüne
kalıcı bir arama çubuğu ekler. Yazılan metin ekrandaki ürün satırlarını
canlı filtreler — ürün adı, iç referans (kod), ürün/satır barkodu ve
lot adı üzerinde eşleşir; barkodu olmayan ürünleri bulmak için listeyi
daraltır. Filtre satır gruplarını da kapsar (picking, batch ve quant
ekranları); miktar girişi standart satır akışıyla yapılır.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Barcode',
    'version': '19.0.1.2.0',

    'depends': ['stock_barcode'],

    'assets': {
        'web.assets_backend': [
            'barcode_product_search/static/src/product_search.js',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
