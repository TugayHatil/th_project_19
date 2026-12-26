# -*- coding: utf-8 -*-
from lxml import etree

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError
from odoo.fields import Domain

_STATUS_SELECTION = [
    ('not_started', 'Başlanmadı'),
    ('in_progress', 'Devam Ediyor'),
    ('done', 'Tamamlandı'),
]


class ProductCardMixin(models.AbstractModel):
    """product.template ve product.product için ortak tamamlanma /
    yetkilendirme mantığı. Yönetilen alan değerlendirmesi:
    - kaydın kendi modelinde tanımlı alanlar -> kaydın kendisi
    - template üzerindeki product.product alanları -> tüm varyantlar
      dolu olmalı
    - varyant üzerindeki product.template alanları -> template'i
    """
    _name = 'product.card.mixin'
    _description = 'Ürün Kartı Tamamlanma Mixin'

    auth_managed = fields.Boolean(
        compute='_compute_auth_completion')
    auth_total_count = fields.Integer(
        string='Toplam Zorunlu Alan', compute='_compute_auth_completion')
    auth_done_count = fields.Integer(
        string='Tamamlanan Alan', compute='_compute_auth_completion')
    auth_completion = fields.Float(
        string='Tamamlanma %', compute='_compute_auth_completion')
    auth_is_complete = fields.Boolean(
        string='Operasyona Uygun', compute='_compute_auth_completion',
        search='_search_auth_is_complete')
    auth_status = fields.Selection(
        _STATUS_SELECTION, string='Kart Durumu',
        compute='_compute_auth_completion',
        search='_search_auth_status')
    auth_missing_fields = fields.Char(
        string='Eksik Alanlar', compute='_compute_auth_completion')
    auth_missing_group_ids = fields.Many2many(
        'res.groups', string='Eksik Alan Grupları',
        compute='_compute_auth_completion',
        search='_search_auth_missing_group_ids')
    auth_missing_group_names = fields.Char(
        string='Sorumlu Gruplar', compute='_compute_auth_completion')
    auth_group_line_ids = fields.Many2many(
        'pcc.group.status.line', string='Grup Durumu',
        compute='_compute_auth_group_lines')

    # ---------------------------------------------------------- helpers --

    @api.model
    def _card_definitions(self):
        return self.env['product.field.authorization']._active_definitions()

    @api.model
    def _card_is_empty(self, field, record):
        """Alan tipine uygun boşluk kontrolü. Boolean False gerçek bir
        cevaptır, asla eksik sayılmaz."""
        if field.ttype == 'boolean':
            return False
        return not record.sudo()[field.name]

    def _card_items(self):
        """(definition, field, target_record) demetleri."""
        self.ensure_one()
        items = []
        for definition in self._card_definitions():
            if not definition._record_matches(self):
                continue
            for field_rec in definition.field_ids:
                if field_rec.model == self._name:
                    items.append((definition, field_rec, self))
                elif (self._name == 'product.template'
                        and field_rec.model == 'product.product'):
                    for variant in self.product_variant_ids:
                        items.append((definition, field_rec, variant))
                elif (self._name == 'product.product'
                        and field_rec.model == 'product.template'):
                    items.append(
                        (definition, field_rec, self.product_tmpl_id))
                elif (self._name == 'mrp.bom'
                        and field_rec.model == 'mrp.routing.workcenter'):
                    for operation in self.operation_ids:
                        items.append(
                            (definition, field_rec, operation))
        return items

    def _card_missing_items(self):
        self.ensure_one()
        return [item for item in self._card_items()
                if self._card_is_empty(item[1], item[2])]

    def _card_missing_descriptions(self):
        self.ensure_one()
        return sorted({f.field_description
                       for _d, f, _t in self._card_missing_items()})

    def _card_fill_field_names(self, group):
        """Bir gruba ait eksik alanların, kayıt üzerinde doldurulabilir
        alan adları. Satır-içi alanlar (örn. mrp.routing.workcenter)
        yerine üst o2m alanı döner."""
        self.ensure_one()
        o2m_map = {
            ('product.template', 'product.product'): 'product_variant_ids',
            ('mrp.bom', 'mrp.routing.workcenter'): 'operation_ids',
        }
        names = set()
        for definition, field_rec, _t in self._card_missing_items():
            if definition.group_id != group:
                continue
            if field_rec.model == self._name:
                names.add(field_rec.name)
            else:
                o2m = o2m_map.get((self._name, field_rec.model))
                if o2m:
                    names.add(o2m)
        return sorted(names)

    @api.model
    def _card_enforcement(self):
        """'warn' (varsayılan) veya 'block'. Stok ayarlarından
        product_card_completion.enforcement parametresi ile yönetilir."""
        return self.env['ir.config_parameter'].sudo().get_param(
            'product_card_completion.enforcement', 'warn')

    # ----------------------------------------------------------- compute --

    def _compute_auth_completion(self):
        definitions = self._card_definitions()
        for rec in self:
            missing = rec._card_missing_items()
            total = len(rec._card_items())
            done = total - len(missing)
            rec.auth_managed = bool(total)
            rec.auth_total_count = total
            rec.auth_done_count = done
            rec.auth_completion = (done / total * 100) if total else 100.0
            rec.auth_is_complete = not missing
            rec.auth_status = (
                'done' if total == 0 else
                'not_started' if done == 0 else
                'in_progress' if missing else 'done')
            rec.auth_missing_fields = ', '.join(sorted(
                {f.field_description for _d, f, _t in missing}))
            groups = self.env['res.groups'].browse(sorted(
                {d.group_id.id for d, _f, _t in missing}))
            rec.auth_missing_group_ids = groups
            rec.auth_missing_group_names = ', '.join(
                sorted(set(groups.mapped('name'))))

    def _compute_auth_group_lines(self):
        Line = self.env['pcc.group.status.line']
        for rec in self:
            lines = Line
            if rec.id and not isinstance(rec.id, models.NewId):
                for definition in rec._card_definitions():
                    items = [(f, t) for d, f, t in rec._card_items()
                             if d == definition]
                    if not items:
                        continue
                    missing = sorted(
                        {f.field_description for f, t in items
                         if rec._card_is_empty(f, t)})
                    total = len({f.field_description for f, _t in items})
                    status = (
                        'done' if not missing else
                        'not_started' if len(missing) == total else
                        'in_progress')
                    lines |= Line.create({
                        'res_model': rec._name,
                        'res_id': rec.id,
                        'group_id': definition.group_id.id,
                        'status': status,
                        'missing_names':
                            ', '.join(missing) if missing else '-',
                    })
            rec.auth_group_line_ids = lines

    # ------------------------------------------------------------ search --

    def _search_auth_is_complete(self, operator, value):
        wanted = bool(value) if not isinstance(
            value, (list, tuple)) else set(map(bool, value))
        matched = [
            p.id for p in self.env[self._name].search([])
            if (p.auth_is_complete == wanted
                if isinstance(wanted, bool)
                else p.auth_is_complete in wanted)]
        return [('id', 'in' if operator in ('=', 'in') else 'not in',
                 matched)]

    def _search_auth_status(self, operator, value):
        if isinstance(value, str):
            wanted = [value]
        else:
            try:
                wanted = list(value)
            except TypeError:
                wanted = [value]
        matched = [p.id for p in self.env[self._name].search([])
                   if p.auth_status in wanted]
        return [('id', 'in' if operator in ('=', 'in') else 'not in',
                 matched)]

    def _search_auth_missing_group_ids(self, operator, value):
        groups = self._search_groups_value(value, operator)
        wanted = set(groups.ids)
        matched = [
            p.id for p in self.env[self._name].search([])
            if wanted & set(p.auth_missing_group_ids.ids)]
        positive = operator in (
            '=', 'in', 'ilike', 'any', 'any!', 'child_of')
        return [('id', 'in' if positive else 'not in', matched)]

    @api.model
    def _search_groups_value(self, value, operator):
        """Domain operatöründen gelen her value formunu res.groups
        recordset'ine çevirir (ilike/any/child_of/pair/OrderedSet)."""
        groups = self.env['res.groups']
        if isinstance(value, str):
            groups = groups.search([('name', 'ilike', value)])
        elif isinstance(value, models.BaseModel):
            groups = value
        elif isinstance(value, Domain):
            groups = groups.search(value)
        else:
            try:
                seq = list(value)
            except TypeError:
                seq = [value]
            ids = []
            for item in seq:
                if isinstance(item, models.BaseModel):
                    ids += item.ids
                elif isinstance(item, (list, tuple)):
                    ids.append(item[0])
                elif isinstance(item, int):
                    ids.append(item)
            groups = groups.browse(ids)
        if operator == 'child_of' and groups:
            groups = groups.search([('id', 'child_of', groups.ids)])
        return groups

    # ------------------------------------------------------- permissions --

    @api.model
    def _card_managed_field_records(self, definitions=None):
        if definitions is None:
            definitions = self._card_definitions()
        return definitions.field_ids.filtered(
            lambda f: f.model == self._name)

    @api.model
    def _card_user_allowed_names(self, definitions=None):
        """None = kısıtlama yok (admin/superuser), değilse kullanıcının
        düzenleyebileceği alan adları kümesi."""
        if self.env.su or self.env.uid == 1 or self.env.user.has_group(
                'base.group_system'):
            return None
        if definitions is None:
            definitions = self._card_definitions()
        user_groups = self.env.user.group_ids
        return set(definitions.filtered(
            lambda d: d.group_id in user_groups).field_ids
            .filtered(lambda f: f.model == self._name).mapped('name'))

    @api.model
    def _card_check_write_permission(self, vals):
        if self.env.su or self.env.uid == 1 or self.env.user.has_group(
                'base.group_system'):
            return
        all_defs = self._card_definitions()
        if not all_defs:
            return
        user_groups = self.env.user.group_ids
        targets = list(self) or [self.env[self._name].new(vals)]
        denied = set()
        labels = {}
        for record in targets:
            definitions = all_defs.filtered(
                lambda d: d._record_matches(record))
            managed = definitions.field_ids.filtered(
                lambda f: f.model == self._name)
            touched = set(vals) & set(managed.mapped('name'))
            if not touched:
                continue
            allowed = set(definitions.filtered(
                lambda d: d.group_id in user_groups).field_ids
                .filtered(lambda f: f.model == self._name)
                .mapped('name'))
            denied |= touched - allowed
            labels.update(
                {f.name: f.field_description for f in managed})
        if denied:
            raise AccessError(_(
                'Bu ürün kartı alanlarını değiştirme yetkiniz yok: %s',
                ', '.join(labels[n] for n in sorted(denied))))

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        """pcc_fill_fields context'i varken kartın yalnızca o alanları
        içeren mini formunu üretir (grup 'Doldur' butonu)."""
        fill = self.env.context.get('pcc_fill_fields')
        if view_type == 'form' and fill:
            result = super().get_view(False, 'form', **options)
            arch = ['<form><sheet><group>']
            arch += ['<field name="%s"/>' % name
                     for name in fill if name in self._fields]
            arch.append(
                '</group></sheet><footer>'
                '<button special="save" string="Kaydet"'
                ' class="btn-primary"/>'
                '<button special="cancel" string="Vazgeç"/>'
                '</footer></form>')
            result['arch'] = ''.join(arch)
            result['view_id'] = False
            return result
        return super().get_view(view_id, view_type, **options)

    @api.model
    def get_views(self, views, options=None):
        result = super().get_views(views, options)
        allowed = self._card_user_allowed_names()
        if allowed is not None:
            managed = set(self._card_managed_field_records().mapped('name'))
            restricted = managed - allowed
            form = result.get('views', {}).get('form') or {}
            arch = form.get('arch')
            if restricted and arch:
                doc = etree.fromstring(
                    arch if isinstance(arch, bytes) else arch.encode())
                for node in doc.iter('field'):
                    if node.get('name') in restricted:
                        node.set('readonly', '1')
                form['arch'] = etree.tostring(doc, encoding='unicode')
        return result

    # ------------------------------------------------------- orm hooks ---

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._card_check_write_permission(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._card_check_write_permission(vals)
        return super().write(vals)
