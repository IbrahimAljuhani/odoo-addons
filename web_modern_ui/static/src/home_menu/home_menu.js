/** @odoo-module **/
// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import {
    Component,
    onMounted,
    onWillUnmount,
    useEffect,
    useExternalListener,
    useRef,
    useState,
} from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { localization } from "@web/core/l10n/localization";
import { useHotkey } from "@web/core/hotkeys/hotkey_hook";
import { useService } from "@web/core/utils/hooks";
import { fuzzyLookup } from "@web/core/utils/search";
import { useSortable } from "@web/core/utils/sortable_owl";
import { computeAppsAndMenuItems, reorderApps } from "@web/webclient/menus/menu_helpers";
import { iconSource } from "../core/icon";

const MAX_RESULTS = 40;
// How long an icon must be held before it can be moved (mouse / finger).
const HOLD_DELAY = 300;
// Odoo 17 uses one delay for mouse and finger.
const TOUCH_HOLD_DELAY = HOLD_DELAY;

/**
 * The full-screen home menu. It is shown as the "menu" client action (see
 * home_menu_service.js), so it is mounted exactly while it is visible.
 */
export class ModernHomeMenu extends Component {
    static template = "web_modern_ui.HomeMenu";
    static props = {};

    setup() {
        this.menuService = useService("menu");
        this.homeMenu = useService("modern_home_menu");
        this.ui = useService("ui");
        this.user = useService("user");
        this.home = useState(this.homeMenu.state);
        this.state = useState({
            query: "",
            focusedIndex: null,
            order: Array.isArray(this.user.settings?.modern_ui_app_order)
                ? this.user.settings.modern_ui_app_order
                : [],
        });
        this.searchRef = useRef("search");
        this.gridRef = useRef("grid");
        this.holdTimer = null;
        this.skipNextClick = false;

        // The search box is hidden until the user types: keep the cursor in it.
        onMounted(() => {
            if (!this.ui.isSmall) {
                this.searchRef.el?.focus();
            }
        });
        onWillUnmount(() => this.endHold());

        // Keep the focused icon or result on screen while moving with the keyboard.
        useEffect(
            () => {
                document
                    .querySelector(".o_mui_home .o_mui_focused")
                    ?.scrollIntoView({ block: "nearest" });
            },
            () => [this.state.focusedIndex]
        );

        // Escape goes through Odoo's hotkey service: some apps add their own
        // global Escape (the Website app does) and the service then stops the
        // key before any other listener. The newest registration wins, so the
        // home menu's own Escape comes first while it is shown; a dialog or an
        // open dropdown, registered later, still takes it before us.
        useHotkey("escape", () => this.onEscape(), { bypassEditableProtection: true });

        // Keys work wherever the focus is (not only in the search box).
        useExternalListener(window, "keydown", (ev) => this.onWindowKeydown(ev));
        useExternalListener(window, "pointerup", () => this.endHold());
        useExternalListener(window, "pointercancel", () => this.endHold());

        useSortable({
            ref: this.gridRef,
            elements: ".o_mui_app",
            enable: () => !this.state.query,
            cursor: "move",
            delay: HOLD_DELAY,
            placeholderClasses: ["o_mui_drop_slot"],
            onDrop: (params) => this.onDrop(params),
        });
    }

    // ------------------------------------------------------------------ data

    /**
     * Odoo 17's helper gives no link, and points apps without an icon to an
     * Enterprise image. Add the link the navbar uses, and drop that image: the
     * template then draws its own placeholder icon.
     */
    computeItems() {
        const { apps, menuItems } = computeAppsAndMenuItems(this.menuService.getMenuAsTree("root"));
        for (const item of [...apps, ...menuItems]) {
            const parts = [`menu_id=${item.id}`];
            if (item.actionID) {
                parts.push(`action=${item.actionID}`);
            }
            item.href = "/web#" + parts.join("&");
            if (item.webIconData?.startsWith("/web_enterprise/")) {
                delete item.webIconData;
            }
        }
        return { apps, menuItems };
    }

    get apps() {
        const { apps } = this.computeItems();
        reorderApps(apps, this.state.order);
        return apps;
    }

    /** Apps and menus that match the search, apps first. */
    get results() {
        const query = this.state.query.trim();
        if (!query) {
            return [];
        }
        const { apps, menuItems } = this.computeItems();
        const appById = Object.fromEntries(apps.map((app) => [app.id, app]));
        const matchedApps = fuzzyLookup(query, apps, (app) => app.label);
        const matchedMenus = fuzzyLookup(query, menuItems, (item) =>
            item.parents ? `${item.parents} / ${item.label}` : item.label
        );
        return [...matchedApps, ...matchedMenus].slice(0, MAX_RESULTS).map((item) => ({
            ...item,
            icon: item.appID === item.id ? item : appById[item.appID],
        }));
    }

    get visibleItems() {
        return this.state.query.trim() ? this.results : this.apps;
    }

    /** On phones (no keyboard) the search box is always shown. */
    get showSearch() {
        return this.ui.isSmall || Boolean(this.state.query);
    }

    get placeholder() {
        return _t("Search...");
    }

    iconSrc(item) {
        return iconSource(item?.webIconData);
    }

    // --------------------------------------------------------------- actions

    openItem(item) {
        if (item) {
            // Opening an app replaces the home menu (and its place in the history).
            return this.menuService.selectMenu(item.id);
        }
    }

