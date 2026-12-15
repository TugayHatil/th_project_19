# -*- coding: utf-8 -*-
{
    'name': "Luna Product Label",
    'summary': "Ürün kartından ölçü seçilebilir etiket yazdırma (100x135 dikey / 40x80 yatay)",
    'description': """Ürün formuna 'Luna Etiket' stat butonu ekler.

- Buton açılır pencerede etiket ölçüsü (100x135 dikey veya 40x80 yatay)
  ve miktar seçimi sunar; varsayılan 100x135 dikeydir.
- Miktar girişi 'Product Unit' ondalık doğruluğunu kullanır ve ürünün
  ölçü birimi yanında gösterilir.
- Yazdır aksiyonu doğrudan rapor aksiyonu döndürür; yazıcı yapılandırılmışsa
  yazıcı seçim penceresi açılır, yoksa PDF indirilir.
- 100x135 etiketi: ürün kodu, ürün adı, büyük QR kod (ürün barkodunu
  kodlar), miktar, ölçü birimi ve günün tarihini içerir.
- 40x80 yatay etiket: solda QR, sağda kod/ad/miktar+UoM/tarih.""",
    'author': "Projet Solutions",
    'website': "https://projet.solutions",
    'category': 'Inventory/Inventory',
    'version': '19.0.1.10.2',
    'depends': [
        'stock',
    ],
    'data': [
        'security/ir.model.access.csv',
        'report/luna_product_label_report.xml',
        'views/luna_product_label_wizard_views.xml',
        'views/product_template_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
