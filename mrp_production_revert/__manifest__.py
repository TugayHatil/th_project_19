{
    'name': 'MRP Production Revert',
    'version': '19.0.1.2.0',
    'category': 'Manufacturing',
    'summary': 'Tamamlanan üretim emrini ters stok kayıtlarıyla geri alır ve aynı üretim grubunda yeni emir açar',
    'description': """
Tamamlanmış (done) bir üretim emrini geri alır:

- Yapılan stok hareketlerinin ters kayıtları oluşturulur (mamul çıkış, bileşen iade).
  Orijinal ve ters hareketler silinmez, izlenebilirlik korunur.
- Aynı üretim grubunda (production_group), "-NNN" backorder suffix'li yeni bir
  üretim emri açılır; Ana Üretim gruplamasında planlanan miktar "yapılacak iş"
  olarak görünmeye devam eder.
- Geri alınan orijinal emir aynı grupta 'cancel' durumuna çekilir (stok
  hareketleri korunur) ve yeni emirle çapraz bağlanır
  (reverted_by_id / reverted_from_id).
- Yetki: "Üretim Geri Alım Yetkilisi" grubu gereklidir (üretim yöneticilerine
  otomatik verilir).
""",
    'depends': ['mrp', 'mrp_production_main_group', 'mrp_cogi'],
    'data': [
        'security/mrp_production_revert_security.xml',
        'views/mrp_production_views.xml',
    ],
    'installable': True,
    'license': 'LGPL-3',
}
