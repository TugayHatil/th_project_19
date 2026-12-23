# -*- coding: utf-8 -*-
{
    'name': "İhale Yönetimi",

    'summary': "Satış teklifleriyle entegre ihale kayıtları: ihale takibi ve teklif oluşturma",

    'description': """Müşteri ihalelerinin merkezi takibi için İhale Yönetimi.

Satış > Siparişler altında İhaleler menüsü ekler. Her ihale için ihale
numarası, adı, müşteri, tarihler, tıklanabilir aşamalar (Hazırlık /
Teklif Verildi / Tamamlandı / Kaybedildi / İptal), sorumlu, çoklu etiket
seçimi, açıklama ve chatter ekleri içeren bağımsız bir
ihale kaydı tutulur. İhalelere renkli etiketler atanabilir; etiketler
Satış > Yapılandırma > İhale Etiketleri altında yönetilir. Kaybedildi
durumunda kayıt nedeni seçimi zorunludur; nedenler yine Yapılandırma
altındadır.

İhale Satırları sekmesinde ürün, miktar, rakip, kayıp nedeni, kaybedilen
fiyat ve toplam tutar tutulur. "Teklif Oluştur" butonu satırlardaki
ürün ve miktarları yeni teklifin sipariş satırlarına otomatik taşır.
İhale PDF çıktısında her teklifin ürün satırları teklif bazında gruplu
olarak listelenir.

İhale formundaki Teklifler smart button'u bağlı satış tekliflerini
(arşivli revizyonlar dahil) listeler; Teklif Oluştur butonu müşteri,
satış türü (İhale), ihale bağlantısı ve sorumlu bilgileri önceden dolu
standart satış teklifi formunu açar. Yazdır menüsünden ihale PDF çıktısı
alınabilir.

sale.order modeline İhale alanı eklenir. Mevcut Satış Türü (so_type_id)
yapısı kullanılır; modül "İhale" tür kaydını data olarak ekler. Satış türü
"İhale" olduğunda ihale seçimi zorunludur ve yalnızca ilgili müşterinin
ihaleleri seçilebilir. Teklif revizyonlarında (copy) satış türü ve ihale
bağlantısı korunur.

Bağlı teklifi bulunan ihale kayıtları silinemez. İhale Kullanıcısı
grubu salt okunur erişim, İhale Yöneticisi grubu tam yetki sağlar.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Sales/Sales',
    'version': '19.0.1.11.0',

    'depends': [
        'sale',
        'sale_order_type_journal',
    ],

    'data': [
        'security/sale_tender_security.xml',
        'security/ir.model.access.csv',
        'data/sale_tender_data.xml',
        'wizard/sale_tender_lost_wizard_views.xml',
        'views/sale_tender_views.xml',
        'views/sale_order_views.xml',
        'views/sale_tender_lost_reason_views.xml',
        'views/sale_tender_tag_views.xml',
        'views/sale_tender_menus.xml',
        'report/sale_tender_report_templates.xml',
        'report/sale_tender_report.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
