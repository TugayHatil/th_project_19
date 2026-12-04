# -*- coding: utf-8 -*-
from odoo import api, fields, models


# Fields inherited from the reference quality point. Computed/related
# entries (is_lot_tested_fractionally, show_failure_location,
# spreadsheet_check_cell) are deliberately left out — they are either
# not writable or would write back into the referenced record.
PQN_POINT_TEMPLATE_FIELDS = (
    'title', 'note', 'failure_message', 'test_type_id', 'team_id',
    'user_id', 'measure_frequency_type', 'measure_frequency_unit',
    'measure_frequency_unit_value', 'measure_frequency_value',
    'norm', 'norm_unit', 'tolerance_min', 'tolerance_max',
    'testing_percentage_within_lot', 'test_report_type',
    'spreadsheet_template_id', 'worksheet_document',
    'picking_type_ids', 'failure_location_ids',
)


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    quality_purchase_ok = fields.Boolean(
        string='Satınalma KK', default=False, copy=True,
        help='İşaretlendiğinde bu ürün için satınalma kalite kontrol '
             'noktası oluşturulur; gelen transfer satırı kalite '
             'kontrolü yapılmadan depoya alınamaz.')

    @api.model_create_multi
    def create(self, vals_list):
        templates = super().create(vals_list)
        templates.filtered(
            'quality_purchase_ok')._sync_purchase_quality_point()
        return templates

    def write(self, vals):
        res = super().write(vals)
        if 'quality_purchase_ok' in vals:
            self._sync_purchase_quality_point()
        return res

    def _pqn_reference_point_vals(self):
        # Settings hold a template quality point for new products;
        # whitelisted settings are inherited, the mechanical fields
        # (product, incoming operations, move-line measuring) always
        # come from the sync itself. Empty template fields are left
        # to the standard fallbacks.
        ref_id = self.env['ir.config_parameter'].sudo().get_param(
            'purchase_quality_notification.reference_point_id')
        if not ref_id:
            return {}
        ref = self.env['quality.point'].browse(int(ref_id)).exists()
        if not ref or ref.auto_purchase_tmpl_id:
            return {}
        vals = {}
        for name in PQN_POINT_TEMPLATE_FIELDS:
            field = ref._fields[name]
            value = ref[name]
            if field.type == 'many2one':
                value = value.id
            elif field.type in ('many2many', 'one2many'):
                value = [(6, 0, value.ids)]
            if value:
                vals[name] = value
        return vals

    def _sync_purchase_quality_point(self):
        # Keep exactly one active quality point per flagged template so
        # Odoo's standard confirmation hook creates the pending checks;
        # the warehouse user still decides which lines are *sent* to
        # quality via the row-level "KK'ya Gönder" flag.
        Point = self.env['quality.point'].with_context(active_test=False)
        incoming = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming')])
        test_type = self.env['quality.point.test_type'].search(
            [('technical_name', '=', 'passfail')], limit=1)
        team = self.env['quality.alert.team'].search([], limit=1)
        fail_locs = self.env['stock.location'].search(
            [('is_failure_location', '=', True),
             ('usage', '=', 'internal')])
        template_vals = self._pqn_reference_point_vals()
        # The reference's operation types are authoritative when it
        # lists any — the auto point mirrors exactly those. A reference
        # without types falls back to every incoming operation.
        # Failure locations union instead: the flagged-location set
        # must always stay covered, reference extras (e.g. an
        # unflagged WH/KKD) are added on top.
        ref_types = set(
            template_vals.pop('picking_type_ids', [(6, 0, [])])[0][2])
        ref_fails = set(
            template_vals.pop('failure_location_ids', [(6, 0, [])])[0][2])
        type_ids = ref_types or set(incoming.ids)
        fail_loc_ids = set(fail_locs.ids) | ref_fails
        for tmpl in self:
            point = Point.search(
                [('auto_purchase_tmpl_id', '=', tmpl.id)], limit=1)
            if not tmpl.quality_purchase_ok:
                if point:
                    point.active = False
                continue
            if point:
                write_vals = dict(template_vals)
                write_vals.update({
                    'active': True,
                    'product_ids': [
                        (6, 0, tmpl.product_variant_ids.ids)],
                    'test_type_id': (
                        template_vals.get('test_type_id')
                        or point.test_type_id.id or test_type.id),
                    'team_id': (
                        template_vals.get('team_id')
                        or point.team_id.id or team.id),
                    'measure_on': 'move_line',
                })
                point.write(write_vals)
                # Mirror the reference's operation types exactly —
                # the auto point is template-managed, so types it
                # does not list are dropped on re-activation too.
                point.picking_type_ids = [(6, 0, list(type_ids))]
                point.failure_location_ids = [
                    (4, l) for l in
                    fail_loc_ids - set(point.failure_location_ids.ids)]
            else:
                Point.create(dict(template_vals, **{
                    'auto_purchase_tmpl_id': tmpl.id,
                    'product_ids': [
                        (6, 0, tmpl.product_variant_ids.ids)],
                    'test_type_id': template_vals.get(
                        'test_type_id') or test_type.id,
                    'team_id': template_vals.get('team_id') or team.id,
                    'measure_on': 'move_line',
                    'picking_type_ids': [(6, 0, list(type_ids))],
                    'failure_location_ids': [(6, 0, list(fail_loc_ids))],
                    'company_id': tmpl.company_id.id
                    or self.env.company.id,
                }))
