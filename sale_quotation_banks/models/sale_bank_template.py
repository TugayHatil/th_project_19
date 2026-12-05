# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class SaleBankTemplate(models.Model):
    _name = 'sale.bank.template'
    _description = 'Quotation Bank Template'
    _order = 'name, id'

    name = fields.Char('Template Name', required=True)
    active = fields.Boolean('Active', default=True)
    is_default = fields.Boolean(
        'Default',
        help='When checked, automatically applied to new sales quotations. '
             'Only one template can be default at a time.')
    line_ids = fields.One2many(
        'sale.bank.template.line', 'template_id', 'Bank Accounts',
        copy=True)

    @api.constrains('is_default')
    def _check_single_default(self):
        defaults = self.search([('is_default', '=', True)])
        if len(defaults) > 1:
            raise ValidationError(_(
                'Only one template can be default at a time. '
                'Current default template: %s') % defaults[0].name)

    @api.onchange('is_default')
    def _onchange_is_default(self):
        if self.is_default:
            other = self.search([
                ('is_default', '=', True),
                ('id', '!=', self._origin.id),
            ], limit=1)
            if other:
                return {'warning': {
                    'title': _('Default Template'),
                    'message': _(
                        '"%s" is already marked as default. '
                        'You cannot save this template as default; '
                        'first uncheck the other template.') % other.name,
                }}


class SaleBankTemplateLine(models.Model):
    _name = 'sale.bank.template.line'
    _description = 'Quotation Bank Template Line'
    _order = 'sequence, id'

    sequence = fields.Integer('Sequence', default=10)
    template_id = fields.Many2one(
        'sale.bank.template', 'Template', required=True, ondelete='cascade')
    bank_name = fields.Char('Bank Name', required=True)
    branch = fields.Char('Branch')
    account_name = fields.Char('Account Name')
    iban = fields.Char('IBAN')
    swift_code = fields.Char('SWIFT Code')

    def _prepare_order_bank_line_vals(self):
        self.ensure_one()
        return {
            'bank_name': self.bank_name,
            'branch': self.branch,
            'account_name': self.account_name,
            'iban': self.iban,
            'swift_code': self.swift_code,
            'show_on_report': True,
        }
