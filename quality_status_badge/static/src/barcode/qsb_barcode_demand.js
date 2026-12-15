/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import BarcodePickingModel from "@stock_barcode/models/barcode_picking_model";
import LineComponent from "@stock_barcode/components/line";

// Manual-reservation receipts keep zero-quantity placeholder move
// lines (see stock.move._action_assign) so the barcode product list
// stays populated. Their reserved_uom_qty is empty, which hides the
// "/ demand" suffix on the line. Fall back to the move's
// product_uom_qty — display only: getQtyDemand itself is left
// untouched because it also feeds the scan-increment clamp.
function qsbMoveDemand(model, line) {
    const subLines = (line.lines && line.lines.length && line.lines) || [line];
    let demand = 0;
    for (const sub of subLines) {
        const moveId = sub.move_id?.id ?? sub.move_id;
        const move = moveId && model.cache.getRecord("stock.move", moveId);
        if (!move) {
            continue;
        }
        const moveUom = model.cache.getRecord("uom.uom", move.product_uom);
        demand += model._convertQuantity
            ? model._convertQuantity(move.product_uom_qty, moveUom, sub.product_uom_id)
            : move.product_uom_qty;
    }
    return demand;
}

patch(BarcodePickingModel.prototype, {
    displayLineQtyDemand(line) {
        return super.displayLineQtyDemand(line) || qsbMoveDemand(this, line);
    },
});

const qtyDemandGetter = Object.getOwnPropertyDescriptor(
    LineComponent.prototype, "qtyDemand");
patch(LineComponent.prototype, {
    get qtyDemand() {
        return qtyDemandGetter.get.call(this)
            || qsbMoveDemand(this.env.model, this.line);
    },
});
