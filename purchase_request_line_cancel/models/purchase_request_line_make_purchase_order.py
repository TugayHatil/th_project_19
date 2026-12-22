from odoo import _, api, models
from odoo.exceptions import UserError


class PurchaseRequestLineMakePurchaseOrder(models.TransientModel):
    _inherit = "purchase.request.line.make.purchase.order"

    @api.model
    def get_items(self, request_line_ids):
        lines = self.env["purchase.request.line"].browse(request_line_ids)
        active = lines.filtered(lambda line: not line.cancelled)
        if not active:
            raise UserError(
                _(
                    "Seçilen satırlar iptal edilmiş. "
                    "İptal edilmiş talep satırları siparişe dönüştürülemez."
                )
            )
        return super().get_items(active.ids)
