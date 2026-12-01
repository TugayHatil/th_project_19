# -*- coding: utf-8 -*-
import logging

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.modules.module import get_manifest

_logger = logging.getLogger(__name__)

_GHOST_MODULES = (
    'helpdesk_8d', 'mrp_component_alternative', 'product_multi_manufacturer',
    'purchase_cancel_reason', 'purchase_dynamic_approval',
    'purchase_order_revision', 'purchase_request_line_paste',
    'purchase_request_view_custom', 'purchase_tolerance',
    'supplier_document_expiry',
)
_GHOST_TABLES = (
    'luna_hardware_version', 'luna_helpdesk_definition',
    'luna_noticed_location', 'luna_software_version', 'manufacturer_code',
    'mrp_alternative_selector', 'mrp_alternative_selector_line',
    'mrp_alternative_selector_move', 'mrp_bom_line_alternative',
    'product_manufacturer', 'purchase_approval_tier',
    'purchase_order_approval_history', 'purchase_order_cancel_reason',
    'purchase_order_cancel_wizard', 'purchase_order_reject_reason',
    'purchase_order_reject_wizard', 'purchase_request_line_paste_wizard',
    'purchase_request_line_paste_wizard_line', 'purchase_tolerance_request',
    'purchase_tolerance_request_wizard',
    'purchase_tolerance_request_wizard_line',
    'supplier_document', 'supplier_document_type',
)


def _cleanup_ghost_addons(env):
    """Remove leftovers of addons that were deleted from the repo.

    Staging databases restored from older copies still mark those addons as
    installed; their orphan views/records break the UI at runtime.
    """
    cr = env.cr
    cr.execute(
        "SELECT name FROM ir_module_module"
        " WHERE name IN %s AND state = 'installed'", (_GHOST_MODULES,))
    # only purge addons whose code is actually missing from the addons path
    present = tuple(
        name for name, in cr.fetchall() if not get_manifest(name))
    if not present:
        return
    for table in _GHOST_TABLES:
        try:
            with cr.savepoint():
                cr.execute('DROP TABLE IF EXISTS "%s" CASCADE' % table)
        except Exception:
            pass
    cr.execute(
        "SELECT model, res_id FROM ir_model_data WHERE module IN %s",
        (present,))
    for model, res_id in cr.fetchall():
        if model in env.registry:
            try:
                with cr.savepoint():
                    env[model].browse(res_id).unlink()
            except Exception:
                pass
    cr.execute(
        "DELETE FROM ir_model_data WHERE module IN %s", (present,))
    cr.execute(
        "UPDATE ir_module_module SET state = 'uninstalled'"
        " WHERE name IN %s", (present,))
    _logger.info('Ghost addon leftovers cleaned: %s', ', '.join(present))


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    def _register_hook(self):
        try:
            _cleanup_ghost_addons(self.env)
        except Exception:
            _logger.exception('Ghost addon cleanup failed')
        return super()._register_hook()

    old_default_code = fields.Char(string='Eski Malzeme No')
    sub_type_id = fields.Many2one(
        'product.sub.type', string='Alt Ürün Türü',
        index=True, ondelete='restrict')
    material_group_id = fields.Many2one(
        'product.material.group', string='Mal Grubu',
        index=True, ondelete='restrict')
    external_material_group_id = fields.Many2one(
        'product.external.material.group', string='Harici Mal Grubu',
        index=True, ondelete='restrict')
    validity_start_date = fields.Date(string='Geçerlilik Başlangıç')
    mip_no = fields.Many2one(
        'mip.definition', string='MİP No', index=True, ondelete='restrict')
    mip_responsible = fields.Char(
        string='MİP Sorumlusu',
        related='mip_no.responsible', store=True, readonly=True)
    production_supervisor_no = fields.Many2one(
        'production.supervisor', string='Üretim Sorumlusu No',
        index=True, ondelete='restrict')
    production_supervisor = fields.Char(
        string='Üretim Sorumlusu',
        related='production_supervisor_no.responsible',
        store=True, readonly=True)
    production_storage_location = fields.Many2one(
        'stock.location', string='Üretim Depo Yeri',
        domain="[('usage', '=', 'internal')]", index=True, ondelete='restrict')
    external_procurement_storage_location = fields.Many2one(
        'stock.location', string='Dışarıdan Tedarik Depo Yeri',
        domain="[('usage', '=', 'internal')]", index=True, ondelete='restrict')
    quality_inspection_production = fields.Boolean(
        string='Üretim KK', default=False)
    quality_inspection_purchase = fields.Boolean(
        string='Satınalma KK', default=False)
    purchase_order_qty_rounding = fields.Float(string='Satınalma Katları')
    purchase_group = fields.Selection(
        [('direct', 'Direkt'), ('indirect', 'Endirekt')],
        string='Satınalma Grubu')
    moq = fields.Float(string='MOQ')
    spq = fields.Float(string='SPQ')
    leadtime = fields.Integer(string='Leadtime')
    safety_stock = fields.Float(string='Emniyet Stoğu')
    purchase_load_group_id = fields.Many2one(
        'stock.location', string='Satınalma Yük Grubu',
        domain="[('usage', '=', 'internal')]", index=True, ondelete='restrict')
    sale_load_group_id = fields.Many2one(
        'stock.location', string='Satış Yük Grubu',
        domain="[('usage', '=', 'internal')]", index=True, ondelete='restrict')
    foreign_trade_group = fields.Selection(
        [('import', 'İthalat'), ('export', 'İhracat')],
        string='Dış Ticaret Grubu')

    @api.constrains('moq', 'spq', 'leadtime', 'safety_stock')
    def _check_planning_values(self):
        for product in self:
            if (product.moq < 0 or product.spq < 0
                    or product.leadtime < 0 or product.safety_stock < 0):
                raise ValidationError(_('Planlama değerleri negatif olamaz.'))

    @api.constrains('purchase_order_qty_rounding')
    def _check_purchase_order_qty_rounding(self):
        for product in self:
            if product.purchase_order_qty_rounding < 0:
                raise ValidationError(_('Satınalma katları negatif olamaz.'))
