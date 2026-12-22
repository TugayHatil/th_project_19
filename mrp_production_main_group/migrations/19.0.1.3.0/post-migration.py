# -*- coding: utf-8 -*-
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for production in env['mrp.production'].search([]):
        base = (production.production_group_id.name
                or production.name or '')
        product = production.product_id.display_name or ''
        production.main_production = (
            '%s - %s' % (base, product) if product else base)
