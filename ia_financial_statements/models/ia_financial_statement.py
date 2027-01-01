# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The five financial statements, computed from the posted journal items.

It reuses the engine of ia_account_reports (domain, sums, fiscal year, formatting) by inheriting its
abstract model under a new name: the Trial Balance and the General Ledger are not changed.

One computation feeds the screen, the PDF and the Excel file: `_fs_compute(options)` returns plain
data (numbers, translated labels) for all five statements of the current and the prior period.

Rules:
- statement of financial position: balances at the end date, closing entries included; every
  income and expense account adds to retained earnings, so the statement balances whether or not
  the year was closed;
- profit or loss and other comprehensive income: movements of the period, closing entries left out;
- cash flows (indirect): the profit, then the change of every other line of the statement of
  financial position between the two dates, each in its activity; cash at the end must equal the
  cash of the statement of financial position (a check);
- changes in equity: the equity lines at both dates, with the profit, other comprehensive income,
  transfers to the statutory reserve and dividends of the period, the rest as other changes.
"""
import csv
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import file_open
from odoo.tools.misc import formatLang

from . import statement_lines as sl

ROUNDING = ("units", "thousands")
# income and expense accounts: their movements make the profit; their balances end in retained earnings
PL_GROUPS = ("income", "expense")


class IaFinancialStatement(models.AbstractModel):
    _name = "ia.financial.statement"
    _inherit = "ia.account.report"
    _description = "Financial Statements"

    # ------------------------------------------------------------------ public (RPC)
    @api.model
    def get_report(self, options):
        """All five statements for the screen. `options` comes from the browser: it is checked field
        by field in `_fs_options` and only used to build domains of our own."""
        return self._fs_compute(self._fs_options(options))

    @api.model
    def action_print_pdf(self, options):
        options = self._fs_options(options)
        data = {"options": self._fs_options_out(options)}
        return self.env.ref("ia_financial_statements.action_report_ia_financial_statements").report_action(
            None, data=data, config=False)

    # ------------------------------------------------------------------ options
    @api.model
    def _fs_options(self, options):
        options = dict(options or {})
        company = self.env.company
        fy = self._ia_fiscal_year(company, fields.Date.context_today(self))

        def to_date(value, default):
            if not value:
                return default
            try:
                return fields.Date.to_date(value)
            except (TypeError, ValueError):
                raise UserError(_("The date %s is not valid.", value))

        date_from = to_date(options.get("date_from"), fy[0])
        date_to = to_date(options.get("date_to"), fy[1])
        if date_from > date_to:
            raise UserError(_("The start date must be on or before the end date."))
        # the prior period: the fiscal year before when the period is a whole fiscal year, otherwise
        # the same dates one year earlier
        if (date_from, date_to) == self._ia_fiscal_year(company, date_from):
            prior = self._ia_fiscal_year(company, date_from - timedelta(days=1))
        else:
            prior = (date_from - relativedelta(years=1), date_to - relativedelta(years=1))
        return {
            "statement": options.get("statement") if options.get("statement") in sl.STATEMENTS else "balance_sheet",
            "date_from": date_from,
            "date_to": date_to,
            "prior_from": prior[0],
            "prior_to": prior[1],
            "comparative": options.get("comparative", True) is not False,
            "rounding": options.get("rounding") if options.get("rounding") in ROUNDING else "units",
            "posted_only": options.get("posted_only", True) is not False,
        }

    def _fs_options_out(self, options):
        return {k: fields.Date.to_string(v) if k in ("date_from", "date_to", "prior_from", "prior_to") else v
                for k, v in options.items()}

    # ------------------------------------------------------------------ account to line
    def _fs_default_map(self):
        """{(template id, code): line} of the company's chart default map. Only the Saudi chart has one."""
        rows = {}
        if self.env.company.chart_template != "sa":
            return rows
        with file_open("ia_financial_statements/maps/default_map_sa.csv", "r") as f:
            for row in csv.DictReader(f):
                rows[(row["template_id"], row["code"])] = row["line"]
        return rows

    def _fs_default_depreciation(self):
        """{(template id, code)} of the accounts the default map marks as depreciation or amortisation
        while the chart gives them a plain expense type (Odoo 18's Saudi chart: 400064-400066;
        18-19: 400063, 400070). The cash flows add them back like the "Depreciation" type."""
        if self.env.company.chart_template != "sa":
            return set()
        with file_open("ia_financial_statements/maps/default_map_sa.csv", "r") as f:
            return {(row["template_id"], row["code"]) for row in csv.DictReader(f) if row.get("depreciation")}

    def _fs_template_ids(self, accounts):
        """{account id: chart template id} of the accounts a chart template made."""
        # sudo: internal users cannot read ir.model.data; only the names of the xmlids of accounts the
        # user has already read are used, to know which chart template made each account
        data = self.env["ir.model.data"].sudo().search([
            ("model", "=", "account.account"), ("module", "=", "account"), ("res_id", "in", accounts.ids)])
        out = {}
        for xmlid in data:
            prefix, _sep, template_id = xmlid.name.partition("_")
            if prefix.isdigit():
                out[xmlid.res_id] = template_id
        return out

    def _fs_depreciation_ids(self, accounts, lines):
        """Accounts whose movement is depreciation: the "Depreciation" type, or an account the default
        map placed and marks as depreciation (and the accountant did not map elsewhere)."""
        out = set(accounts.filtered(lambda a: a.account_type == "expense_depreciation").ids)
        marked = self._fs_default_depreciation()
        if marked:
            template = self._fs_template_ids(accounts)
            out |= {acc.id for acc in accounts if lines.get(acc.id, (None, None))[1] == "default"
                    and (template.get(acc.id), acc.code) in marked}
        return out

    def _fs_account_lines(self, accounts):
        """{account id: (line, source)} for `accounts`. Source: "manual" (the accountant's mapping),
        "default" (template id AND code match the chart's default map), "liquidity" (a payment
        account of a bank or cash journal: cash), "type" (the account type,
        sure), "check" (the account type, to be checked by the accountant)."""
        company = self.env.company
        manual = {m.account_id.id: m.line for m in self.env["ia.fs.account.map"].search([
            ("company_id", "=", company.id), ("account_id", "in", accounts.ids)])}
        default = {}
        default_map = self._fs_default_map()
        if default_map:
            default = self._fs_template_ids(accounts)
            default = {
                acc.id: default_map.get((default[acc.id], acc.code))
                for acc in accounts if acc.id in default
            }
        # The payment accounts of the bank and cash journals (Outstanding Receipts / Payments) hold money
        # paid in or out that the bank statement has not matched yet: cash, as Odoo's own cash flow
        # statement counts them (stm19, 2027-01-01: 667,000 of payments sat in "other current assets").
        liquidity = set(self.env["account.payment.method.line"].search([
            ("journal_id.type", "in", ("bank", "cash")), ("journal_id.company_id", "=", company.id),
            ("payment_account_id", "in", accounts.ids)]).payment_account_id.ids)
        # a payment method without an account of its own posts to the company's outstanding accounts
        # (account.payment _get_outstanding_account): stm18 / stm19 kept 667,000 out of cash without them
        chart = self.env["account.chart.template"]
        for xmlid in ("account_journal_payment_debit_account_id", "account_journal_payment_credit_account_id"):
            outstanding = chart.ref(xmlid, raise_if_not_found=False)
            if outstanding and outstanding.id in accounts.ids:
                liquidity.add(outstanding.id)
        out = {}
        for account in accounts:
            pl_account = account.internal_group in PL_GROUPS
            allowed = sl.PL_TARGETS if pl_account else sl.BS_TARGETS
            line = manual.get(account.id)
            if line in allowed:
                out[account.id] = (line, "manual")
                continue
            line = default.get(account.id)
            if line in allowed:
                out[account.id] = (line, "default")
                continue
            if account.id in liquidity:
                out[account.id] = ("CashAndBankBalances", "liquidity")
                continue
            line, sure = sl.TYPE_FALLBACK.get(account.account_type, (None, False))
            if line is None:  # off balance: in no statement
                continue
            out[account.id] = (line, "type" if sure else "check")
        return out

    # ------------------------------------------------------------------ compute
    def _fs_compute(self, options):
        company = self.env.company
        currency = company.currency_id
        base = {"posted_only": options["posted_only"], "journal_ids": [], "include_closing": True}
        no_closing = {**base, "include_closing": False}
        balances = {}

        def balance_at(day):
            if day not in balances:
                balances[day] = self._ia_sums(self._ia_domain(base, date_to=day))
            return balances[day]

        periods = [("current", options["date_from"], options["date_to"])]
        if options["comparative"]:
            periods.append(("prior", options["prior_from"], options["prior_to"]))
        raw = {}
        for key, date_from, date_to in periods:
            raw[key] = {
                "open": balance_at(date_from - timedelta(days=1)),
                "close": balance_at(date_to),
                "move": self._ia_sums(self._ia_domain(no_closing, date_from, date_to)),
            }
        account_ids = set()
        for r in raw.values():
            for sums in r.values():
                account_ids |= set(sums)
        accounts = self.env["account.account"].browse(account_ids)
        lines = self._fs_account_lines(accounts)

        depreciation_ids = self._fs_depreciation_ids(accounts, lines)
        values = {key: self._fs_period_values(raw[key], accounts, lines, depreciation_ids) for key in raw}
        data = {
            "company": company.name,
            "currency": currency.name,
            "options": self._fs_options_out(options),
            "labels": self._fs_labels(options, currency),
            "statements": [],
            "checks": self._fs_checks(values, raw, accounts, lines, options, currency),
        }
        for key, (title, rows) in sl.STATEMENTS.items():
            entry = {"key": key, "title": self.env._(title)}
            if key == "equity":
                entry["equity"] = self._fs_equity_table(values, currency, options)
            else:
                entry["rows"] = self._fs_rows(key, rows, values, raw, accounts, lines, currency, options)
            data["statements"].append(entry)
        return data

    def _fs_period_values(self, raw, accounts, lines, depreciation_ids=()):
        """{code: amount} of every line of every statement for one period, each shown the way the
        statement shows it (assets and expenses debit positive, the others credit positive)."""
        bs_open, bs_close = {}, {}
        pl, oci = {}, {}
        dividends = reserve_move = depreciation = 0.0
        for account in accounts:
            line, _source = lines.get(account.id, (None, None))
            if line is None:
                continue
            pl_account = account.internal_group in PL_GROUPS
            if pl_account:
                bs_line = "RetainedEarningsAccumulatedLosses"
            elif line in sl.OCI_LINES:
                bs_line = "OtherComponentsOfEquity"
            elif line == sl.DIVIDENDS:
                bs_line = "RetainedEarningsAccumulatedLosses"
            else:
                bs_line = line
            for target, sums in ((bs_open, raw["open"]), (bs_close, raw["close"])):
                target[bs_line] = target.get(bs_line, 0.0) + sums.get(account.id, (0.0, 0.0, 0.0))[2]
            move = raw["move"].get(account.id, (0.0, 0.0, 0.0))[2]
            if pl_account:
                pl[line] = pl.get(line, 0.0) + move
                if account.id in depreciation_ids:
                    depreciation += move
            elif line in sl.OCI_LINES:
                oci[line] = oci.get(line, 0.0) - move
            elif line == sl.DIVIDENDS:
                dividends -= move
            elif line == "StatutoryReserve":
                reserve_move -= move

        def shown(sums, rows):
            out = {}
            for code, kind, _label, side in rows:
                if kind == "line":
                    amount = sums.get(code, 0.0)
                    out[code] = amount if side == "debit" else -amount
            return out

        bs = {"open": shown(bs_open, sl.BALANCE_SHEET), "close": shown(bs_close, sl.BALANCE_SHEET)}
        for key in bs:
            self._fs_totals(sl.BALANCE_SHEET, bs[key])
        profit = shown(pl, sl.PROFIT_LOSS)
        profit["ProfitLossAttributableToNonControllingInterests"] = 0.0
        self._fs_totals(sl.PROFIT_LOSS, profit)
        comprehensive = dict(oci, ProfitLoss=profit["ProfitLoss"],
                             ComprehensiveIncomeAttributableToNonControllingInterests=0.0)
        for code in sl.OCI_LINES:
            comprehensive.setdefault(code, 0.0)
        self._fs_totals(sl.COMPREHENSIVE_INCOME, comprehensive)
        return {
            "bs_open": bs["open"], "bs": bs["close"], "pl": profit, "oci": comprehensive,
            "cf": self._fs_cash_flows(bs["open"], bs["close"], profit["ProfitLoss"], depreciation, dividends),
            "dividends": dividends, "reserve": reserve_move,
        }

    def _fs_totals(self, rows, values):
        """Fill the totals of one statement in `values`, in the order of the statement."""
        for code, kind, _label, formula in rows:
            if kind == "total":
                values[code] = sum(
                    (1 if term[0] == "+" else -1) * values.get(term[1:], 0.0) for term in formula.split())
        return values

    def _fs_cash_flows(self, opening, closing, profit, depreciation, dividends):
        """Indirect method: every line of the statement of financial position except cash is placed in
        one activity, so the net change always equals the change of cash."""
        d = {code: closing.get(code, 0.0) - opening.get(code, 0.0) for code in sl.BS_LINES}
        debt = (d["DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueCurrent"]
                + d["DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueNonCurrent"])
        cf = {
            "ProfitLoss": profit,
            "AdjustmentsForDepreciationOfPropertyPlantAndEquipment": depreciation,
            "AdjustmentsForImpairmentLoss": 0.0,
            "AdjustmentsForAmortisationOfIntangibles": 0.0,
            "AdjustmentsForGainLossOnSaleOfPropertyPlantAndEquipment": 0.0,
            "OtherAdjustmentsForNonCashItems": d["ProvisionsForEmployeeBenefitsNonCurrent"]
            + d["DeferredTaxLiabilities"],
            "AdjustmentsForDecreaseIncreaseInTradeAndOtherReceivables": -(
                d["CurrentAmountReceivablesFromCustomers"] + d["CurrentAdvancePaymentsToVendors"]
                + d["OtherCurrentAssets"] + d["NonCurrentReceivables"]),
            "AdjustmentsForDecreaseIncreaseInInventories": -d["InventoriesCurrent"],
            "AdjustmentsForIncreaseDecreaseInTradeAndOtherPayables": (
                d["CurrentAmountPayablesToSuppliersAndVendors"] + d["ZakatPayable"] + d["TaxPayable"]
                + d["OtherCurrentLiabilities"]),
            "ProceedsFromSalesOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities": 0.0,
            "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities": -(
                d["PropertyPlantAndEquipment"] + d["IntangibleAssetsOtherThanGoodwill"] + depreciation),
            "OtherInflowsOutflowsOfCashClassifiedAsInvestingActivities": -(
                d["InvestmentProperties"] + d["InvestmentAccountedForUsingEquityMethod"]
                + d["CurrentFinancialAssetsAtFairValueThroughProfitOrLoss"] + d["OtherNonCurrentAssets"]),
            "ProceedsFromIssuingShares": d["Capital"],
            "ProceedsFromDebtSecuritiesTermLoansBorrowingsSukuksAndMurabahasClassifiedAsFinancingActivities":
                max(debt, 0.0),
            "RepaymentOfDebtSecuritiesTermLoansBorrowingsSukuksAndMurabahasClassifiedAsFinancingActivities":
                min(debt, 0.0),
            "DividendsPaidToEquityHoldersOfParentClassifiedAsFinancingActivities": dividends,
            "OtherInflowsOutflowsOfCashClassifiedAsFinancingActivities": (
                d["OtherNonCurrentLiabilities"] + d["StatutoryReserve"] + d["OtherComponentsOfEquity"]
                + d["NonControllingInterests"] + d["RetainedEarningsAccumulatedLosses"] - profit - dividends),
            "CashAndCashEquivalentsBeginning": opening.get("CashAndBankBalances", 0.0),
        }
        return self._fs_totals(sl.CASH_FLOWS, cf)

    # ------------------------------------------------------------------ rows for the outputs
    def _fs_rows(self, key, rows, values, raw, accounts, lines, currency, options):
        part = {"balance_sheet": "bs", "profit_loss": "pl", "comprehensive_income": "oci", "cash_flows": "cf"}[key]
        drill = self._fs_drill(key, raw, accounts, lines, currency, options)
        out = []
        for code, kind, label, _side in rows:
            row = {"code": code, "full_code": sl.template_code(code),
                   "kind": kind, "label": self.env._(label), "accounts": drill.get(code, [])}
            if kind != "title":
                for period in values:
                    row[period] = values[period][part].get(code, 0.0)
                row["fmt"] = {p: self._fs_fmt(row[p], currency, options) for p in values}
            out.append(row)
        return out

    def _fs_drill(self, key, raw, accounts, lines, currency, options):
        """{line: [account rows]} behind each line of the statement of financial position and of the
        statement of profit or loss, for the screen. Income and expense accounts inside retained
        earnings are one row, not hundreds."""
        if key not in ("balance_sheet", "profit_loss"):
            return {}
        sources = {"manual": _("Your mapping"), "default": _("Default map"), "type": _("Account type"),
                   "check": _("Account type: check"),
                   "liquidity": _("Outstanding Receipts/Payments")}
        # an account row is shown with the sign of its line, as the line itself (stm18, 2027-01-01: the loan
        # line said 200,000 and its account under it said (200,000.00))
        credit = {c for c, k, _l, side in sl.BALANCE_SHEET + sl.PROFIT_LOSS if k == "line" and side == "credit"}
        out = {}
        pl_total = {p: 0.0 for p in raw}
        for account in accounts.sorted(lambda a: (a.code or "", a.id)):
            line, source = lines.get(account.id, (None, None))
            if line is None:
                continue
            pl_account = account.internal_group in PL_GROUPS
            if key == "balance_sheet":
                if pl_account:
                    for p in raw:
                        pl_total[p] += raw[p]["close"].get(account.id, (0.0, 0.0, 0.0))[2]
                    continue
                line = ("OtherComponentsOfEquity" if line in sl.OCI_LINES else
                        "RetainedEarningsAccumulatedLosses" if line == sl.DIVIDENDS else line)
                amounts = {p: raw[p]["close"].get(account.id, (0.0, 0.0, 0.0))[2] for p in raw}
            else:
                if not pl_account:
                    continue
                amounts = {p: raw[p]["move"].get(account.id, (0.0, 0.0, 0.0))[2] for p in raw}
            if line in credit:
                amounts = {p: -v for p, v in amounts.items()}
            if all(currency.is_zero(v) for v in amounts.values()):
                continue
            out.setdefault(line, []).append({
                "account_id": account.id, "code": account.code, "name": account.name,
                "source": source, "source_label": sources[source],
                "fmt": {p: self._fs_fmt(v, currency, options) for p, v in amounts.items()},
            })
        if key == "balance_sheet" and any(not currency.is_zero(v) for v in pl_total.values()):
            out.setdefault("RetainedEarningsAccumulatedLosses", []).append({
                "account_id": False, "code": "", "name": _("Income and expense accounts (not yet closed)"),
                "source": "type", "source_label": sources["type"],
                "fmt": {p: self._fs_fmt(-v, currency, options) for p, v in pl_total.items()},
            })
        return out

    def _fs_equity_table(self, values, currency, options):
        columns = [{"code": c, "label": self.env._(label)} for c, label in sl.EQUITY_COLUMNS]
        blocks = []
        labels = self._fs_labels(options, currency)
        for period in values:
            v = values[period]
            opening, closing = v["bs_open"], v["bs"]
            profit, oci = v["pl"]["ProfitLoss"], v["oci"]["ComprehensiveIncome"] - v["pl"]["ProfitLoss"]
            moves = {
                "profit": {"RetainedEarningsAccumulatedLosses": profit},
                "oci": {"OtherComponentsOfEquity": oci},
                "reserve": {"StatutoryReserve": v["reserve"], "RetainedEarningsAccumulatedLosses": -v["reserve"]},
                "dividends": {"RetainedEarningsAccumulatedLosses": v["dividends"]},
            }
            table = {}
            for code in ("Capital", "RetainedEarningsAccumulatedLosses", "StatutoryReserve",
                         "OtherComponentsOfEquity", "NonControllingInterests"):
                explained = sum(m.get(code, 0.0) for m in moves.values())
                change = closing.get(code, 0.0) - opening.get(code, 0.0)
                table[code] = {
                    "opening": opening.get(code, 0.0),
                    "profit": moves["profit"].get(code, 0.0),
                    "oci": moves["oci"].get(code, 0.0),
                    "reserve": moves["reserve"].get(code, 0.0),
                    "dividends": moves["dividends"].get(code, 0.0),
                    "other": change - explained,
                    "change": change,
                    "closing": closing.get(code, 0.0),
                }
                table[code]["comprehensive"] = table[code]["profit"] + table[code]["oci"]
            owners = ("Capital", "RetainedEarningsAccumulatedLosses", "StatutoryReserve", "OtherComponentsOfEquity")
            table["EquityAttributableToOwnersOfParent"] = {
                r: sum(table[c][r] for c in owners) for r, _l in sl.EQUITY_ROWS}
            table["Equity"] = {r: table["EquityAttributableToOwnersOfParent"][r] + table["NonControllingInterests"][r]
                               for r, _l in sl.EQUITY_ROWS}
            rows = []
            for key, label in sl.EQUITY_ROWS:
                amounts = [table[c][key] for c, _l in sl.EQUITY_COLUMNS]
                rows.append({"key": key, "label": self.env._(label), "values": amounts,
                             "fmt": [self._fs_fmt(a, currency, options) for a in amounts],
                             "total": key in ("opening", "comprehensive", "change", "closing")})
            blocks.append({"period": period, "title": labels[period], "rows": rows})
        return {"columns": columns, "blocks": blocks}

    # ------------------------------------------------------------------ checks before filing
    def _fs_checks(self, values, raw, accounts, lines, options, currency):
        """What the filing platform refuses, or what the accountant should look at, as messages.
        They never stop the printing."""
        checks = []
        labels = self._fs_labels(options, currency)
        for period, v in values.items():
            bs = v["bs"]
            if not currency.is_zero(bs["Assets"] - bs["LiabilitiesAndEquity"]):
                checks.append({"level": "danger", "message": _(
                    "%(period)s: total assets (%(assets)s) differ from total equity and liabilities (%(other)s).",
                    period=labels[period], assets=self._fs_fmt(bs["Assets"], currency, options),
                    other=self._fs_fmt(bs["LiabilitiesAndEquity"], currency, options))})
            cash_end = v["cf"]["CashAndCashEquivalentsEnd"]
            if not currency.is_zero(cash_end - bs["CashAndBankBalances"]):
                checks.append({"level": "danger", "message": _(
                    "%(period)s: cash at the end of the statement of cash flows (%(cf)s) differs from the "
                    "statement of financial position (%(bs)s).", period=labels[period],
                    cf=self._fs_fmt(cash_end, currency, options),
                    bs=self._fs_fmt(bs["CashAndBankBalances"], currency, options))})
        current = values["current"]
        if currency.is_zero(current["pl"]["SalesRevenue"]):
            checks.append({"level": "warning", "message": _("No sales or revenue in the period: the filing "
                                                            "platform expects a value.")})
        if currency.is_zero(current["bs"]["Capital"]):
            checks.append({"level": "warning", "message": _("Capital is zero: map the capital account to the "
                                                            "Capital line.")})
        if not currency.is_zero(current["bs"]["ZakatPayable"]) and currency.is_zero(current["pl"]["ZakatExpenses"]):
            checks.append({"level": "warning", "message": _(
                "Zakat payable has a balance but the period has no zakat expense: check that the zakat "
                "expense account is mapped to the Zakat line.")})
        if options["comparative"] and not any(raw["prior"]["close"].values()):
            checks.append({"level": "info", "message": _(
                "The prior period has no journal items. If these are the first statements since the "
                "company was founded, untick the prior period.")})
        to_check = accounts.filtered(lambda a: lines.get(a.id, (None, ""))[1] == "check" and any(
            not currency.is_zero(r[k].get(a.id, (0.0, 0.0, 0.0))[2]) for r in raw.values() for k in ("close", "move")))
        if to_check:
            checks.append({"level": "warning", "message": _(
                "%(count)s account(s) are placed by their account type only: check them in the mapping.",
                count=len(to_check)), "accounts": [f"{a.code} {a.name}" for a in to_check.sorted("code")]})
        return checks

    # ------------------------------------------------------------------ formatting
    def _fs_fmt(self, value, currency, options):
        if options["rounding"] == "thousands":
            value = round(value / 1000.0)
            if not value:
                return ""
            text = formatLang(self.env, abs(value), digits=0)
            return f"({text})" if value < 0 else text
        return self._ia_fmt(value, currency, blank_zero=True)

    def _fs_labels(self, options, currency):
        level = _("Amounts in thousands of %s", currency.name) if options["rounding"] == "thousands" \
            else _("Amounts in %s", currency.name)
        return {
            "current": _("%(from)s to %(to)s", **{"from": self._ia_date(options["date_from"]),
                                                   "to": self._ia_date(options["date_to"])}),
            "prior": _("%(from)s to %(to)s", **{"from": self._ia_date(options["prior_from"]),
                                                 "to": self._ia_date(options["prior_to"])}),
            "current_end": self._ia_date(options["date_to"]),
            "prior_end": self._ia_date(options["prior_to"]),
            "nature": _("Separate financial statements"),
            "level": level,
            "note": _("Note"), "line": _("Line"), "code": _("Code"),
            "from": _("From"), "to": _("To"), "comparative": _("Prior period"),
            "rounding": _("Rounding"), "units": _("Actual amounts"), "thousands": _("Thousands"),
            "posted_only": _("Posted entries only"), "pdf": _("PDF"), "xlsx": _("Excel"),
            "title": _("Financial Statements"), "checks": _("Checks before filing"), "no_checks": _("No problem found."),
            "mapping": _("Account mapping"), "account": _("Account"), "source": _("Placed by"),
            "period": _("Period"), "ledger": _("General Ledger"),
        }
