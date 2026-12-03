# -*- coding: utf-8 -*-
{
    'name': "MRP Multi-Level Unbuild",

    'summary': "Parçalama emrinde çok seviyeli, seçmeli yarı mamul sökümü ve sağlam/hurda miktar yönetimi",

    'description': """Standart Parçalama Emri (mrp.unbuild) ekranına hiyerarşik bir
Bileşenler sekmesi ekler. Yarı mamuller için Söküm İşlemi seçilir:
Bütün Olarak Geri Al veya Sök. Sök seçilen yarı mamulün alt reçetesindeki
bileşenler aynı listede (sınırsız seviye) açılır; seçim kaldırıldığında
alt satırlar ve alt seçimler temizlenir.

Tüm bileşenlerde (hammadde ve yarı mamul) hurda miktarı girilir, sağlam
miktar otomatik hesaplanır. Doğrulamada standart parçalama stok hareketleri
korunur: bileşenler hedef konuma girer, hurda miktarlar standart
Hurdaya Ayırma (stock.scrap) emirleriyle hurda konumuna çıkar; sökülen
yarı mamul stoğa girmez, yalnızca alt bileşenleri hareket görür. Hurda
emirleri parçalama emrine bağlanır ve "Hurdalar" akıllı butonundan açılır.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Manufacturing/Manufacturing',
    'version': '19.0.1.0.8',

    'depends': [
        'mrp',
    ],

    'data': [
        'security/ir.model.access.csv',
        'views/mrp_unbuild_views.xml',
        'views/stock_scrap_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'mrp_unbuild_multilevel/static/src/**/*',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
