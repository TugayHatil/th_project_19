# -*- coding: utf-8 -*-
{
    'name': 'MRP BoM Bulk Code Search',
    'version': '19.0.1.0.1',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Excel\'den ürün kodlarını toplu yapıştırıp reçete listesini filtrele',
    'description': """
        Reçete (BoM) listesinde çok sayıda ürün kodunu aynı anda arama.
        Excel'den kopyalanan kod listesi yapıştırılır, hangi kodların
        reçetesi olduğu önizlemede gösterilir, tek tıkla eşleşen
        reçeteler listelenir. Reçete listesindeki işlem menüsünden
        "Toplu Kod Ara" ile açılır.
    """,
    'author': 'Projet Solutions',
    'website': 'https://www.projetsolutions.com',
    'license': 'LGPL-3',
    'depends': ['mrp'],
    'data': [
        'security/ir.model.access.csv',
        'views/mrp_bom_code_search_views.xml',
    ],
    'installable': True,
    'application': False,
}
