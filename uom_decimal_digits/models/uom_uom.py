# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class UomUom(models.Model):
    _inherit = 'uom.uom'

    def _selection_decimal_digits(self):
        max_digits = self.env['decimal.precision'].precision_get('Product Unit')
        return [(str(i), str(i)) for i in range(max_digits + 1)]

    decimal_digits = fields.Selection(
        selection='_selection_decimal_digits',
        string='Miktar Ondalık Hane Sayısı',
        help="Miktar alanlarının gösteriminde kullanılacak ondalık hane sayısı. "
             "Boş bırakılırsa 'Product Unit' Decimal Accuracy değeri kullanılır. "
             "0 geçerli bir değerdir ve ondalık ayırıcı olmadan gösterim sağlar.",
    )

    @api.constrains('decimal_digits')
    def _check_decimal_digits(self):
        max_digits = self.env['decimal.precision'].precision_get('Product Unit')
        for uom in self:
            if uom.decimal_digits not in (False, '') and int(uom.decimal_digits) > max_digits:
                raise ValidationError(
                    "Miktar ondalık hane sayısı, 'Product Unit' Decimal Accuracy "
                    "değerinden (%s) büyük olamaz." % max_digits
                )
