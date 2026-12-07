/** @odoo-module **/

import { markup } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { escape } from "@web/core/utils/strings";
import { registry } from "@web/core/registry";

export const qsbQualityResultService = {
    dependencies: ["bus_service", "notification", "action"],

    start(env, { bus_service, notification, action }) {
        bus_service.subscribe("qsb_quality_result", (payload) => {
            const { sticky, type, batch_id, batch_name } = payload;
            const lines = (payload.lines || []).map((l) => escape(l));
            const body = lines.length
                ? `<strong>${lines[0]}</strong>` +
                  (lines.length > 1 ? "<br/>" + lines.slice(1).join("<br/>") : "")
                : "";
            const openBatch = () =>
                action.doAction({
                    type: "ir.actions.act_window",
                    res_model: "stock.picking.batch",
                    res_id: batch_id,
                    views: [[false, "form"]],
                    target: "current",
                });
            const buttons = [];
            if (batch_id) {
                buttons.push({
                    name: batch_name || _t("Batch'i Aç"),
                    primary: true,
                    onClick: openBatch,
                });
            }
            notification.add(markup(body), {
                sticky,
                type,
                className: "o_qsb_result_notification",
                buttons,
            });
        });
        bus_service.start();
    },
};

registry
    .category("services")
    .add("qsb_quality_result", qsbQualityResultService);
