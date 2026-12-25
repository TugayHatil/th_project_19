# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

MANAGED_MODELS = ('product.template', 'product.product')


class ProductFieldAuthorization(models.Model):
    _name = 'product.field.authorization'
    _description = 'Ürün Kartı Alan Yetkilendirmesi'
    _order = 'group_id, id'

    group_id = fields.Many2one(
        'res.groups', string='Yetkili Grup', required=True,
        ondelete='cascade')
    field_ids = fields.Many2many(
        'ir.model.fields', string='Zorunlu Alanlar', required=True,
        domain=[
            ('model', 'in', list(MANAGED_MODELS)),
            ('ttype', 'not in', ['one2many', 'binary']),
        ])
    active = fields.Boolean(string='Aktif', default=True)

    @api.constrains('field_ids', 'active')
    def _check_field_uniqueness(self):
        definitions = self.env['product.field.authorization'].sudo().search(
            [('active', '=', True)])
        for rec in self.filtered('active'):
            duplicates = rec.field_ids & (definitions - rec).field_ids
            if duplicates:
                raise ValidationError(_(
                    'Aynı alan birden fazla gruba atanamaz. '
                    'Çakışan alanlar: %s',
                    ', '.join(duplicates.mapped('field_description'))))

    @api.model
    def _active_definitions(self):
        return self.sudo().search([('active', '=', True)])