    onItemClick(ev, item) {
        if (this.skipNextClick) {
            // The icon was held to be moved, not clicked.
            ev.preventDefault();
            this.skipNextClick = false;
            return;
        }
        // Ctrl/Cmd/middle click keeps the browser behaviour: open in a new tab.
        if (ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button === 1) {
            return;
        }
        ev.preventDefault();
        this.openItem(item);
    }

    onInput() {
        this.state.focusedIndex = this.state.query.trim() ? 0 : null;
    }

    // ------------------------------------------------- hold to move an icon

    /** Holding an icon lifts it, and the other icons wiggle: they can be moved. */
    onAppPointerDown(ev) {
        this.endHold();
        this.skipNextClick = false;
        this.lastPointerType = ev.pointerType;
        if (ev.button !== 0 || this.state.query) {
            return;
        }
        const tile = ev.currentTarget;
        const delay = ev.pointerType === "touch" ? TOUCH_HOLD_DELAY : HOLD_DELAY;
        this.holdTimer = setTimeout(() => {
            this.holdTimer = null;
            tile.classList.add("o_mui_lifted");
            this.gridRef.el?.classList.add("o_mui_arranging");
            this.skipNextClick = true;
        }, delay);
    }

    /**
     * A long press on a phone opens the browser's link menu ("Open in new tab"...),
     * which would hide the icon being moved. A right click with a mouse keeps it.
     */
    onAppContextMenu(ev) {
        if (this.lastPointerType === "touch") {
            ev.preventDefault();
        }
    }

    endHold() {
        clearTimeout(this.holdTimer);
        this.holdTimer = null;
        const grid = this.gridRef.el;
        if (grid) {
            grid.classList.remove("o_mui_arranging");
            for (const tile of grid.querySelectorAll(".o_mui_lifted")) {
                tile.classList.remove("o_mui_lifted");
            }
        }
    }

    // -------------------------------------------------------------- keyboard

    /** Number of tiles per row in the app grid (1 for the result list). */
    get columns() {
        const grid = this.gridRef.el;
        if (this.state.query.trim() || !grid || !grid.children.length) {
            return 1;
        }
        const firstTop = grid.children[0].offsetTop;
        let count = 0;
        for (const tile of grid.children) {
            if (tile.offsetTop !== firstTop) {
                break;
            }
            count++;
        }
        return Math.max(count, 1);
    }

    onWindowKeydown(ev) {
        if (ev.defaultPrevented || ev.altKey || ev.ctrlKey || ev.metaKey) {
            return;
        }
        const target = ev.target;
        const inHome = target instanceof Element && target.closest(".o_mui_home");
        const editable =
            target instanceof Element && target.closest("input, textarea, [contenteditable]");
        // Leave other fields and open dialogs alone.
        if ((editable && !inHome) || document.querySelector(".modal.show, .o_dialog")) {
            return;
        }
        // A letter typed anywhere goes to the (hidden) search box.
        if (ev.key.length === 1 && this.searchRef.el && target !== this.searchRef.el) {
            this.searchRef.el.focus();
            return;
        }
        // Enter, Escape, Tab and the arrows move in the home menu only when the
        // focus is in it (or nowhere): a focused navbar button or an open
        // dropdown keeps its own keyboard behaviour.
        if (inHome || target === document.body || target === document.documentElement) {
            this.onKeydown(ev);
        }
    }

    /** Escape clears the search, or goes back to the open app. */
    onEscape() {
        if (this.state.query) {
            this.state.query = "";
            this.state.focusedIndex = null;
        } else {
            this.homeMenu.close();
        }
    }

    onKeydown(ev) {
        const items = this.visibleItems;
        const searching = Boolean(this.state.query.trim());
        const current = this.state.focusedIndex;
        const isRtl = localization.direction === "rtl";
        let step = 0;
        switch (ev.key) {
            case "Escape":
                ev.preventDefault();
                this.onEscape();
                return;
            case "Enter":
                if (items.length) {
                    ev.preventDefault();
                    this.openItem(items[current ?? 0]);
                }
                return;
            case "Tab":
                // Tab / Shift+Tab: next / previous, going round at the ends.
                if (!items.length) {
                    return;
                }
                ev.preventDefault();
                this.state.focusedIndex =
                    current === null
                        ? ev.shiftKey ? items.length - 1 : 0
                        : (current + (ev.shiftKey ? -1 : 1) + items.length) % items.length;
                return;
            case "ArrowDown":
                step = this.columns;
                break;
            case "ArrowUp":
                step = -this.columns;
                break;
            case "ArrowRight":
                if (searching) {
                    return;
                }
                step = isRtl ? -1 : 1;
                break;
            case "ArrowLeft":
                if (searching) {
                    return;
                }
                step = isRtl ? 1 : -1;
                break;
            default:
                return;
        }
        if (!items.length) {
            return;
        }
        ev.preventDefault();
        if (current === null) {
            this.state.focusedIndex = 0;
            return;
        }
        const next = current + step;
        if (next >= 0 && next < items.length) {
            this.state.focusedIndex = next;
        }
    }

    /** Drag-and-drop: move the app after its new previous neighbour, then save. */
    onDrop({ element, previous }) {
        this.endHold();
        const order = this.apps.map((app) => app.xmlid);
        const moved = element.dataset.menuXmlid;
        order.splice(order.indexOf(moved), 1);
        const index = previous ? order.indexOf(previous.dataset.menuXmlid) + 1 : 0;
        order.splice(index, 0, moved);
        this.state.order = order;
        this.user.setUserSettings("modern_ui_app_order", order);
    }
}
