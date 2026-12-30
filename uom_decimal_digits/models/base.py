# -*- coding: utf-8 -*-
from odoo import models


class Base(models.AbstractModel):
    _inherit = 'base'

    def _get_view_field_attributes(self):
        return super()._get_view_field_attributes() + ['uom_dp']
