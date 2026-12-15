/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registerTemplateExtension } from "@web/core/templates";
import { patch } from "@web/core/utils/patch";
import { useState } from "@odoo/owl";
import MainComponent from "@stock_barcode/components/main";
import BarcodeModel from "@stock_barcode/models/barcode_model";

registerTemplateExtension(
    "stock_barcode.MainComponent",
    `/barcode_product_search/static/src/product_search.xml`,
    `<t t-name="barcode_product_search.MainComponent"
         t-inherit="stock_barcode.MainComponent" t-inherit-mode="extension"
         xml:space="preserve">
        <xpath expr="//div[hasclass('o_barcode_lines_header')]" position="after">
            <div class="o_bps_search px-2 py-2 border-bottom">
                <div class="input-group">
                    <span class="input-group-text bg-transparent border-end-0">
                        <i class="fa fa-search"/>
                    </span>
                    <input class="form-control border-start-0" type="text"
                           autocomplete="off" t-att-placeholder="_t_placeholder"
                           t-model="bps.query" t-on-input="bpsOnInput"/>
                    <button t-if="bps.query" type="button"
                            class="btn btn-outline-secondary border-start-0"
                            t-on-click="bpsReset">
                        <i class="fa fa-times"/>
                    </button>
                </div>
            </div>
        </xpath>
    </t>`);

patch(MainComponent.prototype, {
    setup() {
        super.setup();
        this.bps = useState({ query: "" });
        this._t_placeholder = _t("Satırlarda ara (ad, kod, barkod)");
    },

    // Live filter over the barcode line list — typing narrows the
    // displayed lines by product name / internal reference / barcode.
    bpsOnInput() {
        this.env.model.bpsQuery = this.bps.query;
        this.env.model.trigger("update");
    },

    bpsReset() {
        this.bps.query = "";
        this.bpsOnInput();
    },
});

const groupedLinesDescr = Object.getOwnPropertyDescriptor(
    BarcodeModel.prototype, "groupedLinesByLocation");

patch(BarcodeModel.prototype, {
    get groupedLinesByLocation() {
        const groups = groupedLinesDescr.get.call(this);
        const query = (this.bpsQuery || "").trim().toLowerCase();
        if (!query) {
            return groups;
        }
        const matches = (line) => {
            const product = line.product_id || {};
            const haystack = [
                product.display_name, product.default_code, product.code,
                product.barcode, line.product_barcode, line.lot_name,
                line.display_name,
            ].filter(Boolean).join(" ").toLowerCase();
            return haystack.includes(query)
                || (line.lines || []).some(matches);
        };
        return groups
            .map((group) => ({
                ...group,
                lines: group.lines.filter(matches),
            }))
            .filter((group) => group.lines.length);
    },
});
