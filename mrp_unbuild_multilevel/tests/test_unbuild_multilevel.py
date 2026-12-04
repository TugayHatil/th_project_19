# -*- coding: utf-8 -*-
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestUnbuildMultiLevel(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids += cls.env.ref('stock.group_stock_multi_locations')
        cls.warehouse = cls.env['stock.warehouse'].search([('company_id', '=', cls.env.company.id)], limit=1)
        cls.stock = cls.warehouse.lot_stock_id
        cls.scrap_location = cls.env['stock.location'].create({
            'name': 'Unbuild Scrap', 'usage': 'inventory', 'company_id': cls.env.company.id,
        })

        def product(name):
            return cls.env['product.product'].create({'name': name, 'type': 'consu', 'is_storable': True})

        cls.watch = product('Kol Saati')
        cls.case = product('Kasa')
        cls.glass = product('Cam')
        cls.mechanism = product('Mekanizma')
        cls.motor = product('Motor')
        cls.gauge = product('Gösterge Grubu')
        cls.hour = product('Akrep')
        cls.minute = product('Yelkovan')
        cls.second = product('Saniye')

        def bom(finished, components, qty=1.0):
            return cls.env['mrp.bom'].create({
                'product_tmpl_id': finished.product_tmpl_id.id,
                'product_qty': qty,
                'type': 'normal',
                'bom_line_ids': [Command.create({'product_id': p.id, 'product_qty': q}) for p, q in components],
            })

        cls.bom_watch = bom(cls.watch, [(cls.case, 1), (cls.glass, 1), (cls.mechanism, 1)])
        cls.bom_mechanism = bom(cls.mechanism, [(cls.motor, 1), (cls.gauge, 1)])
        cls.bom_gauge = bom(cls.gauge, [(cls.hour, 1), (cls.minute, 1), (cls.second, 1)])

    # ------------------------------------------------------------------ helpers

    def _stock_watch(self, qty=20):
        self.env['stock.quant']._update_available_quantity(self.watch, self.stock, qty)

    def _new_unbuild(self, qty=1.0, **kw):
        vals = {
            'product_id': self.watch.id,
            'bom_id': self.bom_watch.id,
            'product_qty': qty,
            'location_id': self.stock.id,
            'location_dest_id': self.stock.id,
            'scrap_location_id': self.scrap_location.id,
        }
        vals.update(kw)
        return self.env['mrp.unbuild'].create(vals)

    def _line(self, unbuild, product, parent=None):
        lines = unbuild.component_line_ids.filtered(lambda l: l.product_id == product)
        if parent is not None:
            lines = lines.filtered(lambda l: l.parent_line_id == parent)
        self.assertEqual(len(lines), 1, "expected exactly one line for %s" % product.name)
        return lines

    def _set(self, line, **vals):
        """Same RPC surface as the form save: write through the unbuild one2many."""
        line.unbuild_id.write({'component_line_ids': [Command.update(line.id, vals)]})

    def _component_moves(self, unbuild):
        # produce_line_ids also holds the consumption of the unbuilt product (standard behaviour)
        return unbuild.produce_line_ids.filtered(lambda m: m.location_dest_id.usage != 'production')

    def _done_moves(self, unbuild):
        moves = self._component_moves(unbuild).filtered(lambda m: m.state == 'done')
        result = {}
        for move in moves:
            result.setdefault((move.product_id, move.location_dest_id), 0.0)
            result[(move.product_id, move.location_dest_id)] += move.quantity
        return result

    def _qty(self, product, location):
        return self.env['stock.quant']._get_available_quantity(product, location)

    # ------------------------------------------------------------------ tests

    def test_00_default_lines(self):
        unbuild = self._new_unbuild()
        lines = unbuild.component_line_ids.sorted('sequence')
        self.assertEqual(lines.product_id, self.case | self.glass | self.mechanism)
        self.assertEqual(set(lines.mapped('level')), {1})
        self.assertEqual(self._line(unbuild, self.mechanism).component_type, 'semi')
        self.assertEqual(self._line(unbuild, self.mechanism).disassembly_action, 'keep')
        self.assertEqual(self._line(unbuild, self.case).component_type, 'raw')
        self.assertEqual(self._line(unbuild, self.case).good_qty, 1.0)
        self.assertEqual(self._line(unbuild, self.case).scrap_qty, 0.0)
        self.assertEqual(unbuild.scrap_location_id, self.scrap_location)

    def test_01_no_disassembly(self):
        self._stock_watch()
        unbuild = self._new_unbuild()
        self.assertFalse(unbuild.component_line_ids.filtered(lambda l: l.product_id in self.motor | self.gauge))
        unbuild.action_unbuild()
        self.assertEqual(unbuild.state, 'done')
        moves = self._done_moves(unbuild)
        self.assertEqual(moves, {
            (self.case, self.stock): 1.0,
            (self.glass, self.stock): 1.0,
            (self.mechanism, self.stock): 1.0,
        })
        consumed = unbuild.produce_line_ids - self._component_moves(unbuild)
        self.assertEqual(consumed.product_id, self.watch)
        self.assertEqual(consumed.state, 'done')
        self.assertEqual(self._qty(self.watch, self.stock), 19.0)

    def test_02_disassemble_mechanism_only(self):
        self._stock_watch()
        unbuild = self._new_unbuild()
        mech = self._line(unbuild, self.mechanism)
        self._set(mech, disassembly_action='disassemble')
        children = mech.child_line_ids
        self.assertEqual(children.product_id, self.motor | self.gauge)
        self.assertEqual(set(children.mapped('level')), {2})
        self.assertEqual(self._line(unbuild, self.gauge).component_type, 'semi')
        self.assertFalse(unbuild.component_line_ids.filtered(lambda l: l.product_id == self.hour))
        unbuild.action_unbuild()
        moves = self._done_moves(unbuild)
        self.assertEqual(moves, {
            (self.case, self.stock): 1.0,
            (self.glass, self.stock): 1.0,
            (self.motor, self.stock): 1.0,
            (self.gauge, self.stock): 1.0,
        })
        self.assertEqual(self._qty(self.mechanism, self.stock), 0.0)

    def test_03_disassemble_all_levels(self):
        self._stock_watch()
        unbuild = self._new_unbuild()
        self._set(self._line(unbuild, self.mechanism), disassembly_action='disassemble')
        self._set(self._line(unbuild, self.gauge), disassembly_action='disassemble')
        self.assertEqual(self._line(unbuild, self.hour).level, 3)
        unbuild.action_unbuild()
        moves = self._done_moves(unbuild)
        self.assertEqual(moves, {
            (self.case, self.stock): 1.0,
            (self.glass, self.stock): 1.0,
            (self.motor, self.stock): 1.0,
            (self.hour, self.stock): 1.0,
            (self.minute, self.stock): 1.0,
            (self.second, self.stock): 1.0,
        })
        self.assertEqual(self._qty(self.mechanism, self.stock), 0.0)
        self.assertEqual(self._qty(self.gauge, self.stock), 0.0)

    def test_04_partial_scrap_of_components(self):
        self._stock_watch()
        unbuild = self._new_unbuild()
        self._set(self._line(unbuild, self.mechanism), disassembly_action='disassemble')
        self._set(self._line(unbuild, self.gauge), disassembly_action='disassemble')
        minute = self._line(unbuild, self.minute)
        self._set(minute, scrap_qty=1.0)
        self.assertEqual(minute.good_qty, 0.0)
        glass = self._line(unbuild, self.glass)
        self._set(glass, scrap_qty=0.25)
        self.assertAlmostEqual(glass.good_qty, 0.75)
        unbuild.action_unbuild()
        moves = self._done_moves(unbuild)
        # recovered first to the destination location, then scrapped out via stock.scrap
        self.assertEqual(moves[(self.minute, self.stock)], 1.0)
        self.assertEqual(moves[(self.minute, self.scrap_location)], 1.0)
        self.assertEqual(self._qty(self.minute, self.stock), 0.0)
        self.assertEqual(moves[(self.hour, self.stock)], 1.0)
        self.assertEqual(moves[(self.second, self.stock)], 1.0)
        self.assertAlmostEqual(moves[(self.glass, self.stock)], 1.0)
        self.assertAlmostEqual(moves[(self.glass, self.scrap_location)], 0.25)
        self.assertAlmostEqual(self._qty(self.glass, self.stock), 0.75)
        # one standard scrap order per scrapped line
        self.assertEqual(len(unbuild.scrap_ids), 2)
        self.assertEqual(unbuild.scrap_count, 2)
        self.assertTrue(all(s.state == 'done' for s in unbuild.scrap_ids))
        scrap_minute = unbuild.scrap_ids.filtered(lambda s: s.product_id == self.minute)
        self.assertEqual(scrap_minute.scrap_qty, 1.0)
        self.assertEqual(scrap_minute.unbuild_id, unbuild)
        self.assertEqual(scrap_minute.scrap_location_id, self.scrap_location)
        self.assertEqual(scrap_minute.location_id, self.stock)
        self.assertEqual(scrap_minute.move_ids.location_dest_id, self.scrap_location)

    def test_05_scrap_semi_finished(self):
        self._stock_watch()
        unbuild = self._new_unbuild()
        mech = self._line(unbuild, self.mechanism)
        self._set(mech, scrap_qty=1.0)  # keep + full scrap: same as scrapping the semi
        self.assertFalse(mech.child_line_ids)
        self.assertEqual(mech.disassembly_action, 'keep')
        self.assertEqual(mech.good_qty, 0.0)
        unbuild.action_unbuild()
        moves = self._done_moves(unbuild)
        self.assertEqual(moves[(self.mechanism, self.stock)], 1.0)
        self.assertEqual(moves[(self.mechanism, self.scrap_location)], 1.0)
        self.assertEqual(self._qty(self.mechanism, self.stock), 0.0)
        self.assertEqual(len(unbuild.scrap_ids), 1)
        self.assertEqual(unbuild.scrap_ids.product_id, self.mechanism)
        self.assertFalse(self._component_moves(unbuild).filtered(lambda m: m.product_id in self.motor | self.gauge))

    def test_06_change_parent_choice_clears_children(self):
        self._stock_watch()
        unbuild = self._new_unbuild()
        mech = self._line(unbuild, self.mechanism)
        self._set(mech, disassembly_action='disassemble')
        self._set(self._line(unbuild, self.gauge), disassembly_action='disassemble')
        self._set(self._line(unbuild, self.minute), scrap_qty=1.0)
        self.assertEqual(len(unbuild.component_line_ids), 8)
        self._set(mech, disassembly_action='keep')
        self.assertEqual(unbuild.component_line_ids.product_id, self.case | self.glass | self.mechanism)
        # re-opening starts from clean defaults
        self._set(mech, disassembly_action='disassemble')
        self.assertEqual(self._line(unbuild, self.gauge).disassembly_action, 'keep')
        self._set(mech, disassembly_action='keep')
        unbuild.action_unbuild()
        self.assertEqual(set(self._component_moves(unbuild).product_id.ids),
                         set((self.case | self.glass | self.mechanism).ids))

    def test_06b_form_onchange(self):
        """The form (onchange) shows / hides the children dynamically."""
        form = Form(self.env['mrp.unbuild'])
        form.product_id = self.watch
        form.bom_id = self.bom_watch
        form.product_qty = 2
        self.assertEqual(len(form.component_line_ids), 3)
        index = [form.component_line_ids.edit(i).product_id for i in range(3)].index(self.mechanism)
        with form.component_line_ids.edit(index) as line:
            line.disassembly_action = 'disassemble'
        self.assertEqual(len(form.component_line_ids), 5)
        products = [form.component_line_ids.edit(i).product_id for i in range(5)]
        self.assertEqual(products[index + 1:index + 3], [self.motor, self.gauge])
        gauge_index = products.index(self.gauge)
        with form.component_line_ids.edit(gauge_index) as line:
            line.disassembly_action = 'disassemble'
        self.assertEqual(len(form.component_line_ids), 8)
        with form.component_line_ids.edit(index) as line:
            line.disassembly_action = 'keep'
        self.assertEqual(len(form.component_line_ids), 3)
        with form.component_line_ids.edit(index) as line:
            line.disassembly_action = 'disassemble'
        unbuild = form.save()
        self.assertEqual(len(unbuild.component_line_ids), 5)
        self.assertEqual(self._line(unbuild, self.motor).product_qty, 2.0)
        self.assertEqual(self._line(unbuild, self.motor).parent_line_id, self._line(unbuild, self.mechanism))

    def test_07_quantity_factors(self):
        self.bom_gauge.bom_line_ids.filtered(lambda l: l.product_id == self.hour).product_qty = 3
        self.bom_mechanism.product_qty = 2  # one BoM produces 2 mechanisms
        self.bom_mechanism.bom_line_ids.filtered(lambda l: l.product_id == self.gauge).product_qty = 4
        self._stock_watch()
        unbuild = self._new_unbuild(qty=10)
        self._set(self._line(unbuild, self.mechanism), disassembly_action='disassemble')
        self._set(self._line(unbuild, self.gauge), disassembly_action='disassemble')
        self.assertEqual(self._line(unbuild, self.mechanism).product_qty, 10)
        self.assertEqual(self._line(unbuild, self.motor).product_qty, 5)    # 10 / 2 * 1
        self.assertEqual(self._line(unbuild, self.gauge).product_qty, 20)   # 10 / 2 * 4
        self.assertEqual(self._line(unbuild, self.hour).product_qty, 60)    # 20 * 3
        self.assertEqual(self._line(unbuild, self.minute).product_qty, 20)
        # changing the header quantity recomputes all the levels
        unbuild.product_qty = 1
        self.assertEqual(self._line(unbuild, self.hour).product_qty, 6)
        unbuild.action_unbuild()
        self.assertEqual(self._done_moves(unbuild)[(self.hour, self.stock)], 6)

    def test_08_no_bom(self):
        no_bom = self.env['product.product'].create({
            'name': 'Mekanizma (reçetesiz)', 'type': 'consu', 'is_storable': True,
            'route_ids': [Command.link(self.env.ref('mrp.route_warehouse0_manufacture').id)],
        })
        bom = self.env['mrp.bom'].create({
            'product_tmpl_id': self.watch.product_tmpl_id.id,
            'sequence': 1,
            'bom_line_ids': [Command.create({'product_id': self.case.id}),
                             Command.create({'product_id': no_bom.id})],
        })
        unbuild = self._new_unbuild(bom_id=bom.id)
        line = self._line(unbuild, no_bom)
        self.assertEqual(line.component_type, 'semi')
        self.assertFalse(line.bom_id)
        with self.assertRaises(UserError):
            self._set(line, disassembly_action='disassemble')
        # through the form: warning + reset
        form = Form(unbuild)
        index = [form.component_line_ids.edit(i).product_id for i in range(2)].index(no_bom)
        with form.component_line_ids.edit(index) as form_line:
            form_line.disassembly_action = 'disassemble'
        self.assertEqual(form.component_line_ids.edit(index).disassembly_action, 'keep')
        self.assertEqual(len(form.component_line_ids), 2)

    def test_09_no_duplicate_moves(self):
        self._stock_watch()
        unbuild = self._new_unbuild(qty=3)
        self._set(self._line(unbuild, self.mechanism), disassembly_action='disassemble')
        self._set(self._line(unbuild, self.gauge), disassembly_action='disassemble')
        self._set(self._line(unbuild, self.second), scrap_qty=1)
        unbuild.action_unbuild()
        moves = self._component_moves(unbuild)
        self.assertFalse(moves.filtered(lambda m: m.product_id in self.mechanism | self.gauge))
        for line in unbuild.component_line_ids.filtered(lambda l: l.disassembly_action != 'disassemble'):
            self.assertEqual(sum(line.move_ids.mapped('quantity')), line.product_qty)
            self.assertTrue(all(m.state == 'done' for m in line.move_ids))
        self.assertEqual(len(moves.filtered(lambda m: m.product_id == self.second)), 2)  # recovered + scrap
        self.assertEqual(len(moves.filtered(lambda m: m.product_id == self.hour)), 1)
        second_moves = moves.filtered(lambda m: m.product_id == self.second)
        self.assertEqual(second_moves.filtered(lambda m: m.scrap_id).quantity, 1)
        self.assertEqual(second_moves.filtered(lambda m: not m.scrap_id).quantity, 3)
        # a done order cannot be validated nor modified again
        with self.assertRaises(UserError):
            unbuild.action_unbuild()
        with self.assertRaises(UserError):
            self._set(self._line(unbuild, self.case), scrap_qty=1)
        with self.assertRaises(UserError):
            self._line(unbuild, self.case).scrap_qty = 1

    def test_10_same_product_in_different_branches(self):
        self.bom_watch.write({'bom_line_ids': [Command.create({'product_id': self.gauge.id, 'product_qty': 1})]})
        self._stock_watch()
        unbuild = self._new_unbuild()
        mech = self._line(unbuild, self.mechanism)
        self._set(mech, disassembly_action='disassemble')
        gauges = unbuild.component_line_ids.filtered(lambda l: l.product_id == self.gauge)
        self.assertEqual(len(gauges), 2)
        self.assertEqual(len(set(gauges.mapped('key'))), 2)
        nested = self._line(unbuild, self.gauge, parent=mech)
        direct = gauges - nested
        self._set(nested, disassembly_action='disassemble')
        self._set(direct, scrap_qty=1.0)
        self.assertEqual(nested.disassembly_action, 'disassemble')
        self.assertEqual(direct.disassembly_action, 'keep')
        self.assertEqual(direct.scrap_qty, 1.0)
        self.assertEqual(self._line(unbuild, self.hour).parent_line_id, nested)
        unbuild.action_unbuild()
        moves = self._done_moves(unbuild)
        self.assertEqual(moves[(self.gauge, self.stock)], 1.0)
        self.assertEqual(moves[(self.gauge, self.scrap_location)], 1.0)
        self.assertEqual(self._qty(self.gauge, self.stock), 0.0)
        self.assertEqual(moves[(self.hour, self.stock)], 1.0)
        self.assertEqual(len(unbuild.scrap_ids), 1)

    def test_11_circular_bom(self):
        # Odoo refuses cyclic BoMs on save; simulate legacy / imported data at SQL level.
        motor_bom = self.env['mrp.bom'].create({
            'product_tmpl_id': self.motor.product_tmpl_id.id,
            'bom_line_ids': [Command.create({'product_id': self.case.id})],
        })
        self.env.cr.execute("UPDATE mrp_bom_line SET product_id = %s WHERE id = %s",
                            (self.mechanism.id, motor_bom.bom_line_ids.id))
        self.env.invalidate_all()
        unbuild = self._new_unbuild()
        self._set(self._line(unbuild, self.mechanism), disassembly_action='disassemble')
        motor = self._line(unbuild, self.motor)
        self.assertEqual(motor.component_type, 'semi')
        with self.assertRaises(UserError):
            self._set(motor, disassembly_action='disassemble')

    def test_12_scrap_validations(self):
        unbuild = self._new_unbuild()
        case = self._line(unbuild, self.case)
        with self.assertRaises(ValidationError):
            self._set(case, scrap_qty=-1)
        with self.assertRaises(ValidationError):
            self._set(case, scrap_qty=2)
        with self.assertRaises(ValidationError):
            self._set(case, disassembly_action='disassemble')

    def test_13_from_manufacturing_order(self):
        for product in self.case | self.glass | self.mechanism:
            self.env['stock.quant']._update_available_quantity(product, self.stock, 5)
        mo_form = Form(self.env['mrp.production'])
        mo_form.product_id = self.watch
        mo_form.bom_id = self.bom_watch
        mo_form.product_qty = 2
        mo = mo_form.save()
        mo.action_confirm()
        mo.action_assign()
        mo.qty_producing = 2
        mo.move_raw_ids.picked = True
        mo.button_mark_done()
        self.assertEqual(mo.state, 'done')
        unbuild = self.env['mrp.unbuild'].create({
            'mo_id': mo.id, 'product_qty': 1,
            'location_id': self.stock.id, 'location_dest_id': self.stock.id,
            'scrap_location_id': self.scrap_location.id,
        })
        self.assertEqual(unbuild.component_line_ids.product_id, self.case | self.glass | self.mechanism)
        self.assertTrue(all(unbuild.component_line_ids.mapped('origin_move_id')))
        self._set(self._line(unbuild, self.mechanism), disassembly_action='disassemble')
        self._set(self._line(unbuild, self.case), scrap_qty=1)
        unbuild.action_unbuild()
        moves = self._done_moves(unbuild)
        self.assertEqual(moves, {
            (self.case, self.stock): 1.0,
            (self.case, self.scrap_location): 1.0,
            (self.glass, self.stock): 1.0,
            (self.motor, self.stock): 1.0,
            (self.gauge, self.stock): 1.0,
        })
        self.assertEqual(self._qty(self.watch, self.stock), 1.0)
        self.assertEqual(unbuild.scrap_ids.product_id, self.case)
        action = unbuild.action_view_scraps()
        self.assertEqual(action['res_model'], 'stock.scrap')
        self.assertEqual(action['domain'], [('unbuild_id', '=', unbuild.id)])

    def test_14_disassemble_checkbox(self):
        """The single-click checkbox drives the keep/disassemble action."""
        self._stock_watch()
        unbuild = self._new_unbuild()
        mech = self._line(unbuild, self.mechanism)
        self.assertFalse(mech.is_disassemble)
        self._set(mech, is_disassemble=True)
        self.assertEqual(mech.disassembly_action, 'disassemble')
        self.assertTrue(mech.is_disassemble)
        self.assertEqual(mech.child_line_ids.product_id, self.motor | self.gauge)
        # a raw material cannot be disassembled through the flag
        self._set(self._line(unbuild, self.case), is_disassemble=True)
        self.assertEqual(self._line(unbuild, self.case).disassembly_action, 'keep')
        self.assertFalse(self._line(unbuild, self.case).is_disassemble)
        # unchecking removes the children again
        self._set(mech, is_disassemble=False)
        self.assertEqual(mech.disassembly_action, 'keep')
        self.assertFalse(unbuild.component_line_ids.filtered(
            lambda l: l.product_id in self.motor | self.gauge))

    def test_15_explicit_bom_on_create(self):
        """A bom_id passed to create() must win over the product-driven compute."""
        self._stock_watch()
        alt_bom = self.env['mrp.bom'].create({
            'product_tmpl_id': self.watch.product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'bom_line_ids': [Command.create({'product_id': self.motor.id, 'product_qty': 3})],
        })
        unbuild = self._new_unbuild(bom_id=alt_bom.id)
        self.assertEqual(unbuild.bom_id, alt_bom)
        self.assertEqual(unbuild.component_line_ids.product_id, self.motor)
        self.assertEqual(unbuild.component_line_ids.product_qty, 3.0)

    def test_16_user_selected_bom(self):
        """A BoM picked manually on a semi line drives the disassembly tree."""
        self._stock_watch()
        alt_bom = self.env['mrp.bom'].create({
            'product_tmpl_id': self.mechanism.product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'bom_line_ids': [Command.create({'product_id': self.hour.id, 'product_qty': 2})],
        })
        unbuild = self._new_unbuild()
        mech = self._line(unbuild, self.mechanism)
        self._set(mech, bom_id=alt_bom.id, is_disassemble=True)
        mech = self._line(unbuild, self.mechanism)
        self.assertEqual(mech.bom_id, alt_bom)
        self.assertEqual(mech.child_line_ids.product_id, self.hour)
        self.assertEqual(mech.child_line_ids.product_qty, 2.0)
        # an invalid BoM (different product) falls back to the auto-picked one
        bogus = self.env['mrp.bom'].create({
            'product_tmpl_id': self.gauge.product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'bom_line_ids': [Command.create({'product_id': self.second.id, 'product_qty': 1})],
        })
        self._set(mech, bom_id=bogus.id)
        mech = self._line(unbuild, self.mechanism)
        self.assertEqual(mech.bom_id, self.bom_mechanism)
        self.assertEqual(mech.child_line_ids.product_id, self.motor | self.gauge)
