# -*- coding: utf-8 -*-
{
    'name': "Sale Line Delivery Date",

    'summary': "Satış sipariş satırına Teslim Tarihi alanı; girilen tarihten teslim süresi (gün) otomatik hesaplanır",

    'description': """Satış sipariş satırlarına düzenlenebilir Teslim Tarihi alanı ekler.

Standartta satırda Teslim Süresi (Lead Time) gün cinsinden girilir.
Bu modül sayesinde hem satır listesinde hem satır formunda tarih
seçilebilir; seçilen tarih ile sipariş tarihi arasındaki gün farkı
teslim süresine anında (onchange) yazılır.

Ters yön de çalışır: teslim süresi (gün) veya sipariş tarihi
değiştiğinde Teslim Tarihi, sipariş tarihi + gün olarak güncellenir.
Gün farkı kullanıcı saat dilimine göre hesaplanır.

Teslim tarihi, sipariş tarihinden önce seçilemez.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Sales/Sales',
    'version': '19.0.1.3.0',

    'depends': [
        'sale_stock',
    ],

    'data': [
        'views/sale_order_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
