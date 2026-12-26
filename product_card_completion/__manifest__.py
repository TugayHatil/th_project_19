# -*- coding: utf-8 -*-
{
    'name': "Ürün Kartı Tamamlanma ve Yetkilendirme",

    'summary': "Ürün kartı alan yetkilendirme, tamamlanma takibi ve "
               "operasyonel kullanım engelleme",

    'description': """
Dinamik ürün kartı alan yönetimi.

- Ürün kartı alanlarını sorumlu kullanıcı gruplarına atama
  (Stok > Yapılandırma > Ürün Kartı Alan Yetkilendirmeleri)
- Kullanıcılar yalnızca gruplarının sahip olduğu alanları düzenleyebilir;
  diğer yönetilen alanlar salt okunurdur (sunucu tarafında zorlanır:
  arayüz, RPC, API, import)
- Ürün kartında tamamlanma yüzdesi, grup bazında durum ve eksik alan
  listesi — manuel onay gerekmez
- Zorunlu alanları eksik ürünler satış siparişi, satınalma siparişi,
  malzeme talebi, üretim emri ve stok operasyonlarında kullanılamaz
- Merkezi takip ekranı (Stok > Ürünler > Ürün Kartı Takip): durum,
  eksik alanlar ve sorumlu gruplar
- Yönetilen alanların değişiklik geçmişi ürün kartında
""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Inventory',
    'version': '19.0.1.4.0',

    'depends': [
        'product',
        'stock',
        'sale',
        'purchase',
        'mrp',
        'purchase_request',
    ],

    'data': [
        'security/ir.model.access.csv',
        'views/product_field_authorization_views.xml',
        'views/product_card_tracking_views.xml',
        'views/product_template_views.xml',
        'views/mrp_bom_views.xml',
        'views/pcc_incomplete_wizard_views.xml',
        'views/res_config_settings_views.xml',
        'views/menus.xml',
    ],

    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
