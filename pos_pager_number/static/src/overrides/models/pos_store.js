/** @odoo-module */
// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    // point_of_sale.ReceiptHeader receives props.data.headerData only
    // (Order.export_for_printing: headerData = pos.getReceiptHeaderData(order)),
    // so the pager number is added here.
    getReceiptHeaderData(order) {
        const data = super.getReceiptHeaderData(...arguments);
        data.pager_number = order?.get_pager_number?.() || false;
        return data;
    },
});
