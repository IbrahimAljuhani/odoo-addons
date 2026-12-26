/** @odoo-module **/
// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { patch } from "@web/core/utils/patch";
import { WebClient } from "@web/webclient/webclient";

patch(WebClient.prototype, {
    /**
     * Opening Odoo without a page in the URL shows the home menu, not the first app.
     * Replaces Odoo's method on purpose: calling super would open the first app.
     */
    _loadDefaultApp() {
        return this.env.services.modern_home_menu.open();
    },
});
