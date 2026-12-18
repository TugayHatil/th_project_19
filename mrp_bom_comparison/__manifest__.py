# -*- coding: utf-8 -*-
{
    'name': "MRP BoM Comparison",

    'summary': "İki ürün ağacını (reçete) karşılaştırır, farkları Girecek/Çıkacak olarak listeler ve Excel'e aktarır",

    'description': """SAP CS14 tarzı reçete karşılaştırma aracı. Üretim >
Raporlama altına "Reçete Karşılaştırma" menüsü ekler.

İki reçete seçilir, "Karşılaştır" butonu ile sadece farklı olan
bileşenler listelenir:

- Bir bileşen iki reçetede de aynı miktarla yer alıyorsa listede
  gösterilmez.
- 1. reçetede olup 2. reçetede olmayan ya da daha yüksek miktarlı
  bileşenler "Girecek" (yeşil) olarak işaretlenir.
- 2. reçetede olup 1. reçetede olmayan ya da daha yüksek miktarlı
  bileşenler "Çıkacak" (kırmızı) olarak işaretlenir; liste önce
  Çıkacak sonra Girecek satırları gösterir.
- Kendi reçetesi olan bileşenler "Y" (yarı mamul), olmayanlar "H"
  (hammadde) tür etiketi alır.
- "Karşılaştırma Miktarı" alanı ile iki reçete istenen üretim
  miktarı bazında ölçeklenerek kıyaslanır (SAP "Girdi miktarı").

"Çok Kademeli" seçeneği işaretlendiğinde yarı mamul bileşenlerin
alt reçeteleri de patlatılır; yarı mamuller kendi satırlarıyla
görünmeye devam ederken içerikleri de hammadde seviyesinde
karşılaştırılır ve ortak hammaddeler toplam miktarlarıyla
eşleştirilir.

"Excel'e Aktar" butonu karşılaştırma özetini ve renkli fark
tablosunu içeren bir xlsx dosyası indirir.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Manufacturing/Manufacturing',
    'version': '19.0.1.11.0',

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
