/** @odoo-module */
// Copyright 2026 Ibrahim Aljuhani <info@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { NumberPopup } from "@point_of_sale/app/utils/input_popups/number_popup";
import { AbstractAwaitablePopup } from "@point_of_sale/app/popup/abstract_awaitable_popup";

/**
 * Odoo 17's NumberPopup with a digits-only pad (no +10/+20, minus or decimal point),
 * and "Confirm" allowed on an empty pad: empty means "clear the number".
 * The Numpad uses each value as t-key, so keys are unique; 12 keys = 3 columns.
 */
export class PagerNumberPopup extends NumberPopup {
    getNumpadButtons() {
        return [
            { value: "1" }, { value: "2" }, { value: "3" },
            { value: "4" }, { value: "5" }, { value: "6" },
            { value: "7" }, { value: "8" }, { value: "9" },
            { value: "Delete", text: "C" }, { value: "0" }, { value: "Backspace", text: "⌫" },
        ];
    }
    async confirm() {
        // NumberPopup.confirm() does nothing on an empty pad; skip that check.
        return AbstractAwaitablePopup.prototype.confirm.call(this);
    }
}
