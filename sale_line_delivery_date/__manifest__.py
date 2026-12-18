# -*- coding: utf-8 -*-
{
    'name': "Sale Line Delivery Date",

    'summary': "Satış sipariş satırına Teslim Tarihi alanı; girilen tarihten teslim süresi (gün) otomatik hesaplanır",

    'description': """Satış sipariş satırlarına düzenlenebilir Teslim Tarihi alanı ekler.

Standartta satırda Teslim Süresi (Lead Time) gün cinsinden girilir.
Bu modül sayesinde tarih seçilebilir; seçilen tarih ile sipariş
tarihi arasındaki gün farkı teslim süresine otomatik yazılır.

Ters yön de çalışır: teslim süresi (gün) değiştirildiğinde
Teslim Tarihi, sipariş tarihi + gün olarak güncellenir.

Teslim tarihi, sipariş tarihinden önce seçilemez.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Sales/Sales',
    'version': '19.0.1.2.0',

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
