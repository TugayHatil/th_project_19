# -*- coding: utf-8 -*-


def post_init_hook(env):
    """Mevcut emirlerin Ana Üretim alanını kök referansla doldur."""
    productions = env['mrp.production'].search([])
    productions._compute_main_production()
    env.flush_all()
