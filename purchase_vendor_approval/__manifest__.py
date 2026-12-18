# -*- coding: utf-8 -*-
{
    'name': "Purchase Vendor Approval",

    'summary': "Onaysız tedarikçiye satınalma siparişi onayını engeller; onay grubuna mail ile talep gönderir",

    'description': """Tedarikçi kartına onay mekanizması ekler.

Satınalma siparişi onaylanmak istendiğinde seçilen tedarikçi kontrol
edilir; tedarikçi onaylı değilse sipariş onaylanmaz ve uyarı penceresi
açılır. Teklif oluşturma, gönderme ve iptal akışları kontrol edilmez;
yalnızca onay anında kontrol yapılır.

Uyarı penceresindeki "Onaya Gönder" butonu, "Tedarikçi Onay Yetkilisi"
grubundaki kullanıcılara e-posta gönderir. Mail içeriğinde iki buton
vardır: "Görüntüle" tedarikçi kartını açar, "Onayla" bağlantıyı açan
kullanıcının onay yetkisi varsa tedarikçiyi onaylı olarak işaretler.

Tedarikçi onayını yalnızca onay yetkilisi grubundaki kullanıcılar
verebilir; diğer kullanıcılar onay alanını değiştiremez. Kurulumda
mevcut tedarikçiler (supplier_rank > 0) otomatik onaylı işaretlenir.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Purchase',
    'version': '19.0.1.0.1',

    'depends': [
        'purchase',
        'mail',
    ],

    'data': [
        'security/purchase_vendor_approval_security.xml',
        'security/ir.model.access.csv',
        'views/res_partner_views.xml',
        'views/vendor_approval_templates.xml',
        'wizard/purchase_vendor_approval_wizard_views.xml',
    ],
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'auto_install': False,
}
