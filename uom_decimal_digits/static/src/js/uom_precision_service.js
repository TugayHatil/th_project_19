/** @odoo-module **/

import { registry } from "@web/core/registry";
import { reactive } from "@odoo/owl";

export const uomPrecisionService = {
    dependencies: ["orm"],
    start(env, { orm }) {
        const cache = reactive({});
        const pending = new Set();

        return {
            /**
             * @param {number} uomId
             * @returns {number|null|undefined} undefined: yükleniyor,
             *   null: uom'da özel hassasiyet yok, number: ölçü birimi digit'i
             */
            getDigits(uomId) {
                const cached = cache[uomId];
                if (cached !== undefined) {
                    return cached;
                }
                if (!pending.has(uomId)) {
                    pending.add(uomId);
                    orm.read("uom.uom", [uomId], ["decimal_digits"]).then((records) => {
                        const v = records[0] && records[0].decimal_digits;
                        cache[uomId] =
                            v === false || v === "" || v === null || v === undefined
                                ? null
                                : parseInt(v);
                        pending.delete(uomId);
                    });
                }
                return undefined;
            },
        };
    },
};

registry.category("services").add("uom_precision", uomPrecisionService);
