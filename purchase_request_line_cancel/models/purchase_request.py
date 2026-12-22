from odoo import fields, models


class PurchaseRequest(models.Model):
    _inherit = "purchase.request"

    state = fields.Selection(
        selection_add=[("rejected", "İptal Edildi")],
    )
