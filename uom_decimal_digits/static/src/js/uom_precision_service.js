/** @odoo-module **/

import { registry } from "@web/core/registry";

export const uomPrecisionService = {
    dependencies: ["orm"],
    start(env, { orm }) {
        const cache = {};
        const pending = new Map();

        function fetch(uomId) {
            if (!pending.has(uomId)) {
                pending.set(
                    uomId,
                    orm.read("uom.uom", [uomId], ["decimal_digits"]).then((records) => {
                        const v = records[0] && records[0].decimal_digits;
                        cache[uomId] =
                            v === false || v === "" || v === null || v === undefined
                                ? null
                                : parseInt(v);
                        return cache[uomId];
                    })
                );
            }
            return pending.get(uomId);
        }

        return {
            /** Önceden yüklenmişse senkron döner: int | null | undefined */
            getSync(uomId) {
                return uomId in cache ? cache[uomId] : undefined;
            },
            /** Lazy yükleme: Promise<int|null> (null = özel hassasiyet yok) */
            fetch,
        };
    },
};

registry.category("services").add("uom_precision", uomPrecisionService);
