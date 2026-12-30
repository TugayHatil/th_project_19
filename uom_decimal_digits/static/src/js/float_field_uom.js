/** @odoo-module **/

import { FloatField } from "@web/views/fields/float/float_field";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { formatFloat } from "@web/views/fields/formatters";

const UOM_FIELD_PRIORITY = ["product_uom", "product_uom_id", "uom_id", "uom_uom_id", "uom"];
const UOM_DP_NAMES = new Set(["Product Unit", "Product Unit of Measure"]);

patch(FloatField.prototype, {
    setup() {
        super.setup();
        this.uomPrecision = useService("uom_precision");
    },

    get _uomFieldName() {
        const fields = this.props.record.fields;
        for (const name of UOM_FIELD_PRIORITY) {
            if (fields[name] && fields[name].relation === "uom.uom") {
                return name;
            }
        }
        const candidates = Object.keys(fields).filter((f) => fields[f].relation === "uom.uom");
        return candidates.length === 1 ? candidates[0] : null;
    },

    /**
     * @returns {number|null} null: özel hassasiyet yok (standart digits),
     *   number: ölçü biriminin tanımlı digit değeri (0 geçerli)
     */
    get _uomDigits() {
        const field = this.props.record.fields[this.props.name];
        if (!field || !UOM_DP_NAMES.has(field.uom_dp)) {
            return null;
        }
        const uomField = this._uomFieldName;
        if (!uomField) {
            return null;
        }
        const v = this.props.record.data[uomField];
        const uomId = Array.isArray(v) ? v[0] : v && typeof v === "object" ? v.id : v;
        if (!uomId) {
            return null;
        }
        const d = this.uomPrecision.getDigits(uomId);
        return d === undefined || d === null ? null : d;
    },

    get formattedValue() {
        const d = this._uomDigits;
        if (d === null) {
            return super.formattedValue;
        }
        if (
            !this.props.formatNumber ||
            (this.props.inputType === "number" && !this.props.readonly && this.value)
        ) {
            return this.value;
        }
        return formatFloat(this.value, {
            digits: [16, d],
            minDigits: this.props.minDigits,
            field: this.props.record.fields[this.props.name],
            trailingZeros: this.props.trailingZeros,
            humanReadable: this.props.humanReadable && !this.state.hasFocus,
            decimals: this.props.decimals,
        });
    },

    parse(value) {
        let result = super.parse(value);
        const d = this._uomDigits;
        if (d !== null && Number.isFinite(result)) {
            const f = 10 ** d;
            result = Math.round(result * f) / f;
        }
        return result;
    },
});
