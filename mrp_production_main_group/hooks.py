# -*- coding: utf-8 -*-


def post_init_hook(env):
    """Mevcut emirlerin Ana Üretim alanını ürün bilgisiyle doldur."""
    for production in env['mrp.production'].search([]):
        base = (production.production_group_id.name
                or production.name or '')
        product = production.product_id.display_name or ''
        production.main_production = (
            '%s - %s' % (base, product) if product else base)
