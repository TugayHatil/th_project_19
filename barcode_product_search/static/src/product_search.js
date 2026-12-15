/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registerTemplateExtension } from "@web/core/templates";
import { patch } from "@web/core/utils/patch";
import { useState } from "@odoo/owl";
import MainComponent from "@stock_barcode/components/main";

registerTemplateExtension(
    "stock_barcode.MainComponent",
    `/barcode_product_search/static/src/product_search.xml`,
    `<t t-name="barcode_product_search.MainComponent"
         t-inherit="stock_barcode.MainComponent" t-inherit-mode="extension"
         xml:space="preserve">
        <xpath expr="//div[hasclass('o_barcode_lines_header')]" position="after">
            <div t-if="env.model.displayAddProductButton"
                 class="o_bps_search position-relative px-2 py-2 border-bottom">
                <input class="form-control" type="text" autocomplete="off"
                       t-att-placeholder="bps.product ? bps.product.display_name : _t_placeholder"
                       t-att-value="bps.product ? '' : bps.query"
                       t-on-input="bpsOnInput"
                       t-on-focus="bpsOnInput"/>
                <div t-if="bps.results.length and !bps.product"
                     class="o_bps_results list-group position-absolute start-0 end-0 mx-2 shadow"
                     style="z-index:10; max-height:45vh; overflow-y:auto;">
                    <button type="button" t-foreach="bps.results" t-as="prod"
                            t-key="prod.id"
                            class="list-group-item list-group-item-action d-flex justify-content-between align-items-center"
                            t-on-click="() => this.bpsSelectProduct(prod)">
                        <span class="text-start" t-out="prod.display_name"/>
                        <span t-if="prod.default_code" class="text-muted ms-2"
                              t-out="prod.default_code"/>
                    </button>
                </div>
                <div t-if="bps.product"
                     class="d-flex align-items-center gap-2 mt-2">
                    <span class="fw-bold text-nowrap" t-out="bps.product.display_name"/>
                    <input class="form-control w-25 ms-auto" type="number" min="0"
                           step="any" t-model.number="bps.qty"/>
                    <button type="button" class="btn btn-primary text-nowrap"
                            t-on-click="bpsConfirm">
                        <t t-out="_t_add"/>
                    </button>
                    <button type="button" class="btn btn-outline-secondary"
                            t-on-click="bpsReset">
                        <i class="fa fa-times"/>
                    </button>
                </div>
            </div>
        </xpath>
    </t>`);

const PRODUCT_FIELDS = [
    "id", "display_name", "uom_id", "tracking", "barcode", "code",
    "default_code",
];

patch(MainComponent.prototype, {
    setup() {
        super.setup();
        this.bps = useState({
            query: "", results: [], product: false, qty: 1,
        });
        this._t_placeholder = _t("Ürün ara (ad, kod, barkod)");
        this._t_add = _t("Ekle");
        this._bpsTimer = null;
    },

    // Inline product search: narrows the dropdown list as the user
    // types; picking a row shows a qty input, "Ekle" feeds the
    // product through the barcode line flow as if it were scanned.
    bpsOnInput(ev) {
        this.bps.product = false;
        this.bps.query = ev.target.value;
        clearTimeout(this._bpsTimer);
        this._bpsTimer = setTimeout(() => this._bpsFetch(), 200);
    },

    async _bpsFetch() {
        const query = this.bps.query && this.bps.query.trim();
        if (!query) {
            this.bps.results = [];
            return;
        }
        const domain = [
            ["is_storable", "=", true], "|", "|",
            ["name", "ilike", query],
            ["default_code", "ilike", query],
            ["barcode", "ilike", query],
        ];
        this.bps.results = await this.orm.searchRead(
            "product.product", domain, PRODUCT_FIELDS, { limit: 8 });
    },

    bpsSelectProduct(prod) {
        this.bps.product = prod;
        this.bps.qty = 1;
        this.bps.results = [];
    },

    bpsReset() {
        Object.assign(this.bps, {
            query: "", results: [], product: false, qty: 1,
        });
    },

    async bpsConfirm() {
        const product = this.bps.product;
        if (!product) {
            return;
        }
        const qty = Number(this.bps.qty) || 0;
        this.bpsReset();
        await this._bpsAddProduct(product, qty);
    },

    async _bpsAddProduct(product, qty) {
        const model = this.env.model;
        product.uom_id = product.uom_id && product.uom_id[0];
        const found = model._findLine({ product });
        if (found) {
            // Grouped display wraps real lines in a virtual
            // parent — write to the first subline instead.
            const line =
                (found.lines && found.lines.length && found.lines[0])
                || found;
            if (product.tracking === "none" && qty) {
                model.updateLineQty(line.virtual_id, qty);
            } else {
                model.selectLine(line);
            }
            model.trigger("update");
            return;
        }
        const newLine = await model.createNewLine({
            fieldsParams: {
                product_id: product,
                qty_done: product.tracking === "none" ? qty : 0,
            },
        });
        if (newLine) {
            model._selectLine(newLine);
        }
        model.trigger("update");
    },
});
