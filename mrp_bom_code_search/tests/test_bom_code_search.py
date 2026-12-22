# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase


class TestBomCodeSearch(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Product = cls.env['product.product']
        cls.comp = Product.create({
            'name': 'Test Comp', 'default_code': 'TC-001'})
        cls.prod = Product.create({
            'name': 'Test Prod', 'default_code': 'TP-001'})
        cls.nobom = Product.create({
            'name': 'No Bom', 'default_code': 'NB-001'})
        cls.bom = cls.env['mrp.bom'].create({
            'product_tmpl_id': cls.prod.product_tmpl_id.id,
            'product_qty': 1.0,
            'bom_line_ids': [
                (0, 0, {'product_id': cls.comp.id, 'product_qty': 2.0}),
            ],
        })

    def _wizard(self, text):
        wiz = self.env['mrp.bom.code.search'].create({'input_text': text})
        wiz.action_parse()
        return wiz

    def test_parse_mixed(self):
        wiz = self._wizard('TP-001\nNB-001\nNOPE-9\nTC-001,TP-001')
        by_code = {l.code: l for l in wiz.line_ids}
        self.assertEqual(len(by_code), 4)
        self.assertEqual(by_code['TP-001'].state, 'ok')
        self.assertEqual(by_code['TP-001'].bom_count, 1)
        self.assertEqual(by_code['NB-001'].state, 'nobom')
        self.assertEqual(by_code['NOPE-9'].state, 'notfound')
        self.assertEqual(by_code['TC-001'].state, 'nobom')

    def test_apply_domain(self):
        wiz = self._wizard('TP-001\nNB-001\nNOPE-9')
        action = wiz.action_apply()
        self.assertEqual(action['res_model'], 'mrp.bom')
        self.assertEqual(
            action['domain'],
            ['|',
             ('product_tmpl_id.default_code', 'in', ['TP-001']),
             ('product_id.default_code', 'in', ['TP-001'])])
        boms = self.env['mrp.bom'].search(action['domain'])
        self.assertIn(self.bom, boms)

    def test_empty_input(self):
        wiz = self.env['mrp.bom.code.search'].create({'input_text': ''})
        with self.assertRaises(Exception):
            wiz.action_parse()
