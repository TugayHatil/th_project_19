# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    delivery_date = fields.Date(
        string='Teslim Tarihi',
        compute='_compute_delivery_date',
        inverse='_inverse_delivery_date',
        store=True,
        readonly=False,
        help='Sipariş tarihine göre istenen teslim tarihi. '
             'Değiştirildiğinde Teslim Süresi (gün) otomatik hesaplanır.',
    )

    def _delivery_base_date(self):
        self.ensure_one()
        base = self.order_id.date_order
        if not base:
            return fields.Date.today()
        # date_order UTC tutulur; gun farki kullanici saat dilimine gore hesaplanir
        return fields.Datetime.context_timestamp(self, base).date()

    @api.depends('order_id.date_order', 'customer_lead')
    def _compute_delivery_date(self):
        for line in self:
            if not line.order_id.date_order:
                line.delivery_date = False
            else:
                line.delivery_date = line._delivery_base_date() + timedelta(
                    days=int(line.customer_lead))

    def _inverse_delivery_date(self):
        for line in self:
            if line.delivery_date:
                line.customer_lead = (
                    line.delivery_date - line._delivery_base_date()).days

    @api.onchange('delivery_date')
    def _onchange_delivery_date(self):
        for line in self:
            if line.delivery_date:
                line.customer_lead = (
                    line.delivery_date - line._delivery_base_date()).days

    @api.onchange('customer_lead')
    def _onchange_customer_lead(self):
        for line in self:
            if line.order_id.date_order:
                line.delivery_date = line._delivery_base_date() + timedelta(
                    days=int(line.customer_lead))

    @api.constrains('delivery_date')
    def _check_delivery_date(self):
        for line in self:
            if (line.delivery_date and line.order_id.date_order
                    and line.delivery_date < line._delivery_base_date()):
                raise ValidationError(_(
                    'Teslim Tarihi, sipariş tarihinden (%s) önce olamaz.',
                    line._delivery_base_date().strftime('%d.%m.%Y'),
                ))
