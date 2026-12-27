# -*- coding: utf-8 -*-
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class PurchaseOrderLineSplitWizard(models.TransientModel):
    _name = 'purchase.order.line.split.wizard'
    _description = 'Sipariş Satırı Parçalama Sihirbazı'

    line_id = fields.Many2one(
        'purchase.order.line', string='Sipariş Satırı',
        required=True, readonly=True)
    order_id = fields.Many2one(
        related='line_id.order_id', string='Sipariş')
    product_id = fields.Many2one(
        related='line_id.product_id', string='Ürün')
    product_uom_id = fields.Many2one(
        related='line_id.product_uom_id', string='Birim')
    total_qty = fields.Float(
        related='line_id.product_qty', string='Toplam Miktar')
    split_line_ids = fields.One2many(
        'purchase.order.line.split.wizard.line', 'wizard_id',
        string='Parçalar')
    remaining_qty = fields.Float(
        compute='_compute_remaining_qty', string='Kalan Miktar',
        digits='Product Unit')

    @api.depends('split_line_ids.product_qty', 'total_qty')
    def _compute_remaining_qty(self):
        for wiz in self:
            wiz.remaining_qty = (wiz.total_qty or 0.0) - sum(
                wiz.split_line_ids.mapped('product_qty'))

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if res.get('line_id'):
            line = self.env['purchase.order.line'].browse(res['line_id'])
            if line.exists():
                res['split_line_ids'] = [(0, 0, {
                    'product_qty': line.product_qty,
                    'date_planned': line.date_planned,
                })]
        return res

    def action_split(self):
        self.ensure_one()
        line = self.line_id
        if not line.exists():
            raise UserError(_('Kaynak satır artık mevcut değil.'))
        if line.state != 'draft':
            raise UserError(_(
                'Satır parçalama yalnızca taslak (Teklif Talebi) '
                'durumundaki siparişlerde kullanılabilir.'))
        if line.display_type:
            raise UserError(_('Bölüm ve not satırları parçalanamaz.'))

        parts = self.split_line_ids
        if len(parts) < 2:
            raise UserError(_(
                'Parçalama için en az iki miktar satırı girmelisiniz.'))
        if any(p.product_qty <= 0 for p in parts):
            raise UserError(_('Her parçanın miktarı sıfırdan büyük olmalıdır.'))
        precision = self.env['decimal.precision'].precision_get(
            'Product Unit')
        if float_compare(
                sum(parts.mapped('product_qty')), self.total_qty,
                precision_digits=precision) != 0:
            raise UserError(_(
                'Parça miktarlarının toplamı (%(parts)s) satır miktarına '
                '(%(total)s) eşit olmalıdır.',
                parts=sum(parts.mapped('product_qty')),
                total=self.total_qty))

        order = line.order_id
        first = parts[0]
        line.write({
            'product_qty': first.product_qty,
            'date_planned': first.date_planned or line.date_planned,
        })
        for part in parts[1:]:
            line.copy(default={
                'order_id': order.id,
                'product_qty': part.product_qty,
                'date_planned': part.date_planned or line.date_planned,
                'sequence': line.sequence + 1,
                'purchase_request_lines': [
                    (6, 0, line.purchase_request_lines.ids)],
            })

        qty_text = ' + '.join(
            '{:g}'.format(p.product_qty) for p in parts)
        order.message_post(body=Markup(_(
            '%(name)s satırı parçalandı: %(qty_text)s',
            name=line.name.splitlines()[0], qty_text=qty_text)))
        return {'type': 'ir.actions.act_window_close'}


class PurchaseOrderLineSplitWizardLine(models.TransientModel):
    _name = 'purchase.order.line.split.wizard.line'
    _description = 'Satır Parçalama Miktarı'
    _order = 'id'

    wizard_id = fields.Many2one(
        'purchase.order.line.split.wizard',
        required=True, ondelete='cascade')
    product_qty = fields.Float(
        string='Miktar', required=True, digits='Product Unit')
    date_planned = fields.Datetime(string='Beklenen Geliş')
