// Copyright 2026 Ibrahim Aljuhani <info@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import {
    Component,
    onMounted,
    onPatched,
    onWillUnmount,
    proxy,
    signal,
    useListener,
    usePlugin,
} from "@odoo/owl";
import { OfflinePlugin } from "@web/core/offline/offline_plugin";
import { _t } from "@web/core/l10n/translation";
import { localization } from "@web/core/l10n/localization";
import { useHotkey } from "@web/core/hotkeys/hotkey_hook";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { fuzzyLookup } from "@web/core/utils/search";
import { useSortable } from "@web/core/utils/sortable_owl";
import { computeAppsAndMenuItems, reorderApps } from "@web/webclient/menus/menu_helpers";
import { iconSource } from "../core/icon";

const MAX_RESULTS = 40;
// How long an icon must be held before it can be moved (mouse / finger).
const HOLD_DELAY = 300;
const TOUCH_HOLD_DELAY = 400;

/**
 * The full-screen home menu. It is shown as the "menu" client action (see
 * home_menu_service.js), so it is mounted exactly while it is visible.
 */
export class ModernHomeMenu extends Component {
    static template = "web_modern_ui.HomeMenu";

    search = signal.ref();
    grid = signal.ref();
    offline = usePlugin(OfflinePlugin);

    setup() {
        this.menuService = useService("menu");
        this.homeMenu = useService("modern_home_menu");
        this.ui = useService("ui");
        this.shareTarget = useService("share_target");
        this.state = proxy({
            query: "",
            focusedIndex: null,
            dropping: false, // files are dragged over the home menu
            order: Array.isArray(user.settings.modern_ui_app_order)
                ? user.settings.modern_ui_app_order
                : [],
        });
        this.holdTimer = null;
        this.skipNextClick = false;
        this.dragDepth = 0;

        // The search box is hidden until the user types: keep the cursor in it.
        onMounted(() => {
            if (!this.ui.isSmall) {
                this.search()?.focus();
            }
        });
        onWillUnmount(() => this.endHold());

        // Keep the focused icon or result on screen while moving with the keyboard.
        let shownIndex = null;
        onPatched(() => {
            if (this.state.focusedIndex !== shownIndex) {
                shownIndex = this.state.focusedIndex;
                document
                    .querySelector(".o_mui_home .o_mui_focused")
                    ?.scrollIntoView({ block: "nearest" });
            }
        });

        // Escape goes through Odoo's hotkey service: some apps add their own
        // global Escape (the Website app does) and the service then stops the
        // key before any other listener. The newest registration wins, so the
        // home menu's own Escape comes first while it is shown; a dialog or an
        // open dropdown, registered later, still takes it before us.
        useHotkey("escape", () => this.onEscape(), { bypassEditableProtection: true });

        // Keys work wherever the focus is (not only in the search box).
        useListener(window, "keydown", (ev) => this.onWindowKeydown(ev));
        useListener(window, "pointerup", () => this.endHold());
        useListener(window, "pointercancel", () => this.endHold());

        useSortable({
            ref: this.grid,
            elements: ".o_mui_app",
            enable: () => !this.state.query,
            cursor: "move",
            delay: HOLD_DELAY,
            touchDelay: TOUCH_HOLD_DELAY,
            placeholderClasses: ["o_mui_drop_slot"],
            onDrop: (params) => this.onAppDrop(params),
        });
    }

    // ------------------------------------------------------------------ data

    get apps() {
        const { apps } = computeAppsAndMenuItems(this.menuService.getMenuAsTree("root"));
        reorderApps(apps, this.state.order);
        return apps;
    }

    /** Apps and menus that match the search, apps first. */
    get results() {
        const query = this.state.query.trim();
        if (!query) {
            return [];
        }
        const { apps, menuItems } = computeAppsAndMenuItems(this.menuService.getMenuAsTree("root"));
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

    /** Offline, only the apps already opened on this device can be shown. */
    isAvailable(item) {
        return (
            !this.offline.isOffline() ||
            !item.actionID ||
            this.offline.isAvailableOffline(item.actionID)
        );
    }

    /** Files can be dropped on the home menu when an app can take them. */
    get canDropFiles() {
        return Boolean(this.shareTarget.hasShareTargetItems);
    }

    get dropLabel() {
        return _t("Drop files here");
    }

    // --------------------------------------------------------------- actions

    openItem(item) {
        if (item && this.isAvailable(item)) {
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

    onInput(ev) {
        this.state.query = ev.target.value;
        this.state.focusedIndex = this.state.query.trim() ? 0 : null;
    }

    // ------------------------------------------- drop files to send to an app

    /** Only files from the computer: a dragged link or text is not shared. */
    hasFiles(ev) {
        return this.canDropFiles && Boolean(ev.dataTransfer?.types.includes("Files"));
    }

    onDragEnter(ev) {
        if (!this.hasFiles(ev)) {
            return;
        }
        ev.preventDefault();
        this.dragDepth++;
        this.state.dropping = true;
    }

    onDragOver(ev) {
        if (this.hasFiles(ev)) {
            ev.preventDefault();
            ev.dataTransfer.dropEffect = "copy";
        }
    }

    onDragLeave(ev) {
        if (!this.hasFiles(ev)) {
            return;
        }
        this.dragDepth = Math.max(this.dragDepth - 1, 0);
        if (!this.dragDepth) {
            this.state.dropping = false;
        }
    }

    /** Odoo's own share window asks which app gets the files. */
    onDrop(ev) {
        if (!this.hasFiles(ev)) {
            return;
        }
        ev.preventDefault();
        this.dragDepth = 0;
        this.state.dropping = false;
        const files = [...ev.dataTransfer.files];
        if (files.length) {
            this.shareTarget.display(files);
        }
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
            this.grid()?.classList.add("o_mui_arranging");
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
        const grid = this.grid();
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
        const grid = this.grid();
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
        if (ev.key.length === 1 && this.search() && target !== this.search()) {
            this.search().focus();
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
    onAppDrop({ element, previous }) {
        this.endHold();
        const order = this.apps.map((app) => app.xmlid);
        const moved = element.dataset.menuXmlid;
        order.splice(order.indexOf(moved), 1);
        const index = previous ? order.indexOf(previous.dataset.menuXmlid) + 1 : 0;
        order.splice(index, 0, moved);
        this.state.order = order;
        user.setUserSettings("modern_ui_app_order", order);
    }
}
