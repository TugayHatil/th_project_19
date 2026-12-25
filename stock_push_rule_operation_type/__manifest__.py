# -*- coding: utf-8 -*-
{
    'name': "Push Rule Operation Type Filter",

    'summary': "Push kurallarını tetikleyici operasyon türüne göre sınırlandırma",

    'description': """Push Rule (İtme Kuralı) tetiklenmesini operasyon türüne göre sınırlar:

- stock.rule üzerinde 'Tetikleyici Operasyon Türü' (trigger_picking_type_id)
  alanı eklenir. Boş bırakılırsa standart Odoo davranışı korunur.
- Alan doluysa kural yalnızca o operasyon türünden gelen stok
  hareketlerinde tetiklenir; eşleşmeyen hareketler kuralı atlar.
- Manual ve Transparent otomatik hareket seçenekleri aynen çalışır.
- Eşleşmeyen kural atlanır, diğer push kuralları ve üst lokasyon
  fallback'i korunur.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory',
    'version': '19.0.1.0.0',

    'depends': [
        'stock',
    ],

    'data': [
        'views/stock_rule_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
