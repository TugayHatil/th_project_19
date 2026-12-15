# -*- coding: utf-8 -*-
{
    'name': "Barcode Product Search",

    'summary': "Barkod uygulamasında ürün kodu/ada göre ürün arama ve "
               "satıra ekleme",

    'description': """Barkod operasyon ekranının alt buton barına "Ürün Ara"
butonu ekler. Barkodu olmayan ürünler için standart ürün arama
diyaloğunu (ad, iç referans kodu, barkod) açar; seçilen ürün barkod
okutulmuş gibi satıra işlenir — mevcut satır varsa miktarı artırılır,
yoksa yeni satır açılır (ek ürün onay akışı dahil). Seri/lot takip
edilen ürünlerde miktar atamadan satırı seçer, lot girişi operatöre
bırakılır.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Barcode',
    'version': '19.0.1.0.0',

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
