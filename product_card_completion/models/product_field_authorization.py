# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.safe_eval import safe_eval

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
    filter_model = fields.Char(compute='_compute_filter_model')
    filter_domain = fields.Text(
        string='Filtre', default='[]',
        help='Bu tanımın uygulanacağı kayıtları belirler. '
             'Boş bırakılırsa tüm kayıtlara uygulanır.')
    active = fields.Boolean(string='Aktif', default=True)

    @api.depends('card_target')
    def _compute_filter_model(self):
        for rec in self:
            rec.filter_model = (
                'mrp.bom' if rec.card_target == 'bom'
                else 'product.product')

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

    @api.model
    def _pcc_guard_action(self, record, method, *recordsets):
        """Onay aksiyonlarından çağrılır (sale.order.action_confirm vb.).
        Dönüş:
        - eksik yok ya da pcc_skip_warn context'i → None (devam et)
        - 'block' modu → UserError
        - 'warn' modu → pcc.incomplete.wizard act_window (Devam/Vazgeç)
        """
        problems = []
        for records in recordsets:
            for rec in records:
                missing = rec._card_missing_descriptions()
                if missing:
                    problems.append(_(
                        '- %s operasyonel kullanıma uygun değildir. '
                        'Eksik bilgiler: %s.',
                        rec.display_name, ', '.join(missing)))
        if not problems:
            return None
        if self._card_enforcement() == 'block':
            raise UserError(_('Eksik kartlar:\n%s', '\n'.join(problems)))
        if self.env.context.get('pcc_skip_warn'):
            return None
        wizard = self.env['pcc.incomplete.wizard'].sudo().create({
            'message': '<br/>'.join(problems),
            'res_model': record._name,
            'res_ids': ','.join(str(i) for i in record.ids),
            'method': method,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Kart Tamamlanma Uyarısı'),
            'res_model': 'pcc.incomplete.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

    @api.model
    def _card_enforcement(self):
        return self.env['ir.config_parameter'].sudo().get_param(
            'product_card_completion.enforcement', 'warn')

    def _fill_view_for(self, card_model):
        """'Doldur' diyaloğu için bu tanımın alanlarını içeren form
        view'ı üretir/günceller. Satır-içi alanlar (varyant/operasyon)
        o2m liste olarak gömülür."""
        self.ensure_one()
        View = self.env['ir.ui.view'].sudo()
        name = 'pcc.fill.form.%s.%s' % (card_model, self.id)
        arch = self._fill_view_arch(card_model)
        view = View.search(
            [('name', '=', name), ('model', '=', card_model)], limit=1)
        if view:
            view.arch = arch
        else:
            view = View.create({
                'name': name, 'type': 'form', 'model': card_model,
                'arch': arch, 'priority': 1000,
            })
        return view

    def _fill_view_arch(self, card_model):
        self.ensure_one()
        o2m_map = {
            ('product.template', 'product.product'): 'product_variant_ids',
            ('mrp.bom', 'mrp.routing.workcenter'): 'operation_ids',
        }
        direct, children = [], {}
        for field_rec in self.field_ids:
            if field_rec.model == card_model:
                direct.append(field_rec.name)
            else:
                o2m = o2m_map.get((card_model, field_rec.model))
                if o2m:
                    children.setdefault(o2m, []).append(field_rec.name)
        parts = ['<form string="Eksik Alanlar"><sheet>']
        if direct:
            parts.append('<group>')
            parts += ['<field name="%s"/>' % n
                      for n in sorted(set(direct))]
            parts.append('</group>')
        for o2m, fnames in children.items():
            cols = ''.join('<field name="%s"/>' % n
                           for n in sorted(set(fnames)))
            parts.append(
                '<field name="%s" nolabel="1">'
                '<list editable="bottom"><field name="name"/>%s</list>'
                '</field>' % (o2m, cols))
        parts.append(
            '</sheet><footer>'
            '<button special="save" string="Kaydet" class="btn-primary"/>'
            '<button special="cancel" string="Vazgeç"/>'
            '</footer></form>')
        return ''.join(parts)

    def _record_matches(self, record):
        """Tanımın filtresinin verilen kayda uygulanıp uygulanmadığı.
        Filtre boşsa her kayda uygulanır. product.template kayıtları
        domain'i varyantları üzerinden değerlendirir (domain modeli
        product.product'tur)."""
        self.ensure_one()
        domain = safe_eval(self.filter_domain or '[]')
        if not domain:
            return True
        if (record._name == 'product.template'
                and record.product_variant_ids):
            return bool(
                record.product_variant_ids.filtered_domain(domain))
        try:
            return bool(record.filtered_domain(domain))
        except Exception:
            return True
