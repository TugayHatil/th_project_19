# -*- coding: utf-8 -*-
{
    'name': "Purchase Order Line Split",

    'summary': "Teklif talebi (taslak) aşamasında sipariş satırını miktarlara göre parçalama",

    'description': """Satınalma siparişi taslak (Teklif Talebi) durumundayken
sipariş satırındaki "Parçala" butonu ile satırı girilen miktarlara göre
birden fazla satıra böler. Her parça orijinal satırın tüm özelliklerini
(ürün, fiyat, vergi, analitik, MPN, talep satırı bağlantısı) korur;
amacı aynı ürünün farklı miktarlarının farklı geliş tarihleriyle
takip edilebilmesidir.

Kullanım: Satır listesindeki makas ikonuna tıklayın, açılan sihirbazda
miktarları (ve istenirse her parça için beklenen geliş tarihini) girin.
Miktar toplamı orijinal satır miktarına eşit olmalıdır. Yalnızca taslak
durumundaki siparişlerde ve ürün satırlarında kullanılabilir.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Purchase',
    'version': '19.0.1.2.0',

    'depends': [
        'purchase',
        'purchase_request',
    ],

    'data': [
        'security/ir.model.access.csv',
        'views/purchase_order_line_split_wizard_views.xml',
        'views/purchase_order_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
