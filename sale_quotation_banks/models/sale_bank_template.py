# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class SaleBankTemplate(models.Model):
    _name = 'sale.bank.template'
    _description = 'Teklif Banka Şablonu'
    _order = 'name, id'

    name = fields.Char('Şablon Adı', required=True)
    active = fields.Boolean('Aktif', default=True)
    is_default = fields.Boolean(
        'Ön Tanımlı',
        help='İşaretliyse yeni satış tekliflerinde otomatik uygulanır. '
             'Aynı anda yalnızca bir şablon ön tanımlı olabilir.')
    line_ids = fields.One2many(
        'sale.bank.template.line', 'template_id', 'Banka Hesapları',
        copy=True)

    @api.constrains('is_default')
    def _check_single_default(self):
        defaults = self.search([('is_default', '=', True)])
        if len(defaults) > 1:
            raise ValidationError(_(
                'Aynı anda yalnızca bir şablon ön tanımlı olabilir. '
                'Mevcut ön tanımlı şablon: %s') % defaults[0].name)

    @api.onchange('is_default')
    def _onchange_is_default(self):
        if self.is_default:
            other = self.search([
                ('is_default', '=', True),
                ('id', '!=', self._origin.id),
            ], limit=1)
            if other:
                return {'warning': {
                    'title': _('Ön Tanımlı Şablon'),
                    'message': _(
                        '"%s" şablonu zaten ön tanımlı olarak işaretli. '
                        'Bu şablonu kaydedemezsiniz; önce diğer şablondaki '
                        'işareti kaldırın.') % other.name,
                }}


class SaleBankTemplateLine(models.Model):
    _name = 'sale.bank.template.line'
    _description = 'Teklif Banka Şablon Satırı'
    _order = 'sequence, id'

    sequence = fields.Integer('Sıra', default=10)
    template_id = fields.Many2one(
        'sale.bank.template', 'Şablon', required=True, ondelete='cascade')
    bank_name = fields.Char('Banka Adı', required=True)
    branch = fields.Char('Şube')
    account_name = fields.Char('Hesap Adı')
    iban = fields.Char('IBAN')
    swift_code = fields.Char('SWIFT Kodu')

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
