/** @odoo-module */
// Copyright 2026 Ibrahim Aljuhani <info@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { _t } from "@web/core/l10n/translation";
import { Component } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { PagerNumberPopup } from "@pos_pager_number/app/pager_number_popup/pager_number_popup";

export class PagerNumberButton extends Component {
    static template = "pos_pager_number.PagerNumberButton";

    setup() {
        this.pos = usePos();
        this.popup = useService("popup");
    }
    get currentOrder() {
        return this.pos.get_order();
    }
    async onClick() {
        const order = this.currentOrder;
        if (!order) {
            return;
        }
        const current = order.get_pager_number();
        const { confirmed, payload } = await this.popup.add(PagerNumberPopup, {
            title: _t("Pager Number"),
            // NumberPopup only shows a positive number as its starting value.
            startingValue: current ? parseInt(current, 10) : null,
        });
        if (!confirmed) {
            return; // Discard / Escape: keep the number
        }
        // Digits only (the mobile text field accepts any character); empty clears it.
        order.set_pager_number(String(payload ?? "").replace(/\D/g, ""));
    }
}

// In Odoo 17 the cashier buttons are registered components. Next to Customer Note;
// on small screens it is listed in the "More" dialog with the other buttons.
ProductScreen.addControlButton({
    component: PagerNumberButton,
    position: ["after", "OrderlineCustomerNoteButton"],
});
