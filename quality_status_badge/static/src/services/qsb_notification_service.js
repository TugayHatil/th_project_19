/** @odoo-module **/

import { markup } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { escape } from "@web/core/utils/strings";
import { registry } from "@web/core/registry";

export const qsbQualityResultService = {
    dependencies: ["bus_service", "notification", "action"],

    start(env, { bus_service, notification, action }) {
        // Close functions keyed by batch — opening a batch dismisses
        // all pending toasts of that batch, other batches' stay.
        const closersByBatch = new Map();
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
                    onClick: () => {
                        (closersByBatch.get(batch_id) || []).forEach(
                            (close) => close());
                        closersByBatch.delete(batch_id);
                        // Fallback: remove any toast for this batch that
                        // was rendered before this service loaded.
                        document
                            .querySelectorAll(".o_qsb_result_notification")
                            .forEach((el) => {
                                if (batch_name && el.textContent.includes(batch_name)) {
                                    el.remove();
                                }
                            });
                        openBatch();
                    },
                });
            }
            const close = notification.add(markup(body), {
                sticky,
                type,
                className: "o_qsb_result_notification",
                buttons,
            });
            if (batch_id) {
                if (!closersByBatch.has(batch_id)) {
                    closersByBatch.set(batch_id, []);
                }
                closersByBatch.get(batch_id).push(close);
            }
        });
        bus_service.start();
    },
};

registry
    .category("services")
    .add("qsb_quality_result", qsbQualityResultService);
