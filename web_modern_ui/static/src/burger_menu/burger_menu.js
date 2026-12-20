/** @odoo-module **/
// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { browser } from "@web/core/browser/browser";
import { isDisplayStandalone } from "@web/core/browser/feature_detection";
import { patch } from "@web/core/utils/patch";
import { BurgerMenu } from "@web/webclient/burger_menu/burger_menu";

/**
 * Odoo installed as an app on a phone has no address bar, so there is no way to
 * copy the link of the current page. Add a share button to the side menu.
 */
patch(BurgerMenu.prototype, {
    get modernCanShare() {
        return Boolean(browser.navigator.share) && isDisplayStandalone();
    },

    async onModernShare() {
        try {
            await browser.navigator.share({
                url: browser.location.href,
                title: document.title,
            });
        } catch (error) {
            // The user closed the share sheet.
            if (!(error instanceof DOMException && error.name === "AbortError")) {
                throw error;
            }
        }
    },
});
