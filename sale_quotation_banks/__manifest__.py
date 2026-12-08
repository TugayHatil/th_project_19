# -*- coding: utf-8 -*-
{
    'name': "Teklif Banka Bilgileri",

    'summary': "Teklif ve proforma çıktılarında seçimli banka hesap bilgileri",

    'description': """Satış tekliflerine banka hesap bilgileri ekler.

Banka hesabı (res.partner.bank) formuna "Teklifte Kullanılabilir" onayı ve
"Şube" alanı eklenir (Para Birimi'nin altında).

Teklif formunda "Diğer Bilgiler" sekmesinden önce "Banka Bilgileri"
sekmesi bulunur. Sekme, "Teklifte Kullanılabilir" işaretli ve teklifin
para birimiyle eşleşen banka hesaplarıyla otomatik dolar; para birimi
değiştirilirse tablo yeniden filtrelenir. Her satırın başındaki "Çıktıda
Göster" onay kutusu, ilgili banka satırının teklif ve proforma PDF
çıktılarında sayfa altında yer alıp almayacağını belirler. Satır
ekleyerek hesap seçimi manuel de yapılabilir.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Sales/Sales',
    'version': '19.0.2.0.0',

    'depends': [
        'sale',
    ],

    'data': [
        'security/ir.model.access.csv',
        'views/res_partner_bank_views.xml',
        'views/sale_order_views.xml',
        'report/sale_order_report_templates.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
