/** @odoo-module **/
// Copyright 2026 Ibrahim Aljuhani <info@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { cookie } from "@web/core/browser/cookie";
import { registry } from "@web/core/registry";

/**
 * The web client loads its dark style sheets when the "color_scheme" cookie is
 * "dark" (see web.webclient_bootstrap). This module adds the dark palette to
 * those sheets and this switch to the user menu.
 */
function darkModeMenuItem(env) {
    const isDark = cookie.get("color_scheme") === "dark";
    return {
        type: "switch",
        id: "web_modern_ui.dark_mode",
        description: _t("Dark Mode"),
        isChecked: isDark,
        callback: () => {
            cookie.set("color_scheme", isDark ? "light" : "dark");
            env.services.ui.block();
            browser.location.reload();
        },
        sequence: 30,
    };
}

registry.category("user_menuitems").add("web_modern_ui.dark_mode", darkModeMenuItem);
