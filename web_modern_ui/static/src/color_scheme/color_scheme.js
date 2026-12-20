// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { cookie } from "@web/core/browser/cookie";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";

/**
 * Light or dark interface.
 *
 * In Odoo 19 the server picks the dark style sheets (ir.http.color_scheme(),
 * extended in this module: the user's setting, else the "color_scheme" cookie). The user's choice is kept in their own
 * settings (My Preferences > Appearance): light, dark, or the same as the device.
 * The cookie carries the device setting to the server. When the page was drawn
 * with the other scheme, the page is reloaded once, before anything is shown.
 */

const COOKIE = "color_scheme";
const RELOAD_KEY = "web_modern_ui.color_scheme_reload";

function deviceScheme() {
    return browser.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

/** The scheme the user wants on this device: "light" or "dark". */
export function wantedColorScheme() {
    const setting = user.settings?.modern_ui_color_scheme;
    return setting === "light" || setting === "dark" ? setting : deviceScheme();
}

/** The scheme the server drew this page with. */
function shownColorScheme() {
    return document.querySelector('link[href*="web.assets_web_dark"]') ? "dark" : "light";
}

export const modernColorSchemeService = {
    dependencies: ["ui"],
    async start(env, { ui }) {
        const wanted = wantedColorScheme();
        // Reload once at most: if the browser refuses the cookie, keep the page as it is.
        const triedAlready = browser.sessionStorage.getItem(RELOAD_KEY) === wanted;
        browser.sessionStorage.removeItem(RELOAD_KEY);
        if (cookie.get(COOKIE) !== wanted) {
            cookie.set(COOKIE, wanted);
        }
        if (wanted !== shownColorScheme() && !triedAlready) {
            browser.sessionStorage.setItem(RELOAD_KEY, wanted);
            ui.block();
            browser.location.reload();
            // Show nothing until the reload: the page is in the wrong colours.
            await new Promise(() => {});
        }
        return {
            get current() {
                return shownColorScheme();
            },
            /** Save "light", "dark" or "device" as the user's choice and apply it. */
            async set(scheme) {
                await user.setUserSettings("modern_ui_color_scheme", scheme);
                const next = wantedColorScheme();
                if (next !== shownColorScheme()) {
                    cookie.set(COOKIE, next);
                    ui.block();
                    browser.location.reload();
                }
            },
        };
    },
};

registry.category("services").add("modern_color_scheme", modernColorSchemeService);

/** Quick switch in the user menu. It saves the choice in My Preferences too. */
function darkModeMenuItem(env) {
    const isDark = shownColorScheme() === "dark";
    return {
        type: "switch",
        id: "web_modern_ui.dark_mode",
        description: _t("Dark Mode"),
        isChecked: isDark,
        callback: () => env.services.modern_color_scheme.set(isDark ? "light" : "dark"),
        sequence: 30,
    };
}

registry.category("user_menuitems").add("web_modern_ui.dark_mode", darkModeMenuItem);
