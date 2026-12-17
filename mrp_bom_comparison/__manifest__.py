# -*- coding: utf-8 -*-
{
    'name': "MRP BoM Comparison",

    'summary': "İki ürün ağacını (reçete) yan yana karşılaştırır ve aradaki bileşen farklarını listeler",

    'description': """Üretim > Raporlama altına "Reçete Karşılaştırma" menüsü ekler.

İki reçete seçilir, "Karşılaştır" butonu ile sadece farklı olan
bileşenler listelenir:

- Bir bileşen iki reçetede de aynı miktarla yer alıyorsa listede
  gösterilmez.
- 2. (hedef) reçetede olup 1. (mevcut) reçetede olmayan ya da daha
  yüksek miktarlı bileşenler "Eklenmeli" olarak işaretlenir.
- 1. reçetede olup 2. reçetede olmayan ya da daha yüksek miktarlı
  bileşenler "Çıkarılacak" olarak işaretlenir.

"Çok Kademeli" seçeneği işaretlendiğinde yarı mamul bileşenlerin
alt reçeteleri de patlatılır ve karşılaştırma en alt seviye
hammaddeler üzerinden toplam miktarlarla yapılır.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Manufacturing/Manufacturing',
    'version': '19.0.1.0.0',

    'depends': [
        'mrp',
    ],

    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/mrp_bom_comparison_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
