# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

TARGET_MODELS = {
    'product': ('product.template', 'product.product'),
    'bom': ('mrp.bom', 'mrp.routing.workcenter'),
}
MANAGED_MODELS = tuple(m for models_ in TARGET_MODELS.values()
                       for m in models_)


class ProductFieldAuthorization(models.Model):
    _name = 'product.field.authorization'
    _description = 'Kart Alan Yetkilendirmesi'
    _order = 'card_target, group_id, id'

    card_target = fields.Selection(
        [('product', 'Ürün Kartı'), ('bom', 'Reçete Kartı')],
        string='Kart Tipi', required=True, default='product')
    group_id = fields.Many2one(
        'res.groups', string='Yetkili Grup', required=True,
        ondelete='cascade')
    field_ids = fields.Many2many(
        'ir.model.fields', string='Zorunlu Alanlar', required=True,
        domain=[
            ('model', 'in', list(MANAGED_MODELS)),
            ('ttype', 'not in', ['binary']),
        ])
    product_type_ids = fields.Many2many(
        'pcc.product.type', string='Ürün Tipleri',
        help='Boş bırakılırsa tanım tüm ürün tiplerinde geçerlidir. '
             'Seçim yapılırsa yalnızca seçilen tiplerdeki ürünlere '
             'uygulanır.')
    active = fields.Boolean(string='Aktif', default=True)

    @api.constrains('field_ids', 'card_target')
    def _check_target_models(self):
        for rec in self:
            allowed = TARGET_MODELS[rec.card_target]
            wrong = rec.field_ids.filtered(
                lambda f: f.model not in allowed)
            if wrong:
                raise ValidationError(_(
                    'Seçilen kart tipi ile uyumsuz alanlar: %s',
                    ', '.join(
                        '%s (%s)' % (f.field_description, f.model)
                        for f in wrong)))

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

    def _applies_to_type(self, product_type):
        """Tanımın verilen ürün tipine uygulanıp uygulanmadığı.
        Ürün tipi seçilmemişse her tip için geçerlidir."""
        self.ensure_one()
        types = self.product_type_ids
        return not types or product_type in types.mapped('code')
