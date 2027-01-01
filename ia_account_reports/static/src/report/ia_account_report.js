// Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
// Trial Balance and General Ledger screen. The server computes and formats every figure and label
// (ia.account.report.get_report); this component only lays them out and keeps the filters.
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { DateTimeInput } from "@web/core/datetime/datetime_input";
import { deserializeDate, serializeDate } from "@web/core/l10n/dates";
import { KeepLast } from "@web/core/utils/concurrency";
import { useService } from "@web/core/utils/hooks";
import { download } from "@web/core/network/download";
import { ControlPanel } from "@web/search/control_panel/control_panel";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

import { Component, onWillStart, proxy, useProps } from "@odoo/owl";

export class IaAccountReport extends Component {
    static template = "ia_account_reports.Report";
    // a path of its own: the URL then reads /odoo/ia-account-reports?date_from=..., and Odoo hands that state
    // back as params on a reload (an action id alone reloads the defaults: fs20, 2027-01-01)
    static path = "ia-account-reports";
    // the breadcrumb name Odoo gives this screen when it rebuilds the breadcrumbs from the URL (a reload
    // on a screen opened from here): without it the breadcrumb read "Untitled"
    static displayName = _t("Accounting Reports");
    static components = { ControlPanel, DateTimeInput };

    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.keepLast = new KeepLast();
        this.actionService = useService("action");
        // params come from the menu action, from openLedger, or from the URL after a reload
        // (the router hands its state over as params: see load(), updateActionState).
        const params = this.props.action.params || {};
        const accountId = parseInt(params.account_id) || false;
        this.state = proxy({
            data: null,
            folded: {},
            options: {
                report: params.report || "trial_balance",
                date_from: params.date_from || false,
                date_to: params.date_to || false,
                posted_only: params.posted_only !== false,
                include_closing: !!params.include_closing,
                journal_ids: params.journal_ids || [],
                group_by: params.group_by || "type",
                show_zero: !!params.show_zero,
                show_balance: !!params.show_balance,
                account_id: accountId,
                unfolded_ids: accountId ? [accountId] : [],
                unfold_all: false,
            },
        });
        onWillStart(() => this.load());
    }

    async load() {
        // only the answer to the last change of the filters is shown
        const data = await this.keepLast.add(
            this.orm.call("ia.account.report", "get_report", [this.state.options])
        );
        Object.assign(this.state.options, data.options);
        this.state.data = data;
        this.keepInUrl();
    }

    /** Put the report, the dates and the account in the URL, so a reload (F5) or a link reopens
     * the same report with its breadcrumb name. */
    keepInUrl() {
        const o = this.state.options;
        const state = { report: o.report, date_from: o.date_from, date_to: o.date_to };
        if (o.account_id) {
            state.account_id = o.account_id;
        }
        this.props.updateActionState?.(state);
        if (!this.props.action.name) {
            const row = o.account_id && this.data.accounts?.[0]?.row;
            this.env.config?.setDisplayName?.(row ? `${row.code} ${row.name}` : this.data.title);
        }
    }

    get data() {
        return this.state.data;
    }

    get isTrialBalance() {
        return this.state.options.report === "trial_balance";
    }

    // filters ---------------------------------------------------------------
    setOption(name, value) {
        this.state.options[name] = value;
        return this.load();
    }

    /** The options keep the dates as "YYYY-MM-DD"; Odoo's date picker works with luxon dates and shows
     * them in the date format and digits of the user's language, like every other date in Odoo (the
     * browser's own date field followed the
     * device, Arabic-Indic digits even in English). */
    dateValue(name) {
        return this.state.options[name] ? deserializeDate(this.state.options[name]) : false;
    }

    onDate(name, date) {
        return this.setOption(name, date ? serializeDate(date) : false);
    }

    toggleJournal(journalId) {
        const ids = new Set(this.state.options.journal_ids);
        ids.has(journalId) ? ids.delete(journalId) : ids.add(journalId);
        return this.setOption("journal_ids", [...ids]);
    }

    // folding ---------------------------------------------------------------
    toggleGroup(key) {
        this.state.folded[key] = !this.state.folded[key];
    }

    toggleAccount(accountId) {
        const ids = new Set(this.state.options.unfolded_ids);
        ids.has(accountId) ? ids.delete(accountId) : ids.add(accountId);
        return this.setOption("unfolded_ids", [...ids]);
    }

    isUnfolded(accountId) {
        return this.state.options.unfold_all || this.state.options.unfolded_ids.includes(accountId);
    }

    // navigation ------------------------------------------------------------
    openLedger(row) {
        if (!row.account_id) {
            return;
        }
        const o = this.state.options;
        return this.actionService.doAction({
            type: "ir.actions.client",
            tag: "ia_account_report",
            name: `${row.code} ${row.name}`,
            params: {
                report: "general_ledger",
                account_id: row.account_id,
                date_from: o.date_from,
                date_to: o.date_to,
                posted_only: o.posted_only,
                include_closing: o.include_closing,
                journal_ids: o.journal_ids,
            },
        });
    }

    openMove(line) {
        return this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "account.move",
            res_id: line.move_id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    // export ----------------------------------------------------------------
    async printPdf() {
        const action = await this.orm.call("ia.account.report", "action_print_pdf", [this.state.options]);
        return this.actionService.doAction(action);
    }

    exportXlsx() {
        return download({
            url: "/ia_account_reports/xlsx",
            data: { options: JSON.stringify(this.state.options) },
        });
    }
}

registry.category("actions").add("ia_account_report", IaAccountReport);
