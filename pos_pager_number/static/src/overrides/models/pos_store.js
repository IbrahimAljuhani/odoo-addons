/** @odoo-module */
// Copyright 2026 Ibrahim Aljuhani <info@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    // point_of_sale.ReceiptHeader receives props.data.headerData only
    // (OrderReceipt.xml: <ReceiptHeader data="props.data.headerData"/>), not the
    // object built by order.export_for_printing(). A field added there never
    // reaches the header template, so the pager number is added here.
    getReceiptHeaderData(order) {
        const data = super.getReceiptHeaderData(...arguments);
        data.pager_number = order?.pager_number || false;
        return data;
    },
});
