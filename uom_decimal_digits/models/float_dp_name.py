# -*- coding: utf-8 -*-
from odoo.fields import Float


def _description_uom_dp(self, env):
    return self._digits if isinstance(self._digits, str) else None


Float._description_uom_dp = _description_uom_dp
Float.description_attrs = Float.description_attrs + (('uom_dp', '_description_uom_dp'),)
