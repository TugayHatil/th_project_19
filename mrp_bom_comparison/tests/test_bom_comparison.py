# -*- coding: utf-8 -*-
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests.common import TransactionCase


class TestBomComparison(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Product = cls.env["product.product"]

        def prod(name):
            return Product.create({
                "name": name, "type": "consu", "is_storable": True})

        cls.finished_1 = prod("Finished A")
        cls.finished_2 = prod("Finished B")
        cls.sub = prod("Sub Assembly")
        cls.comp_same = prod("Comp Same")
        cls.comp_more = prod("Comp More")
        cls.comp_only_1 = prod("Comp Only 1")
        cls.comp_only_2 = prod("Comp Only 2")
        cls.comp_raw = prod("Comp Raw")

        Bom = cls.env["mrp.bom"]
        cls.sub_bom = Bom.create({
            "product_tmpl_id": cls.sub.product_tmpl_id.id,
            "product_qty": 1.0,
            "bom_line_ids": [Command.create({
                "product_id": cls.comp_raw.id,
                "product_qty": 4.0,
            })],
        })
        cls.bom_1 = Bom.create({
            "product_tmpl_id": cls.finished_1.product_tmpl_id.id,
            "product_qty": 1.0,
            "bom_line_ids": [
                Command.create({
                    "product_id": cls.comp_same.id, "product_qty": 2.0}),
                Command.create({
                    "product_id": cls.comp_more.id, "product_qty": 10.0}),
                Command.create({
                    "product_id": cls.comp_only_1.id, "product_qty": 5.0}),
                Command.create({
                    "product_id": cls.sub.id, "product_qty": 1.0}),
            ],
        })
        cls.bom_2 = Bom.create({
            "product_tmpl_id": cls.finished_2.product_tmpl_id.id,
            "product_qty": 1.0,
            "bom_line_ids": [
                Command.create({
                    "product_id": cls.comp_same.id, "product_qty": 2.0}),
                Command.create({
                    "product_id": cls.comp_more.id, "product_qty": 6.0}),
                Command.create({
                    "product_id": cls.comp_only_2.id, "product_qty": 7.0}),
                Command.create({
                    "product_id": cls.sub.id, "product_qty": 2.0}),
            ],
        })
        cls.Comparison = cls.env["mrp.bom.comparison"]

    def _compare(self, multi_level=False, qty_1=1.0, qty_2=1.0):
        rec = self.Comparison.create({
            "bom_id_1": self.bom_1.id,
            "bom_id_2": self.bom_2.id,
            "qty_1": qty_1,
            "qty_2": qty_2,
            "multi_level": multi_level,
        })
        rec.action_compare()
        return rec

    def _diff(self, rec):
        return {l.product_id: l for l in rec.line_ids}

    def test_single_level_differences(self):
        rec = self._compare()
        lines = self._diff(rec)
        self.assertNotIn(self.comp_same, lines)
        # 10 -> 6: 1. reçetede fazla -> 4 eklenmeli
        self.assertEqual(lines[self.comp_more].action, "add")
        self.assertAlmostEqual(lines[self.comp_more].diff_qty, 4.0)
        # sadece 1.'de var -> eklenmeli
        self.assertEqual(lines[self.comp_only_1].action, "add")
        self.assertAlmostEqual(lines[self.comp_only_1].diff_qty, 5.0)
        # sadece 2.'de var -> çıkarılacak
        self.assertEqual(lines[self.comp_only_2].action, "remove")
        self.assertAlmostEqual(lines[self.comp_only_2].diff_qty, -7.0)
        # tek kademeli: yarı mamul satır olarak kalır (1 -> 2)
        self.assertEqual(lines[self.sub].action, "remove")
        self.assertAlmostEqual(lines[self.sub].diff_qty, -1.0)
        # tür: kendi reçetesi olan yarı mamul -> Y, hammadde -> H
        self.assertEqual(lines[self.sub].component_type, "semi")
        self.assertEqual(lines[self.comp_more].component_type, "raw")
        self.assertNotIn(self.comp_raw, lines)
        self.assertEqual(rec.state, "done")

    def test_multi_level_differences(self):
        rec = self._compare(multi_level=True)
        lines = self._diff(rec)
        # yarı mamul kendi satırıyla görünür (1 -> 2) VE patlatılır
        self.assertEqual(lines[self.sub].component_type, "semi")
        self.assertEqual(lines[self.sub].action, "remove")
        self.assertAlmostEqual(lines[self.sub].diff_qty, -1.0)
        # sub patlatılır: 1x4=4 (1.) vs 2x4=8 (2.) -> -4 çıkarılacak
        self.assertEqual(lines[self.comp_raw].action, "remove")
        self.assertAlmostEqual(lines[self.comp_raw].diff_qty, -4.0)
        self.assertEqual(lines[self.comp_raw].component_type, "raw")

    def test_quantities_scale(self):
        rec = self._compare(qty_2=2.0)
        lines = self._diff(rec)
        # comp_same: 2 vs 4 -> 2 çıkarılacak (miktar ölçeklenir)
        self.assertEqual(lines[self.comp_same].action, "remove")
        self.assertAlmostEqual(lines[self.comp_same].diff_qty, -2.0)

    def test_identical_boms_no_lines(self):
        rec = self.Comparison.create({
            "bom_id_1": self.bom_1.id,
            "bom_id_2": self.bom_1.id,
        })
        rec.action_compare()
        self.assertFalse(rec.line_ids)

    def test_missing_bom_raises(self):
        rec = self.Comparison.new({"bom_id_1": self.bom_1.id})
        with self.assertRaises(UserError):
            rec.action_compare()

    def test_zero_qty_raises(self):
        rec = self.Comparison.new({
            "bom_id_1": self.bom_1.id,
            "bom_id_2": self.bom_2.id,
            "qty_1": 0.0,
        })
        with self.assertRaises(UserError):
            rec.action_compare()
