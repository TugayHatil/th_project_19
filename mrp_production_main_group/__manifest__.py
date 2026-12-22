# -*- coding: utf-8 -*-
{
    'name': 'MRP Ana Üretim Gruplama',
    'version': '19.0.1.5.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Bölünmüş üretim emirlerini ana üretim emrine göre gruplama',
    'description': """
        Üretim emri parçalı işlemle bölündüğünde oluşan -001, -002 ...
        emirlerinin ait olduğu kök üretim emrini "Ana Üretim" alanında
        gösterir (örn. WH/MO/00039). Liste görünümünde Ana Üretim'e göre
        gruplandığında planlanan ve üretilen miktar toplamları görülür.
        Arama görünümüne "Ana Üretim" grup filtresi ekler.
    """,
    'author': 'Projet Solutions',
    'website': 'https://www.projetsolutions.com',
    'license': 'LGPL-3',
    'depends': ['mrp'],
    'data': [
        'views/mrp_production_views.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
}
