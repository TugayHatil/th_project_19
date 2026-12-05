/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

export const pqnQualityResultService = {
    dependencies: ["bus_service", "notification", "action"],

    start(env, { bus_service, notification, action }) {
        bus_service.subscribe("pqn_quality_result", (payload) => {
            const { title, message, sticky, type, picking_id } = payload;
            notification.add(message, {
                title,
                sticky,
                type,
                buttons: picking_id
                    ? [
                          {
                              name: _t("Transferi Aç"),
                              primary: true,
                              onClick: () =>
                                  action.doAction({
                                      type: "ir.actions.act_window",
                                      res_model: "stock.picking",
                                      res_id: picking_id,
                                      views: [[false, "form"]],
                                      target: "current",
                                  }),
                          },
                      ]
                    : [],
            });
        });
        bus_service.start();
    },
};

registry
    .category("services")
    .add("pqn_quality_result", pqnQualityResultService);
