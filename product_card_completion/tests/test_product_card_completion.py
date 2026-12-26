# -*- coding: utf-8 -*-
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestProductCardCompletion(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.group_a = cls.env['res.groups'].create(
            {'name': 'PCC Group A'})
        cls.group_b = cls.env['res.groups'].create(
            {'name': 'PCC Group B'})

        cls.user_a = cls.env['res.users'].create({
            'name': 'PCC User A',
            'login': 'pcc_user_a',
            'group_ids': [
                (4, cls.env.ref('base.group_user').id),
                (4, cls.env.ref('stock.group_stock_user').id),
                (4, cls.group_a.id),
            ],
        })
        cls.user_b = cls.env['res.users'].create({
            'name': 'PCC User B',
            'login': 'pcc_user_b',
            'group_ids': [
                (4, cls.env.ref('base.group_user').id),
                (4, cls.env.ref('stock.group_stock_user').id),
                (4, cls.group_b.id),
            ],
        })

        cls.field_weight = cls.env['ir.model.fields'].search([
            ('model', '=', 'product.template'), ('name', '=', 'weight')])
        cls.field_volume = cls.env['ir.model.fields'].search([
            ('model', '=', 'product.template'), ('name', '=', 'volume')])
        cls.field_sale_ok = cls.env['ir.model.fields'].search([
            ('model', '=', 'product.template'), ('name', '=', 'sale_ok')])
        cls.field_barcode = cls.env['ir.model.fields'].search([
            ('model', '=', 'product.product'), ('name', '=', 'barcode')])

        cls.definition_a = cls.env['product.field.authorization'].create({
            'group_id': cls.group_a.id,
            'field_ids': [(6, 0, [cls.field_weight.id,
                                  cls.field_volume.id])],
        })
        cls.definition_b = cls.env['product.field.authorization'].create({
            'group_id': cls.group_b.id,
            'field_ids': [(6, 0, [cls.field_barcode.id])],
        })

        cls.product = cls.env['product.template'].create({
            'name': 'PCC Test Product',
            'type': 'consu',
        })
        cls.variant = cls.product.product_variant_id

        cls.partner = cls.env['res.partner'].create({'name': 'PCC Partner'})

    # ------------------------------------------------------ config rules --

    def test_01_duplicate_field_assignment_blocked(self):
        with self.assertRaises(ValidationError):
            self.env['product.field.authorization'].create({
                'group_id': self.group_b.id,
                'field_ids': [(6, 0, [self.field_weight.id])],
            })

    def test_02_multiple_fields_per_group(self):
        self.assertEqual(len(self.definition_a.field_ids), 2)
        self.assertEqual(len(self.definition_b.field_ids), 1)

    # ------------------------------------------------------- write guard --

    def test_10_unauthorized_write_blocked(self):
        # user_b is not in group A -> cannot write weight/volume
        with self.assertRaises(AccessError):
            self.product.with_user(self.user_b).write({'weight': 3})
        # user_a is not in group B -> cannot write barcode
        with self.assertRaises(AccessError):
            self.variant.with_user(self.user_a).write({'barcode': 'X'})

    def test_11_authorized_write_allowed(self):
        self.product.with_user(self.user_a).write({'weight': 1.5})
        self.assertEqual(self.product.weight, 1.5)
        self.variant.with_user(self.user_b).write({'barcode': 'B-1'})
        self.assertEqual(self.variant.barcode, 'B-1')

    def test_12_unmanaged_field_free(self):
        self.product.with_user(self.user_a).write({'description': 'free'})
        self.product.with_user(self.user_a).write({'name': 'Renamed'})

    def test_14_authorized_create_allowed(self):
        tmpl = self.env['product.template'].with_user(self.user_a).create({
            'name': 'PCC Created', 'type': 'consu', 'weight': 2.0})
        self.assertEqual(tmpl.weight, 2.0)

    def test_15_unauthorized_create_blocked(self):
        with self.assertRaises(AccessError):
            self.env['product.template'].with_user(self.user_b).create({
                'name': 'PCC Blocked', 'type': 'consu', 'weight': 2.0})

    # ------------------------------------------------------- completion ---

    def test_20_initial_not_started(self):
        self.assertEqual(self.product.auth_status, 'not_started')
        self.assertEqual(self.product.auth_done_count, 0)
        self.assertEqual(self.product.auth_total_count, 3)
        self.assertEqual(self.product.auth_completion, 0.0)
        self.assertFalse(self.product.auth_is_complete)

    def test_21_partial_in_progress(self):
        self.product.write({'weight': 1.0})
        self.assertEqual(self.product.auth_status, 'in_progress')
        self.assertEqual(self.product.auth_done_count, 1)
        self.assertAlmostEqual(self.product.auth_completion, 33.33,
                               places=1)
        self.assertIn('Volume', self.product.auth_missing_fields)
        self.assertIn('Barcode', self.product.auth_missing_fields)
        self.assertEqual(
            self.product.auth_missing_group_ids,
            self.group_a | self.group_b)

    def test_22_boolean_false_is_filled(self):
        # a managed boolean must never count as empty, whatever its value
        self.env['product.field.authorization'].create({
            'group_id': self.group_b.id,
            'field_ids': [(6, 0, [self.field_sale_ok.id])],
        })
        self.product.write({'sale_ok': False})
        self.assertFalse(self.product.sale_ok)
        self.assertNotIn('Can be Sold', self.product.auth_missing_fields)
        self.assertFalse(self.product.auth_is_complete)

    def test_23_full_completion_and_reopen(self):
        self.product.write({'weight': 1.0, 'volume': 2.0})
        self.variant.write({'barcode': 'PCC-123'})
        self.assertEqual(self.product.auth_status, 'done')
        self.assertTrue(self.product.auth_is_complete)
        self.assertEqual(self.product.auth_completion, 100.0)
        # clearing a required field re-closes the card
        self.product.write({'volume': 0.0})
        self.assertEqual(self.product.auth_status, 'in_progress')
        self.assertFalse(self.product.auth_is_complete)

    def test_24_variant_level_field_on_template_card(self):
        # barcode is a product.product field: the template card counts
        # it through its variant
        self.product.write({'weight': 1.0, 'volume': 2.0})
        self.assertFalse(self.product.auth_is_complete)
        self.assertIn('Barcode', self.product.auth_missing_fields)
        self.variant.write({'barcode': 'PCC-1'})
        self.assertTrue(self.product.auth_is_complete)

    def test_25_search_status_and_group(self):
        products = self.env['product.template'].search(
            [('auth_status', '=', 'not_started')])
        self.assertIn(self.product, products)
        products = self.env['product.template'].search(
            [('auth_missing_group_ids', '=', self.group_a.id)])
        self.assertIn(self.product, products)
        incomplete = self.env['product.template'].search(
            [('auth_is_complete', '=', False)])
        self.assertIn(self.product, incomplete)
        complete = self.env['product.template'].search(
            [('auth_is_complete', '=', True)])
        self.assertNotIn(self.product, complete)

    def test_26_group_status_lines(self):
        lines = self.product.auth_group_line_ids
        names = set(lines.group_id.mapped('name'))
        self.assertIn('PCC Group A', names)
        self.assertIn('PCC Group B', names)
        self.assertIn('not_started', set(lines.mapped('status')))

    # -------------------------------------------------------- operations --

    def _fill_card(self):
        self.product.write({'weight': 1.0, 'volume': 2.0})
        self.variant.write({'barcode': 'PCC-OK'})

    def test_30_sale_line_blocked_then_confirmed(self):
        with self.assertRaises(UserError) as ctx:
            self.env['sale.order'].create({
                'partner_id': self.partner.id,
                'order_line': [(0, 0, {
                    'product_id': self.variant.id,
                    'product_uom_qty': 1,
                })],
            })
        self.assertIn('PCC Test Product', str(ctx.exception))
        # completing the card unblocks line creation and confirm
        self._fill_card()
        so = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.variant.id,
                'product_uom_qty': 1,
            })],
        })
        so.action_confirm()
        self.assertIn(so.state, ('sale', 'sent'))

    def test_30b_existing_line_reblocked_on_product_change(self):
        # if a line's product is switched to an incomplete one -> blocked
        other = self.env['product.template'].create(
            {'name': 'PCC Complete', 'type': 'consu', 'weight': 1.0,
             'volume': 1.0})
        other.product_variant_id.write({'barcode': 'C1'})
        so = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': other.product_variant_id.id,
                'product_uom_qty': 1,
            })],
        })
        with self.assertRaises(UserError):
            so.order_line.write({'product_id': self.variant.id})

    def test_30c_existing_line_blocked_at_confirm_after_reopen(self):
        # card re-opened after line was added -> confirm still blocks
        self._fill_card()
        so = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.variant.id,
                'product_uom_qty': 1,
            })],
        })
        self.product.write({'volume': 0.0})
        with self.assertRaises(UserError):
            so.action_confirm()

    def test_31_purchase_line_blocked(self):
        with self.assertRaises(UserError):
            self.env['purchase.order'].create({
                'partner_id': self.partner.id,
                'order_line': [(0, 0, {
                    'product_id': self.variant.id,
                    'product_qty': 1,
                    'price_unit': 1,
                })],
            })

    def test_32_move_blocked(self):
        picking_type = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming')], limit=1)
        loc_supplier = self.env.ref('stock.stock_location_suppliers')
        with self.assertRaises(UserError):
            self.env['stock.picking'].create({
                'picking_type_id': picking_type.id,
                'location_id': loc_supplier.id,
                'location_dest_id': picking_type.default_location_dest_id.id,
                'move_ids': [(0, 0, {
                    'name': 'PCC Move',
                    'product_id': self.variant.id,
                    'product_uom_qty': 1,
                    'product_uom': self.variant.uom_id.id,
                    'location_id': loc_supplier.id,
                    'location_dest_id':
                        picking_type.default_location_dest_id.id,
                })],
            })

    def test_32b_existing_picking_blocked_at_validate(self):
        # move created while complete, card re-opened -> validate blocks
        self._fill_card()
        picking_type = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming')], limit=1)
        loc_supplier = self.env.ref('stock.stock_location_suppliers')
        picking = self.env['stock.picking'].create({
            'picking_type_id': picking_type.id,
            'location_id': loc_supplier.id,
            'location_dest_id': picking_type.default_location_dest_id.id,
            'move_ids': [(0, 0, {
                'name': 'PCC Move',
                'product_id': self.variant.id,
                'product_uom_qty': 1,
                'product_uom': self.variant.uom_id.id,
                'location_id': loc_supplier.id,
                'location_dest_id':
                    picking_type.default_location_dest_id.id,
            })],
        })
        picking.action_confirm()
        self.product.write({'volume': 0.0})
        with self.assertRaises(UserError):
            picking.button_validate()

    def test_33_multiple_products_listed(self):
        other = self.env['product.template'].create(
            {'name': 'PCC Other', 'type': 'consu'})
        with self.assertRaises(UserError) as ctx:
            self.env['sale.order'].create({
                'partner_id': self.partner.id,
                'order_line': [
                    (0, 0, {'product_id': self.variant.id,
                            'product_uom_qty': 1}),
                    (0, 0, {'product_id': other.product_variant_id.id,
                            'product_uom_qty': 1}),
                ],
            })
        msg = str(ctx.exception)
        self.assertIn('PCC Test Product', msg)
        self.assertIn('PCC Other', msg)

    def test_34_production_blocked(self):
        with self.assertRaises(UserError):
            self.env['mrp.production'].create({
                'product_id': self.variant.id,
                'product_qty': 1,
            })

    # ------------------------------------------------- bom card ----------

    def test_40_bom_target_field_constraint(self):
        bom_field = self.env['ir.model.fields'].search(
            [('model', '=', 'mrp.bom'), ('name', '=', 'code')])
        with self.assertRaises(ValidationError):
            self.env['product.field.authorization'].create({
                'group_id': self.group_a.id,
                'card_target': 'product',
                'field_ids': [(6, 0, [bom_field.id])],
            })

    def test_41_bom_completion_and_mo_block(self):
        bom_field = self.env['ir.model.fields'].search(
            [('model', '=', 'mrp.bom'), ('name', '=', 'code')])
        definition = self.env['product.field.authorization'].create({
            'group_id': self.group_b.id,
            'card_target': 'bom',
            'field_ids': [(6, 0, [bom_field.id])],
        })
        product = self.env['product.template'].create({
            'name': 'PCC Bom Product', 'type': 'consu',
            'weight': 1.0, 'volume': 1.0})
        product.product_variant_id.write({'barcode': 'PCC-BOM-P'})
        bom = self.env['mrp.bom'].create({
            'product_tmpl_id': product.id,
            'product_qty': 1,
        })
        self.assertEqual(bom.auth_status, 'not_started')
        self.assertFalse(bom.auth_is_complete)
        self.assertTrue(bom.auth_missing_fields)
        # eksik reçeteyle üretim emri açılamaz
        with self.assertRaises(UserError):
            self.env['mrp.production'].create({
                'product_id': product.product_variant_id.id,
                'product_qty': 1,
                'bom_id': bom.id,
            })
        bom.write({'code': 'PCC-BOM-1'})
        self.assertTrue(bom.auth_is_complete)
        mo = self.env['mrp.production'].create({
            'product_id': product.product_variant_id.id,
            'product_qty': 1,
            'bom_id': bom.id,
        })
        self.assertTrue(mo)
        definition.unlink()

    def test_42_bom_operation_fields(self):
        op_field = self.env['ir.model.fields'].search(
            [('model', '=', 'mrp.bom'), ('name', '=', 'operation_ids')])
        wc_field = self.env['ir.model.fields'].search(
            [('model', '=', 'mrp.routing.workcenter'),
             ('name', '=', 'workcenter_id')])
        definition = self.env['product.field.authorization'].create({
            'group_id': self.group_b.id,
            'card_target': 'bom',
            'field_ids': [(6, 0, [op_field.id, wc_field.id])],
        })
        product = self.env['product.template'].create({
            'name': 'PCC Op Product', 'type': 'consu',
            'weight': 1.0, 'volume': 1.0})
        product.product_variant_id.write({'barcode': 'PCC-OP-P'})
        bom = self.env['mrp.bom'].create({
            'product_tmpl_id': product.id, 'product_qty': 1})
        # operasyon yok -> operation_ids eksik
        missing = bom._card_missing_descriptions()
        self.assertTrue(missing)
        self.assertFalse(bom.auth_is_complete)
        workcenter = self.env['mrp.workcenter'].search([], limit=1)
        bom.write({'operation_ids': [(0, 0, {
            'name': 'PCC Op', 'workcenter_id': workcenter.id})]})
        self.assertTrue(bom.auth_is_complete)
        # operasyonda iş merkezi boşaltılırsa tekrar eksik
        bom.operation_ids[0].write({'workcenter_id': False})
        self.assertFalse(bom.auth_is_complete)
        definition.unlink()
