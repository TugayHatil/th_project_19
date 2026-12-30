# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class StockVirman(models.Model):
    _name = 'stock.virman'
    _description = 'Stok Virmanı'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Referans No', required=True, copy=False, readonly=True,
        default=lambda self: _('New'), tracking=True)
    source_product_id = fields.Many2one(
        'product.product', string='Kaynak Ürün', required=True,
        domain=[('type', '=', 'consu'), ('is_storable', '=', True)],
        tracking=True)
    target_product_id = fields.Many2one(
        'product.product', string='Hedef Ürün', required=True,
        domain=[('type', '=', 'consu'), ('is_storable', '=', True)],
        tracking=True)
    source_qty = fields.Float(
        string='Kaynak Miktar', required=True, digits='Product Unit',
        tracking=True)
    target_qty = fields.Float(
        string='Hedef Miktar', required=True, digits='Product Unit',
        tracking=True)
    location_id = fields.Many2one(
        'stock.location', string='Konum', required=True,
        domain=[('usage', '=', 'internal')],
        default=lambda self: self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1).lot_stock_id)
    company_id = fields.Many2one(
        'res.company', string='Şirket', required=True,
        default=lambda self: self.env.company, readonly=True)
    state = fields.Selection(
        [('draft', 'Taslak'), ('done', 'Onaylandı'), ('cancel', 'İptal')],
        string='Durum', default='draft', required=True, tracking=True)
    move_ids = fields.One2many('stock.move', 'virman_id', string='Stok Hareketleri')
    move_count = fields.Integer(compute='_compute_move_count')

    @api.depends('move_ids')
    def _compute_move_count(self):
        for rec in self:
            rec.move_count = len(rec.move_ids)

    @api.constrains('source_product_id', 'target_product_id')
    def _check_products_different(self):
        for rec in self:
            if rec.source_product_id and rec.source_product_id == rec.target_product_id:
                raise UserError(_('Kaynak ve hedef ürün aynı olamaz.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('stock.virman') or _('New')
        return super().create(vals_list)

    def _get_inventory_location(self):
        return self.env['stock.location'].search([
            ('usage', '=', 'inventory'),
            ('company_id', 'in', [self.company_id.id, False]),
        ], limit=1)

    def action_approve(self):
        self.ensure_one()
        if not self.env.user.has_group('stock_virman.group_virman_onay') \
                and not self.env.user.group_ids.filtered(
                    lambda g: g.name == 'Luna | Stok | Sayım Onayı'):
            raise UserError(_('Virmanı yalnızca "Luna | Stok | Sayım Onayı" grubu onaylayabilir.'))
        if self.state != 'draft':
            raise UserError(_('Yalnızca taslak virman onaylanabilir.'))
        if self.source_qty <= 0 or self.target_qty <= 0:
            raise UserError(_('Miktarlar sıfırdan büyük olmalıdır.'))
        available = sum(
            q.quantity - q.reserved_quantity
            for q in self.env['stock.quant'].sudo().search([
                ('product_id', '=', self.source_product_id.id),
                ('location_id', '=', self.location_id.id),
            ])
        )
        if self.source_qty > available:
            raise UserError(_(
                '%(prod)s için %(loc)s konumunda %(avail).2f adet kullanılabilir '
                'stok var; rezervli miktar virmanlanamaz. Girilen: %(qty).2f'
            ) % {
                'prod': self.source_product_id.display_name,
                'loc': self.location_id.complete_name,
                'avail': available,
                'qty': self.source_qty,
            })
        inv_loc = self._get_inventory_location()
        if not inv_loc:
            raise UserError(_('Envanter (sayım farkı) konumu bulunamadı.'))
        Move = self.env['stock.move'].sudo()
        moves = Move.browse()
        for product, qty, src, dst in [
            (self.source_product_id, self.source_qty, self.location_id, inv_loc),
            (self.target_product_id, self.target_qty, inv_loc, self.location_id),
        ]:
            move = Move.create({
                'name': '%s / %s' % (self.name, product.display_name),
                'product_id': product.id,
                'product_uom': product.uom_id.id,
                'product_uom_qty': qty,
                'location_id': src.id,
                'location_dest_id': dst.id,
                'company_id': self.company_id.id,
                'origin': self.name,
                'virman_id': self.id,
                'is_inventory': True,
            })
            move._action_confirm()
            move.write({'quantity': qty, 'picked': True})
            move._action_done()
            moves |= move
        self.write({'state': 'done'})
        self.message_post(
            body=_('Virman %s tarafından onaylandı. %s çıkış, %s giriş hareketi oluşturuldu.')
                % (self.env.user.name, self.source_product_id.display_name,
                   self.target_product_id.display_name))

    def action_cancel(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_('Yalnızca taslak virman iptal edilebilir.'))
            rec.state = 'cancel'
            rec.message_post(body=_('Virman iptal edildi.'))

    def action_view_moves(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Stok Hareketleri'),
            'res_model': 'stock.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.move_ids.ids)],
            'context': {'create': False},
        }


class StockMove(models.Model):
    _inherit = 'stock.move'

    virman_id = fields.Many2one('stock.virman', string='Stok Virmanı', index=True, copy=False)
