// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { Component, onWillStart, useState } from "@odoo/owl";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { _t } from "@web/core/l10n/translation";
import { jsToPyLocale } from "@web/core/l10n/utils/locales";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";

/** "Arabic / الْعَرَبيّة" -> "الْعَرَبيّة": each language under its own name. */
function nativeName(name) {
    const parts = name.split(" / ");
    return parts[parts.length - 1].trim();
}

/**
 * Switch the interface language from the navbar. Shown only when the database
 * has two languages or more. It changes the user's own language (a field every
 * user may write on their own record) and reloads the page.
 */
export class LangSwitcher extends Component {
    static template = "web_modern_ui.LangSwitcher";
    static components = { Dropdown, DropdownItem };
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.ui = useService("ui");
        this.action = useService("action");
        this.state = useState({ langs: [] });
        onWillStart(async () => {
            const installed = await this.orm.call("res.lang", "get_installed");
            this.state.langs = installed.map(([code, name]) => ({
                code,
                name: nativeName(name),
                short: code.split("_")[0].toUpperCase(),
            }));
        });
    }

    get title() {
        return _t("Language");
    }

    /** The user's language as Odoo stores it ("ar_001"); user.lang is the browser form ("ar-001"). */
    get userLang() {
        return jsToPyLocale(user.lang);
    }

    get current() {
        return this.state.langs.find((lang) => lang.code === this.userLang);
    }

    get others() {
        return this.state.langs.filter((lang) => lang.code !== this.userLang);
    }

    isCurrent(lang) {
        return lang.code === this.userLang;
    }

    async switchTo(lang) {
        if (!lang || this.isCurrent(lang)) {
            return;
        }
        this.ui.block();
        try {
            await this.orm.write("res.users", [user.userId], { lang: lang.code });
            // The server draws the page (and picks the right-to-left style
            // sheets) from the session context. In Odoo 19 "reload_context" only
            // reloads the page, so the first page would still be drawn in the old
            // direction. Refresh the session context first, then reload.
            await rpc("/web/session/get_session_info");
            await this.action.doAction("reload_context");
        } catch (error) {
            this.ui.unblock();
            throw error;
        }
    }
}

registry.category("systray").add(
    "web_modern_ui.lang_switcher",
    { Component: LangSwitcher },
    // Next to the company switcher and the user menu.
    { sequence: 2 }
);
