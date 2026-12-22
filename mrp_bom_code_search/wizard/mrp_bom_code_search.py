# -*- coding: utf-8 -*-
import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command


class MrpBomCodeSearch(models.TransientModel):
    _name = 'mrp.bom.code.search'
    _description = 'Reçete Toplu Kod Arama'

    input_text = fields.Text(
        string='Ürün Kodları',
        help="Excel'den kopyalanan ürün kodlarını yapıştırın. "
             "Her satıra bir kod; virgül veya noktalı virgül de kullanılabilir.")
    line_ids = fields.One2many(
        'mrp.bom.code.search.line', 'wizard_id', string='Sonuçlar')
    summary = fields.Char(string='Özet', readonly=True)
    has_lines = fields.Boolean(
        compute='_compute_has_lines', compute_sudo=True)

    @api.depends('line_ids')
    def _compute_has_lines(self):
        for wizard in self:
            wizard.has_lines = bool(wizard.line_ids)

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------
    def _parse_codes(self):
        tokens = re.split(r'[\s,;\t\r\n]+', self.input_text or '')
        return list(dict.fromkeys(t.strip() for t in tokens if t.strip()))

    def action_parse(self):
        self.ensure_one()
        codes = self._parse_codes()
        if not codes:
            raise UserError(_('Lütfen en az bir ürün kodu yapıştırın.'))
        Product = self.env['product.product'].sudo()
        Bom = self.env['mrp.bom'].sudo()
        vals = []
        for code in codes:
            products = Product.search([('default_code', '=', code)])
            bom_count = 0
            if products:
                bom_count = Bom.search_count(
                    [('product_tmpl_id', 'in',
                      products.product_tmpl_id.ids)])
            if not products:
                state = 'notfound'
                message = _('Ürün kodu bulunamadı.')
            elif not bom_count:
                state = 'nobom'
                message = _('Reçete bulunamadı.')
            else:
                state = 'ok'
                message = ''
            vals.append({
                'code': code,
                'product_id': products[:1].id,
                'bom_count': bom_count,
                'state': state,
                'message': message,
            })
        self.line_ids = [Command.clear()] + [
            Command.create(v) for v in vals]
        ok = sum(1 for v in vals if v['state'] == 'ok')
        nobom = sum(1 for v in vals if v['state'] == 'nobom')
        notfound = sum(1 for v in vals if v['state'] == 'notfound')
        self.summary = _(
            '%(ok)d kod reçeteyle eşleşti, %(nobom)d kodun reçetesi yok, '
            '%(notfound)d kod bulunamadı.',
            ok=ok, nobom=nobom, notfound=notfound)
        return self._reopen()

    # ------------------------------------------------------------------
    # Apply
    # ------------------------------------------------------------------
    def action_apply(self):
        self.ensure_one()
        codes = self.line_ids.filtered(
            lambda l: l.state == 'ok').mapped('code')
        if not codes:
            raise UserError(_('Listelenecek reçetesi olan kod yok.'))
        return {
            'name': _('Reçeteler (%(count)d kod)', count=len(codes)),
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.bom',
            'view_mode': 'list,form',
            'views': [(False, 'list'), (False, 'form')],
            'domain': [
                '|',
                ('product_tmpl_id.default_code', 'in', codes),
                ('product_id.default_code', 'in', codes),
            ],
            'target': 'main',
        }

    def _reopen(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }


class MrpBomCodeSearchLine(models.TransientModel):
    _name = 'mrp.bom.code.search.line'
    _description = 'Kod Arama Satırı'

    wizard_id = fields.Many2one(
        'mrp.bom.code.search', required=True, ondelete='cascade')
    code = fields.Char(string='Kod')
    product_id = fields.Many2one('product.product', string='Ürün')
    bom_count = fields.Integer(string='Reçete Sayısı')
    state = fields.Selection(
        [('ok', 'Eşleşti'), ('nobom', 'Reçetesiz'),
         ('notfound', 'Bulunamadı')], string='Durum')
    message = fields.Char(string='Mesaj')
