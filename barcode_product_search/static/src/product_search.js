/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { registerTemplateExtension } from "@web/core/templates";
import { patch } from "@web/core/utils/patch";
import MainComponent from "@stock_barcode/components/main";

registerTemplateExtension(
    "stock_barcode.MainComponent",
    `/barcode_product_search/static/src/product_search.xml`,
    `<t t-name="barcode_product_search.MainComponent"
         t-inherit="stock_barcode.MainComponent" t-inherit-mode="extension"
         xml:space="preserve">
        <xpath expr="//footer[hasclass('o_action_buttons')]/button[hasclass('o_add_line')]"
               position="after">
            <button t-if="env.model.displayAddProductButton"
                    class="o_bps_product_search btn btn-secondary"
                    t-on-click="onOpenProductSearch">
                <i class="fa fa-search me-1"/>Ürün Ara
            </button>
        </xpath>
    </t>`);

const PRODUCT_FIELDS = [
    "display_name", "uom_id", "tracking", "barcode", "code",
];

patch(MainComponent.prototype, {
    // Opens the standard product search dialog (name, internal
    // reference, barcode) and feeds the pick into the barcode line
    // flow as if the product had been scanned.
    onOpenProductSearch() {
        const SelectCreateDialog =
            registry.category("dialogs").get("select_create");
        this.dialog.add(SelectCreateDialog, {
            title: _t("Ürün Ara"),
            resModel: "product.product",
            domain: [["is_storable", "=", true]],
            noCreate: true,
            multiSelect: false,
            onSelected: (resIds) => this._bpsAddProducts(resIds),
        });
    },

    async _bpsAddProducts(resIds) {
        const model = this.env.model;
        for (const productId of resIds) {
            const [product] = await this.orm.searchRead(
                "product.product", [["id", "=", productId]], PRODUCT_FIELDS);
            product.uom_id = product.uom_id && product.uom_id[0];
            const found = model._findLine({ product });
            if (found) {
                // Grouped display wraps real lines in a virtual
                // parent — write to the first subline instead.
                const line =
                    (found.lines && found.lines.length && found.lines[0])
                    || found;
                if (product.tracking === "none") {
                    model.updateLineQty(line.virtual_id, 1);
                } else {
                    model.selectLine(line);
                }
                continue;
            }
            const newLine = await model.createNewLine({
                fieldsParams: {
                    product_id: product,
                    qty_done: product.tracking === "none" ? 1 : 0,
                },
            });
            if (newLine) {
                model._selectLine(newLine);
            }
        }
        model.trigger("update");
    },
});
