{
    'name': 'UoM Decimal Digits',
    'summary': 'Ölçü birimi bazlı miktar ondalık gösterim hassasiyeti',
    'version': '19.0.1.0.0',
    'category': 'Inventory',
    'depends': ['uom'],
    'data': [
        'views/uom_uom_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'uom_decimal_digits/static/src/js/uom_precision_service.js',
            'uom_decimal_digits/static/src/js/float_field_uom.js',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
