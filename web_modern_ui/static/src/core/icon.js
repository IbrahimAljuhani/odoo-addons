/** @odoo-module **/
// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

/** Menu icons come either as a data URL, a path, or raw base64 (svg or png). */
export function iconSource(data) {
    if (!data || data.startsWith("data:image") || data.startsWith("/")) {
        return data;
    }
    const prefix = data.startsWith("P") ? "data:image/svg+xml;base64," : "data:image/png;base64,";
    return prefix + data.replace(/\s/g, "");
}
