# -*- coding: utf-8 -*-
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    productions = env['mrp.production'].search([])
    productions._compute_main_production()
    env.flush_all()
