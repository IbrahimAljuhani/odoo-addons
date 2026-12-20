/** @odoo-module **/
// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

import { Component, onMounted, onWillUnmount, reactive, xml } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { Mutex } from "@web/core/utils/concurrency";
import {
    ControllerNotFoundError,
    standardActionServiceProps,
} from "@web/webclient/actions/action_service";
import { ModernHomeMenu } from "./home_menu";

/**
 * The Community web client already treats a client action with this tag as
 * "the home screen": its address is /web#action=menu and it never shows in the breadcrumbs.
 * Showing the home menu as that action gives it a real place in the browser
 * history, so the Back button leads back to it.
 */
const HOME_ACTION_TAG = "menu";

export const modernHomeMenuService = {
    dependencies: ["action"],
    start(env, { action }) {
        const state = reactive({
            isOpen: false, // the home menu is the current screen
            hasBackground: false, // an app is open behind it, so "back" can return to it
        });
        const mutex = new Mutex();

        function setShown(isOpen, hasBackground = false) {
            state.isOpen = isOpen;
            state.hasBackground = hasBackground;
            document.body.classList.toggle("o_mui_home_open", isOpen);
        }

        class ModernHomeMenuAction extends Component {
            static template = xml`<ModernHomeMenu/>`;
            static components = { ModernHomeMenu };
            static props = { ...standardActionServiceProps };
            static displayName = _t("Home Menu");

            setup() {
                onMounted(() => setShown(true, this.env.config.breadcrumbs.length > 0));
                onWillUnmount(() => setShown(false));
            }
        }

        const actions = registry.category("actions");
        if (!actions.contains(HOME_ACTION_TAG)) {
            actions.add(HOME_ACTION_TAG, ModernHomeMenuAction);
        }

        /** Show (true), hide (false) or switch (undefined) the home menu. */
        function toggle(show) {
            return mutex.exec(async () => {
                show = show === undefined ? !state.isOpen : Boolean(show);
                if (show === state.isOpen) {
                    return;
                }
                if (show) {
                    await action.doAction(HOME_ACTION_TAG);
                    await new Promise((resolve) => setTimeout(resolve));
                    return;
                }
                try {
                    await action.restore();
                } catch (error) {
                    // Nothing behind the home menu: stay on it.
                    if (!(error instanceof ControllerNotFoundError)) {
                        throw error;
                    }
                }
                // Odoo 17 writes the address (#action=...) a moment later: wait
                // for it, so a quick second toggle does not see the old one.
                await new Promise((resolve) => setTimeout(resolve));
            });
        }

        return {
            state,
            toggle,
            open: () => toggle(true),
            close: () => toggle(false),
        };
    },
};

registry.category("services").add("modern_home_menu", modernHomeMenuService);
