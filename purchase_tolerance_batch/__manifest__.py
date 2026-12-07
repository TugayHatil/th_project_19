# -*- coding: utf-8 -*-
{
    'name': "Purchase Tolerance — Batch Transfers",

    'summary': "Toplu transferlerde tolerans durumu ve tolerans/iade smart button'ları",

    'description': """Purchase Tolerance köprü modülü (batch desteği).

stock_picking_batch kuruluysa otomatik yüklenir; toplu transfer formuna
tolerans talebi ve tolerans iade transferi smart button'ları ekler,
operasyon satırlarına Tolerans Durumu kolonu getirir.""",

    'author': "Projet Solutions",
    'website': "https://projet.solutions",

    'category': 'Inventory/Purchase',
    'version': '19.0.1.0.0',

    'depends': [
        'purchase_tolerance',
        'stock_picking_batch',
    ],

    'data': [
        'views/stock_picking_batch_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
}
