# -*- coding: utf-8 -*-
{
    'name': "Quality Status Badge",

    'summary': "Satır bazında kalite durumu, kaliteye gönderim akışı "
               "ve batch sonuç bildirimleri",

    'description': """Ürün bazlı (measure_on='product') kalite kontrolleri
için transfer ve batch operasyonlarına kalite katmanı ekler:

- Kalite durumu etiketi — Yapılacak (gri), Gönderildi (turkuvaz),
  Başarılı (yeşil), Başarısız (kırmızı); transfer ve batch satırlarında
- KK'ya Gönder checkbox'ı + "Kaliteye Gönder" butonu — işaretli
  satırların bekleyen kontrolleri "Kaliteye Gönderildi" işaretlenir ve
  Quality / User grubundaki kullanıcılara mail gider (transferden tek
  picking maili, batch'ten birleşik mail); mail ilgili kaydın
  chatter'ında görünür, satır tekrar işaretlenip yeniden gönderilebilir
- Kontrol tamamlanınca batch sorumlusuna aktivite + ekran bildirimi;
  bildirimdeki buton batch'i açar ve o batch'in bildirimlerini kapatır
- Elle rezervasyonlu (Rezervasyon Yöntemi = Elle) alım türlerinde satır
  miktarı sıfır başlar; kullanıcının girdiği miktar yeniden
  rezervasyonda korunur
- Kontrol noktası formunda Kontrol Bazı / Kontrol Sıklığı / Tip salt
  okunur; batch formundaki çift "Doğrula" butonu (upstream
  quality_control koşul hatası) tekilleştirilir""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Quality',
    'version': '19.0.1.26.0',

    'depends': [
        'mail',
        'quality',
        'quality_control',
        'stock',
        'stock_barcode',
        'stock_picking_batch',
    ],

    'data': [
        'data/activity_type_data.xml',
        'data/stock_picking_type_data.xml',
        'data/mail_template_data.xml',
        'views/quality_check_views.xml',
        'views/quality_point_views.xml',
        'views/stock_picking_views.xml',
        'views/stock_picking_batch_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'quality_status_badge'
            '/static/src/services/qsb_notification_service.js',
            'quality_status_badge'
            '/static/src/barcode/qsb_barcode_demand.js',
            'quality_status_badge'
            '/static/src/scss/qsb_notification.scss',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
