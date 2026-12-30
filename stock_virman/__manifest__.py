# -*- coding: utf-8 -*-
{
    'name': 'Stok Virmanı',
    'version': '19.0.1.1.0',
    'category': 'Inventory',
    'summary': 'İki ürün arasında sayım farkı ile stok virmanı (onaylı)',
    'description': """
Operasyonlar menüsü altında "Stok Virmanı" ekranı açar:

- Kaynak ve hedef ürün seçilir, her biri için miktar girilir.
- Kayıt/kaydetme: Stok kullanıcısı (Depo Personeli) grubu.
- Onaylama: "Luna | Stok | Sayım Onayı" grubu — onayda emin misiniz sorusu
  sorulur; onaylanınca kaynak ürün sayım farkıyla stoktan düşer, hedef ürün
  sayım farkıyla envantere girer.
- Oluşan stok hareketleri virman kaydındaki akıllı butonla görüntülenir ve
  hareketlerde virman referans numarası taşınır.
- Tüm adımlar chatter üzerinde loglanır.
""",
    'author': 'Projet Solutions',
    'website': 'https://projet.solutions',
    'depends': ['stock'],
    'data': [
        'security/stock_virman_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'views/stock_virman_views.xml',
    ],
    'installable': True,
    'license': 'LGPL-3',
}
