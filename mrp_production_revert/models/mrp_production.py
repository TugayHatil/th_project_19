from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    reverted_by_id = fields.Many2one(
        'mrp.production', string='Geri Alım Emri', readonly=True, copy=False,
        help='Bu emrin geri alınmasıyla oluşturulan yeni üretim emri.')
    reverted_from_id = fields.Many2one(
        'mrp.production', string='Geri Alınan Emir', readonly=True, copy=False,
        help='Bu emrin geri aldığı orijinal üretim emri.')
    reversal_move_ids = fields.One2many(
        'stock.move', 'reverted_production_id', string='Ters Hareketler',
        help='Geri alma sırasında oluşturulan ters stok hareketleri.')
    product_move_count = fields.Integer(compute='_compute_product_move_count')

    @api.depends('move_raw_ids', 'move_finished_ids', 'reversal_move_ids')
    def _compute_product_move_count(self):
        for production in self:
            production.product_move_count = len(
                production.move_raw_ids | production.move_finished_ids | production.reversal_move_ids)

    def action_view_product_moves(self):
        """Ürün Hareketleri smart butonu: normal + ters hareketler birlikte."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Ürün Hareketleri'),
            'res_model': 'stock.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', (
                self.move_raw_ids | self.move_finished_ids | self.reversal_move_ids).ids)],
        }

    def action_revert_production(self):
        for mo in self:
            mo._check_can_revert()
        new_productions = self.env['mrp.production']
        for mo in self:
            mo._create_reversal_moves()
            new_productions |= mo._create_replacement_production()
        if len(new_productions) == 1:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'mrp.production',
                'res_id': new_productions.id,
                'view_mode': 'form',
                'target': 'current',
            }
        return True

    def _check_can_revert(self):
        self.ensure_one()
        if self.state != 'done':
            raise UserError(_('%(name)s: Yalnızca tamamlanmış üretim emirleri geri alınabilir.', name=self.name))
        if self.reverted_by_id:
            raise UserError(_('%(name)s zaten geri alınmış: %(mo)s', name=self.name, mo=self.reverted_by_id.name))
        if not (self.move_finished_ids | self.move_raw_ids).filtered(lambda m: m.state == 'done'):
            raise UserError(_('%(name)s: Geri alınacak tamamlanmış stok hareketi bulunamadı.', name=self.name))
        # Mamulün ters kaydı stoğu eksiye düşürmemeli: üretilen adedin
        # hedef lokasyonda (genelde WH/Stock) hâlâ mevcut olması gerekir.
        Quant = self.env['stock.quant']
        missing = []
        for move in self.move_finished_ids.filtered(
                lambda m: m.state == 'done' and m.location_dest_id.usage == 'internal'):
            if move.move_line_ids:
                for line in move.move_line_ids:
                    available = Quant._get_available_quantity(
                        move.product_id, move.location_dest_id, lot_id=line.lot_id)
                    if available < line.quantity:
                        missing.append(_(
                            '%(product)s: gereken %(qty)s, stokta %(avail)s',
                            product=move.product_id.display_name, qty=line.quantity, avail=available))
            else:
                available = Quant._get_available_quantity(move.product_id, move.location_dest_id)
                if available < move.quantity:
                    missing.append(_(
                        '%(product)s: gereken %(qty)s, stokta %(avail)s',
                        product=move.product_id.display_name, qty=move.quantity, avail=available))
        if missing:
            raise UserError(_(
                '%(name)s: Geri alınacak ürün stokta yetersiz (tüketilmiş veya transfer edilmiş):\n%(lines)s\n'
                'Önce ürünü stoğa iade edin.',
                name=self.name, lines='\n'.join(missing)))

    def _create_reversal_moves(self):
        """Done stok hareketlerinin tersini oluşturur.

        Hareketler emrin move_raw_ids / move_finished_ids'ine BAĞLANMAZ;
        bağlanırlarsa qty_produced hesabına dahil olup üretileni iki katına
        çıkarırlar. Standalone move'lar olarak (origin = emir no) oluşturulur.
        """
        self.ensure_one()
        MoveLine = self.env['stock.move.line']
        for move in (self.move_finished_ids | self.move_raw_ids).filtered(lambda m: m.state == 'done'):
            reversal = move.copy({
                'name': _('%s - Geri Alım') % (move.name or move.product_id.display_name),
                'origin': self.name,
                'reference': self.name,
                'location_id': move.location_dest_id.id,
                'location_dest_id': move.location_id.id,
                'picking_id': False,
                'picking_type_id': False,
                'production_id': False,
                'raw_material_production_id': False,
                'reference_ids': [Command.set(self.reference_ids.ids)],
                'reverted_production_id': self.id,
                'procure_method': 'make_to_stock',
                'state': 'draft',
            })
            if reversal.move_line_ids:
                reversal.move_line_ids.write({
                    'location_id': move.location_dest_id.id,
                    'location_dest_id': move.location_id.id,
                })
            elif move.move_line_ids:
                MoveLine.create([{
                    'move_id': reversal.id,
                    'product_id': move.product_id.id,
                    'product_uom_id': move.product_uom.id,
                    'lot_id': line.lot_id.id,
                    'quantity': line.quantity,
                    'location_id': move.location_dest_id.id,
                    'location_dest_id': move.location_id.id,
                } for line in move.move_line_ids])
            else:
                reversal.quantity = move.quantity
            # picking_type_id=False verildiği için _action_confirm hareketi
            # otomatik bir picking'e bağlamaz; 'reference' emir adını korur
            # (aksi halde yeni picking'in sıra no'su -WH/MO/00xxx- basılırdı)
            reversal._action_confirm(merge=False)
            reversal.picked = True
            reversal._action_done()
            reversal.reference = self.name

    def _create_replacement_production(self):
        """Geri alınan miktarı açık emre ekler; yoksa yeni emir açar.

        Aynı üretim grubunda açık (draft/confirmed/progress/to_close) bir
        backorder varsa geri alınan adet onun miktarına eklenir
        (örn. 70'lik ön teslimat -> 100). Yoksa orijinal adın "-NNN"
        backorder suffix'iyle yeni emir açılır (WH/MO/00212 ->
        WH/MO/00212-001). Orijinal emir aynı grupta 'cancel' durumuna
        çekilir; computed 'state' bu değeri korur.
        """
        self.ensure_one()
        group = self.production_group_id
        qty_to_redo = self.qty_produced or self.product_qty

        open_mo = self.env['mrp.production']
        if group:
            open_mo = group.production_ids.filtered(
                lambda p: p != self and p.state in ('draft', 'confirmed', 'progress', 'to_close')
            ).sorted(key='backorder_sequence')[:1]

        if open_mo:
            new_mo = open_mo
            new_mo.product_qty += qty_to_redo
            new_mo.action_assign()
            body_orig = _(
                'Üretim geri alındı: stok hareketleri ters kayıtlarla dengelendi ve '
                '%(qty)s adet açık emir %(name)s üzerine eklendi.',
                qty=qty_to_redo, name=new_mo.name)
            body_new = _(
                '%(name)s emrinin geri alınan %(qty)s adedi bu emre eklendi.',
                name=self.name, qty=qty_to_redo)
        else:
            next_seq = (max(group.production_ids.mapped('backorder_sequence'), default=0) + 1) if group else 1
            vals = self._get_backorder_mo_vals()
            # move alanları None geçilirse stored compute tetiklenmez ve emir
            # hareketsiz kalır; vals'tan çıkarınca BoM'dan yeniden üretilir
            vals.pop('move_raw_ids', None)
            vals.pop('move_finished_ids', None)
            vals.update({
                'production_group_id': group.id if group else False,
                'product_qty': qty_to_redo,
                'origin': _('%s (Geri Alım)') % self.name,
                'name': self._get_name_backorder(self.name, next_seq),
                'backorder_sequence': next_seq,
            })
            new_mo = self.env['mrp.production'].sudo().create(self.copy_data(default=vals)[0])
            if new_mo.state == 'draft':
                new_mo.action_confirm()
            (new_mo.move_raw_ids | new_mo.move_finished_ids).filtered(
                lambda m: m.state == 'draft')._action_confirm()
            new_mo.action_assign()
            body_orig = _(
                'Üretim geri alındı: stok hareketleri ters kayıtlarla dengelendi ve '
                'yerine %(name)s açıldı.', name=new_mo.name)
            body_new = _(
                '%(name)s emrinin geri alınmasıyla oluşturuldu.', name=self.name)

        self.reverted_by_id = new_mo
        new_mo.reverted_from_id = self
        self.write({'state': 'cancel'})
        self._close_cogi_records_on_revert()

        self.message_post(body=body_orig)
        new_mo.message_post(body=body_new)
        return new_mo

    def _close_cogi_records_on_revert(self):
        """Geri alınan emrin açık COGI kayıtlarını 'üretim iptali' nedeniyle kapatır.

        Bileşenler fiziksel olarak tüketilmediyse geri alma onları COGI'den
        düşürmez; kayıtlar silinemez olduğu için düzeltmeden kapatılır.
        """
        self.ensure_one()
        for cogi in self.cogi_ids.filtered(
                lambda c: c.state in ('open', 'reprocessing')
                and c.product_id and c.location_id):
            cogi._close_without_correction(
                'mo_cancel',
                _('%(name)s emri geri alındı; kayıt otomatik kapatıldı.',
                  name=self.name))
