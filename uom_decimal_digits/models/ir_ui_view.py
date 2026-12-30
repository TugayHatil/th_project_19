# -*- coding: utf-8 -*-
from odoo import models


class IrUiView(models.Model):
    _inherit = 'ir.ui.view'

    def _get_view_field_attributes(self):
        return super()._get_view_field_attributes() + ['uom_dp']
