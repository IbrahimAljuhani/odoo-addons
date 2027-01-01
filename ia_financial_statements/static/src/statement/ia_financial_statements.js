// Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
// Financial statements screen. The server computes and formats every figure and label of the five
// statements in one call (ia.financial.statement.get_report); this component shows one statement at a
// time, the checks, and the accounts behind a line.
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

export class IaFinancialStatements extends Component {
    static template = "ia_financial_statements.Statements";
    // a path of its own: the URL then reads /odoo/ia-financial-statements?date_from=..., and Odoo hands that state
    // back as params on a reload (an action id alone reloads the defaults: fs20, 2027-01-01)
    static path = "ia-financial-statements";
    // the breadcrumb name Odoo gives this screen when it rebuilds the breadcrumbs from the URL (a reload
    // on a screen opened from here): without it the breadcrumb read "Untitled"
    static displayName = _t("Financial Statements");
    static components = { ControlPanel, DateTimeInput };

    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.keepLast = new KeepLast();
        this.actionService = useService("action");
        // params come from the menu action or from the URL after a reload
        const params = this.props.action.params || {};
        this.state = proxy({
            data: null,
            unfolded: {},
            options: {
                statement: params.statement || "balance_sheet",
                date_from: params.date_from || false,
                date_to: params.date_to || false,
                comparative: params.comparative !== false,
                rounding: params.rounding || "units",
                posted_only: true,
            },
        });
        onWillStart(() => this.load());
    }

    async load() {
        // only the answer to the last change of the filters is shown
        const data = await this.keepLast.add(
            this.orm.call("ia.financial.statement", "get_report", [this.state.options])
        );
        const { statement, date_from, date_to, comparative, rounding, posted_only } = data.options;
        Object.assign(this.state.options, { statement, date_from, date_to, comparative, rounding, posted_only });
        this.state.data = data;
        this.keepInUrl();
    }

    keepInUrl() {
        const o = this.state.options;
        this.props.updateActionState?.({ statement: o.statement, date_from: o.date_from, date_to: o.date_to });
        // opened from its address (a reload, a link) the action has no name: the breadcrumb said "Untitled"
        if (!this.props.action.name) {
            this.env.config?.setDisplayName?.(this.state.data.labels.title);
        }
    }

    get data() {
        return this.state.data;
    }

    get statement() {
        return this.data.statements.find((s) => s.key === this.state.options.statement);
    }

    get periods() {
        return this.state.options.comparative ? ["current", "prior"] : ["current"];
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

    showStatement(key) {
        // all five statements are already loaded: switching does not ask the server again
        this.state.options.statement = key;
        this.keepInUrl();
    }

    // lines -----------------------------------------------------------------
    toggleLine(row) {
        if (row.accounts.length) {
            this.state.unfolded[row.code] = !this.state.unfolded[row.code];
        }
    }

    openLedger(account) {
        if (!account.account_id) {
            return;
        }
        const o = this.state.options;
        return this.actionService.doAction({
            type: "ir.actions.client",
            tag: "ia_account_report",
            name: `${account.code} ${account.name}`,
            params: {
                report: "general_ledger",
                account_id: account.account_id,
                date_from: o.date_from,
                date_to: o.date_to,
                posted_only: o.posted_only,
                include_closing: o.statement === "balance_sheet",
            },
        });
    }

    openMapping() {
        return this.actionService.doAction("ia_financial_statements.action_ia_fs_account_map");
    }

    // export ----------------------------------------------------------------
    async printPdf() {
        const action = await this.orm.call("ia.financial.statement", "action_print_pdf", [this.state.options]);
        return this.actionService.doAction(action);
    }

    exportXlsx() {
        return download({
            url: "/ia_financial_statements/xlsx",
            data: { options: JSON.stringify(this.state.options) },
        });
    }
}

registry.category("actions").add("ia_financial_statements", IaFinancialStatements);
