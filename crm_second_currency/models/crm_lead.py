# -*- coding: utf-8 -*-

from odoo import api, fields, models


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    currency_id = fields.Many2one(
        'res.currency',
        string='Deal Currency',
        default=lambda self: self.env.company.currency_id,
    )
    planned_revenue_second = fields.Monetary(
        string='Revenue Other Currency',
        currency_field='currency_id',
        tracking=True,
    )
    prorated_revenue_second = fields.Monetary(
        string='Prorated Revenue (Other Currency)',
        currency_field='currency_id',
        compute='_compute_prorated_revenue_second',
        store=True,
    )

    @api.depends('planned_revenue_second', 'probability')
    def _compute_prorated_revenue_second(self):
        for lead in self:
            lead.prorated_revenue_second = round(
                (lead.planned_revenue_second or 0.0) * (lead.probability or 0) / 100.0, 2
            )

    @api.onchange('currency_id', 'planned_revenue_second')
    def _onchange_planned_revenue_second(self):
        """Mirror the amount quoted in the customer's currency into the
        company-currency ``expected_revenue`` so that probability weighting
        and pipeline reporting stay consistent.
        """
        if not self.currency_id:
            return
        company = self.company_id or self.env.company
        rate_date = fields.Date.to_date(self.create_date) or fields.Date.context_today(self)
        self.expected_revenue = self.currency_id._convert(
            self.planned_revenue_second,
            company.currency_id,
            company,
            rate_date,
        )

    @api.model_create_multi
    def create(self, vals_list):
        leads = super().create(vals_list)
        to_sync = self.env['crm.lead']
        for lead, vals in zip(leads, vals_list):
            if 'expected_revenue' not in vals:
                to_sync |= lead
        to_sync._sync_expected_revenue_second()
        return leads

    def write(self, vals):
        res = super().write(vals)
        if 'expected_revenue' not in vals and (
                {'currency_id', 'planned_revenue_second'} & set(vals)):
            self._sync_expected_revenue_second(
                include_zero='planned_revenue_second' in vals)
        return res

    def _sync_expected_revenue_second(self, include_zero=False):
        """onchange form disindaki yazmalarda da (RPC, import, kod)
        expected_revenue yansimasini uygular."""
        for lead in self:
            if not lead.currency_id or (
                    not include_zero and not lead.planned_revenue_second):
                continue
            company = lead.company_id or self.env.company
            rate_date = fields.Date.to_date(lead.create_date) or fields.Date.context_today(self)
            value = lead.currency_id._convert(
                lead.planned_revenue_second,
                company.currency_id,
                company,
                rate_date,
            )
            if lead.expected_revenue != value:
                lead.expected_revenue = value
