// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { NavBar } from "@web/webclient/navbar/navbar";
import { iconSource } from "../core/icon";

patch(NavBar.prototype, {
    setup() {
        super.setup(...arguments);
        this.modernHomeMenu = useService("modern_home_menu");
        // A proxy: reading it while drawing redraws the navbar when it changes.
        this.modernHome = this.modernHomeMenu.state;
    },

    get modernHomeToggleTitle() {
        return this.modernHome.isOpen && this.modernHome.hasBackground
            ? _t("Previous view")
            : _t("Home Menu");
    },

    /** The current app's icon, shown before its name. */
    get modernBrandIcon() {
        return iconSource(this.currentApp?.webIconData) || null;
    },

    onModernHomeToggle() {
        this.modernHomeMenu.toggle();
    },

    /**
     * Mobile sidebar: "All Apps" opens the full-screen home menu.
     * Replaces Odoo's method on purpose: super would open Odoo's own app list.
     */
    onAllAppsBtnClick() {
        this._closeAppMenuSidebar();
        this.modernHomeMenu.open();
    },
});
