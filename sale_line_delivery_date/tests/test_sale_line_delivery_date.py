# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo.exceptions import ValidationError
from odoo.fields import Command, Date, Datetime
from odoo.tests.common import TransactionCase


class TestSaleLineDeliveryDate(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Musteri"})
        cls.product = cls.env["product.product"].create({
            "name": "Test Urun", "type": "consu", "is_storable": True})
        cls.order = cls.env["sale.order"].create({
            "partner_id": cls.partner.id,
            "order_line": [Command.create({
                "product_id": cls.product.id,
                "product_uom_qty": 1.0,
            })],
        })
        cls.line = cls.order.order_line[0]
        cls.base = Date.to_date(cls.order.date_order)

    def test_date_sets_lead(self):
        self.line.delivery_date = self.base + timedelta(days=10)
        self.assertEqual(self.line.customer_lead, 10)

    def test_lead_sets_date(self):
        self.line.customer_lead = 4
        self.assertEqual(self.line.delivery_date,
                         self.base + timedelta(days=4))

    def test_same_day_zero_lead(self):
        self.line.delivery_date = self.base
        self.assertEqual(self.line.customer_lead, 0)

    def test_past_date_raises(self):
        with self.assertRaises(ValidationError):
            self.line.delivery_date = self.base - timedelta(days=1)

    def test_order_date_change_recomputes(self):
        self.line.customer_lead = 3
        new_base = self.base + timedelta(days=2)
        self.order.date_order = Datetime.to_datetime(new_base)
        self.assertEqual(self.line.delivery_date,
                         new_base + timedelta(days=3))
