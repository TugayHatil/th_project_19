# -*- coding: utf-8 -*-
{
    'name': "Purchase Request View Customization",

    'summary': "Satınalma talebi görünümlerinde alan gizleme ve çeviri düzenlemeleri",

    'description': """Satınalma talebi görünümlerinde arayüz düzenlemeleri:

- Talep formunda date_start, origin, description alanları gizlenir.
- Talep formundaki satır listesinde estimated_cost, purchased_qty,
  purchase_state sütunları gizlenir.
- Talep liste görünümünde date_start, origin, activity_ids,
  estimated_cost sütunları gizlenir.
- Satınalma talep satırları menüsünde purchased_qty, purchase_state,
  supplier_id sütunları tamamen gizlenir; name (açıklama), estimated_cost,
  assigned_to, product_id, create_date, remaining_qty ve
  production_supervisor_no sütunları varsayılan gizli/opsiyonel olarak gelir.
- Satır listesine ürün kartından ilişkili alanlar eklenir: purchase_group,
  mip_no, production_supervisor_no, default_code (iç referans) ve
  product_name (ürün adı).
- assigned_to alanının Türkçe çevirisi "Onaylayacak" yapılır.
- "Create RFQ" metinlerinin Türkçe çevirisi her yerde
  "Sipariş Oluştur" yapılır (aksiyon menüsü, form butonu, sihirbaz).""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Purchase',
    'version': '19.0.1.3.0',

    'depends': [
        'purchase_request',
        'product_extra_fields',
    ],

    'data': [
        'views/purchase_request_views.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
