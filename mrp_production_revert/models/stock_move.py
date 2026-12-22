from odoo import fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    reverted_production_id = fields.Many2one(
        'mrp.production', string='Geri Alınan Üretim Emri', copy=False, index=True,
        help='Bu ters hareketin ait olduğu geri alınmış üretim emri.')
