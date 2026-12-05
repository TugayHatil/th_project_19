/** @odoo-module **/

import { markup } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { escape } from "@web/core/utils/strings";
import { registry } from "@web/core/registry";

export const pqnQualityResultService = {
    dependencies: ["bus_service", "notification", "action"],

    start(env, { bus_service, notification, action }) {
        bus_service.subscribe("pqn_quality_result", (payload) => {
            const { sticky, type, picking_id, picking_name } = payload;
            const lines = (payload.lines || []).map((l) => escape(l));
            const body = lines.length
                ? `<strong>${lines[0]}</strong>` +
                  (lines.length > 1 ? "<br/>" + lines.slice(1).join("<br/>") : "")
                : "";
            const openPicking = () =>
                action.doAction({
                    type: "ir.actions.act_window",
                    res_model: "stock.picking",
                    res_id: picking_id,
                    views: [[false, "form"]],
                    target: "current",
                });
            const buttons = [];
            if (picking_id) {
                buttons.push({
                    // Two-line label: CSS renders the \n via pre-line.
                    name: picking_name
                        ? _t("Transferi Aç") + "\n" + picking_name
                        : _t("Transferi Aç"),
                    primary: true,
                    onClick: openPicking,
                });
            }
            notification.add(markup(body), {
                sticky,
                type,
                className: "o_pqn_result_notification",
                buttons,
            });
        });
        bus_service.start();
    },
};

registry
    .category("services")
    .add("pqn_quality_result", pqnQualityResultService);
