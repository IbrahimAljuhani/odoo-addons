/** @odoo-module */
// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { NumberPopup } from "@point_of_sale/app/utils/input_popups/number_popup";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { getButtons, EMPTY, ZERO, BACKSPACE } from "@point_of_sale/app/generic_components/numpad/numpad";
import { _t } from "@web/core/l10n/translation";

patch(ControlButtons.prototype, {
    async clickPagerNumber() {
        const order = this.currentOrder;
        const payload = await makeAwaitable(this.dialog, NumberPopup, {
            title: _t("Pager Number"),
            startingValue: order.pager_number || "",
            buttons: getButtons([EMPTY, ZERO, BACKSPACE]),
        });
        // makeAwaitable resolves with undefined when the popup is discarded/closed.
        // "Ok" resolves with the buffer: a number, "" or null. The number buffer
        // starts empty (not at startingValue), so Backspace on the shown number
        // gives null: that is "clear the number", not "cancel".
        if (payload === undefined) {
            return;
        }
        order.update({ pager_number: payload ? String(payload) : false });
    },
});
