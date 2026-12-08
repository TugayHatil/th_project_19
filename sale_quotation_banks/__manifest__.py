# -*- coding: utf-8 -*-
{
    'name': "Teklif Banka Bilgileri",

    'summary': "Teklif ve proforma çıktılarında seçimli banka hesap bilgileri",

    'description': """Satış tekliflerine banka hesap bilgileri ekler.

Satış > Yapılandırma > Satış Siparişleri altına "Teklif Bankaları" menüsü
eklenir. Burada banka hesap satırlarından (Banka Adı, Şube, Hesap Adı,
IBAN, SWIFT Kodu) oluşan tekrar kullanılabilir şablonlar tanımlanır.
Şablondaki "Ön Tanımlı" işareti yeni tekliflere otomatik uygulanır;
aynı anda yalnızca bir şablon ön tanımlı olabilir.

Teklif formunda "Diğer Bilgiler" sekmesinden önce "Banka Bilgileri"
sekmesi eklenir. Sekmedeki "Banka Bilgi Şablonu" alanı seçilen şablonun
satırlarını tabloya otomatik doldurur. Her satırın başındaki "Çıktıda
Göster" onay kutusu, ilgili banka satırının teklif ve proforma PDF
çıktılarında sayfa altında yer alıp almayacağını belirler.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Sales/Sales',
    'version': '19.0.1.4.0',

    'depends': [
        'sale',
    ],

    'data': [
        'security/ir.model.access.csv',
        'views/res_partner_bank_views.xml',
        'views/sale_bank_template_views.xml',
        'views/sale_order_views.xml',
        'views/sale_bank_template_menus.xml',
        'report/sale_order_report_templates.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
