/** @odoo-module */
// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { Order } from "@point_of_sale/app/store/models";
import { patch } from "@web/core/utils/patch";

// In Odoo 17 the POS order is a JS object saved with export_as_JSON, so the pager
// number is carried by hand: browser storage, sync to the server, reload.
patch(Order.prototype, {
    setup() {
        super.setup(...arguments);
        // init_from_JSON (a reloaded order) runs inside super.setup().
        this.pager_number = this.pager_number || false;
    },
    init_from_JSON(json) {
        super.init_from_JSON(...arguments);
        this.pager_number = json.pager_number || false;
    },
    export_as_JSON() {
        const json = super.export_as_JSON(...arguments);
        json.pager_number = this.pager_number || false;
        return json;
    },
    get_pager_number() {
        return this.pager_number;
    },
    set_pager_number(value) {
        this.pager_number = value || false;
    },
});
