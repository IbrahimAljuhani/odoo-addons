# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Trial Balance and General Ledger, computed from the posted journal items.

One engine for the screen, the PDF and the Excel file: `_ia_compute(options)` returns plain data
(numbers, labels already translated) that each output only lays out.

Opening balance rule (the same in Odoo Enterprise, OCA and Odoo Mates):
- balance sheet accounts carry everything before the start date;
- income and expense accounts (and the current year earnings account) start at the beginning of
  the fiscal year; what they held before it is shown on one "Undistributed Profits/Losses" line,
  so that the trial balance still balances.
"""
from datetime import date, timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date, formatLang

REPORTS = ("trial_balance", "general_ledger")
GROUP_BY = ("type", "prefix1", "prefix2", "none")
GL_LINE_LIMIT = 2000  # journal items shown per account on screen; the PDF and Excel have them all


class IaAccountReport(models.AbstractModel):
    _name = "ia.account.report"
    _description = "Accounting Reports (Trial Balance, General Ledger)"

    # ------------------------------------------------------------------ public (RPC)
    @api.model
    def get_report(self, options):
        """The data of one report for the screen. `options` comes from the browser: it is checked
        field by field in `_ia_options` and only used to build a domain of our own."""
        options = self._ia_options(options)
        data = self._ia_compute(options, line_limit=GL_LINE_LIMIT)
        data["journals"] = [
            {"id": j.id, "name": j.display_name}
            for j in self.env["account.journal"].search([("company_id", "in", self.env.company.ids)])
        ]
        return data

    @api.model
    def action_print_pdf(self, options):
        options = self._ia_options(options)
        data = {"options": {**options, "date_from": fields.Date.to_string(options["date_from"]),
                            "date_to": fields.Date.to_string(options["date_to"])}}
        return self.env.ref(f"ia_account_reports.action_report_ia_{options['report']}").report_action(None, data=data, config=False)  # internal layout: no company layout wizard

    # ------------------------------------------------------------------ options
    @api.model
    def _ia_options(self, options):
        options = dict(options or {})
        company = self.env.company
        today = fields.Date.context_today(self)
        fy = self._ia_fiscal_year(company, today)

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
        journal_ids = [int(j) for j in options.get("journal_ids") or [] if str(j).isdigit()]
        account_id = options.get("account_id")
        return {
            "report": options.get("report") if options.get("report") in REPORTS else "trial_balance",
            "date_from": date_from,
            "date_to": date_to,
            "posted_only": options.get("posted_only", True) is not False,
            "include_closing": bool(options.get("include_closing")),
            "journal_ids": journal_ids,
            "group_by": options.get("group_by") if options.get("group_by") in GROUP_BY else "type",
            "show_zero": bool(options.get("show_zero")),
            "show_balance": bool(options.get("show_balance")),
            "account_id": int(account_id) if str(account_id or "").isdigit() else False,
            "unfold_all": bool(options.get("unfold_all")),
            "unfolded_ids": [int(a) for a in options.get("unfolded_ids") or [] if str(a).isdigit()],
        }

    @api.model
    def _ia_fiscal_year(self, company, day):
        """(start, end) of the fiscal year holding `day`: from ia_fiscal_year when it is installed
        and has a year there, otherwise from the company's fiscal year end setting."""
        if "ia.fiscal.year" in self.env:
            year = self.env["ia.fiscal.year"].search([
                ("company_id", "=", company.id), ("date_from", "<=", day), ("date_to", ">=", day),
            ], limit=1)
            if year:
                return year.date_from, year.date_to
        dates = company.compute_fiscalyear_dates(day)
        return fields.Date.to_date(dates["date_from"]), fields.Date.to_date(dates["date_to"])

    # ------------------------------------------------------------------ domains and sums
    def _ia_domain(self, options, date_from=None, date_to=None):
        domain = [("company_id", "in", self.env.company.ids), ("account_id", "!=", False)]
        domain.append(("parent_state", "=", "posted") if options["posted_only"] else ("parent_state", "in", ("draft", "posted")))
        if date_from:
            domain.append(("date", ">=", date_from))
        if date_to:
            domain.append(("date", "<=", date_to))
        if options["journal_ids"]:
            domain.append(("journal_id", "in", options["journal_ids"]))
        if not options["include_closing"] and "ia_is_closing" in self.env["account.move"]._fields:
            # year-end closing entries of ia_fiscal_year: the report shows the year before closing
            domain.append(("move_id.ia_is_closing", "=", False))
        return domain

    def _ia_sums(self, domain):
        """{account_id: (debit, credit, balance)} in company currency."""
        rows = self.env["account.move.line"]._read_group(
            domain, ["account_id"], ["debit:sum", "credit:sum", "balance:sum"])
        return {account.id: (debit, credit, balance) for account, debit, credit, balance in rows}

    # ------------------------------------------------------------------ compute
    def _ia_compute(self, options, line_limit=None):
        company = self.env.company
        currency = company.currency_id
        fy_start = self._ia_fiscal_year(company, options["date_from"])[0]
        day_before = options["date_from"] - timedelta(days=1)

        before_year = self._ia_sums(self._ia_domain(options, date_to=fy_start - timedelta(days=1)))
        year_before_period = self._ia_sums(self._ia_domain(options, date_from=fy_start, date_to=day_before)) \
            if fy_start <= day_before else {}
        period = self._ia_sums(self._ia_domain(options, options["date_from"], options["date_to"]))

        account_ids = set(before_year) | set(year_before_period) | set(period)
        if options["account_id"]:
            account_ids &= {options["account_id"]}
        accounts = self.env["account.account"].browse(account_ids).sorted(lambda a: (a.code or "", a.id))

        rows = []
        undistributed = 0.0
        for account in accounts:
            prior = before_year.get(account.id, (0.0, 0.0, 0.0))[2]
            opening = year_before_period.get(account.id, (0.0, 0.0, 0.0))[2]
            if account.include_initial_balance:
                opening += prior
            else:
                undistributed += prior
            debit, credit, _balance = period.get(account.id, (0.0, 0.0, 0.0))
            rows.append(self._ia_row(account, opening, debit, credit, currency))
        if not options["account_id"] and not currency.is_zero(undistributed):
            rows.append(self._ia_row(False, undistributed, 0.0, 0.0, currency))
        if not options["show_zero"]:
            rows = [r for r in rows if not (currency.is_zero(r["opening"]) and currency.is_zero(r["debit"])
                                            and currency.is_zero(r["credit"]))]

        data = {
            "report": options["report"],
            "title": _("Trial Balance") if options["report"] == "trial_balance" else _("General Ledger"),
            "company": company.name,
            "currency": currency.name,
            "options": {**options, "date_from": fields.Date.to_string(options["date_from"]),
                        "date_to": fields.Date.to_string(options["date_to"])},
            "period": _("From %(from)s to %(to)s",
                        **{"from": self._ia_date(options["date_from"]), "to": self._ia_date(options["date_to"])}),
            "fiscal_year_start": self._ia_date(fy_start),
            "labels": self._ia_labels(),
            "warnings": [],
        }
        totals = {k: sum(r[k] for r in rows) for k in ("opening_debit", "opening_credit", "debit", "credit",
                                                        "closing_debit", "closing_credit")}
        # One account alone never balances; every entry balances inside its journal, so only that filter skips it.
        for left, right in (("opening_debit", "opening_credit"), ("debit", "credit"), ("closing_debit", "closing_credit")):
            if not options["account_id"] and not currency.is_zero(totals[left] - totals[right]):
                data["warnings"].append(_("The debit and credit totals are not equal: check the journal items "
                                          "of the period."))
                break
        if options["report"] == "trial_balance":
            data["groups"] = self._ia_groups(rows, options["group_by"], currency)
        else:
            data["accounts"] = self._ia_ledger(rows, options, currency, line_limit)
        data["totals"] = self._ia_fmt_row(totals, currency)
        return data

    def _ia_row(self, account, opening, debit, credit, currency):
        closing = opening + debit - credit
        row = {
            "account_id": account.id if account else False,
            "code": account.code if account else "",
            "name": account.name if account else _("Undistributed Profits/Losses"),
            "account_type": account.account_type if account else "equity_unaffected",
            "opening": opening, "debit": debit, "credit": credit, "closing": closing,
            "opening_debit": max(opening, 0.0), "opening_credit": max(-opening, 0.0),
            "closing_debit": max(closing, 0.0), "closing_credit": max(-closing, 0.0),
        }
        row["fmt"] = self._ia_fmt_row(row, currency)
        return row

    def _ia_groups(self, rows, group_by, currency):
        if group_by == "none":
            keys = [("all", "")]
            key_of = lambda r: "all"  # noqa: E731
        elif group_by == "type":
            labels = dict(self.env["account.account"]._fields["account_type"]._description_selection(self.env))
            order = list(labels)
            keys = [(k, labels[k]) for k in order]
            key_of = lambda r: r["account_type"]  # noqa: E731
        else:
            size = 1 if group_by == "prefix1" else 2
            key_of = lambda r: (r["code"] or "")[:size] or "-"  # noqa: E731
            keys = [(k, k) for k in sorted({key_of(r) for r in rows})]
        groups = []
        for key, label in keys:
            members = [r for r in rows if key_of(r) == key]
            if not members:
                continue
            total = {k: sum(r[k] for r in members) for k in ("opening_debit", "opening_credit", "debit", "credit",
                                                              "closing_debit", "closing_credit", "opening", "closing")}
            groups.append({"key": key, "name": label, "rows": members, "fmt": self._ia_fmt_row(total, currency)})
        return groups

    def _ia_ledger(self, rows, options, currency, line_limit):
        """Per account: the opening, then its journal items with a running balance, then the total.
        On screen the items are only read for the unfolded account (`account_id` option)."""
        MoveLine = self.env["account.move.line"]
        domain = self._ia_domain(options, options["date_from"], options["date_to"])
        load_ids = [
            row["account_id"] for row in rows
            if row["account_id"] and (line_limit is None or options["unfold_all"] or options["account_id"]
                                      or row["account_id"] in options["unfolded_ids"])
        ]
        load_set = set(load_ids)
        lines_of = {}
        counts = {}
        if load_ids:
            domain = domain + [("account_id", "in", load_ids)]
            if line_limit is None:  # PDF and Excel: every item of every account in one query
                lines_of = {account.id: lines for account, lines in MoveLine.search(
                    domain, order="date, move_name, id").grouped("account_id").items()}
            else:  # screen: the unfolded accounts only, a limit for each, and the count left out
                counts = {account.id: count for account, count in MoveLine._read_group(
                    domain, ["account_id"], ["__count"])}
                for account_id in load_ids:
                    lines_of[account_id] = MoveLine.search(
                        domain + [("account_id", "=", account_id)], order="date, move_name, id", limit=line_limit)
        accounts = []
        for row in rows:
            entry = {"row": row, "lines": [], "more": 0}
            if row["account_id"] in load_set:
                lines = lines_of.get(row["account_id"], MoveLine)
                count = counts.get(row["account_id"], len(lines))
                running = row["opening"]
                for line in lines:
                    running += line.debit - line.credit
                    entry["lines"].append({
                        "id": line.id, "move_id": line.move_id.id, "date": self._ia_date(line.date),
                        "move": line.move_id.name, "partner": line.partner_id.display_name or "",
                        "label": line.name or line.move_id.ref or "",
                        "debit": line.debit, "credit": line.credit, "balance": running,
                        "fmt": {"debit": self._ia_fmt(line.debit, currency, blank_zero=True),
                                "credit": self._ia_fmt(line.credit, currency, blank_zero=True),
                                "balance": self._ia_fmt(running, currency)},
                    })
                entry["more"] = count - len(lines)
            accounts.append(entry)
        return accounts

    # ------------------------------------------------------------------ formatting
    def _ia_fmt(self, value, currency, blank_zero=False):
        if currency.is_zero(value):
            return "" if blank_zero else formatLang(self.env, 0.0, digits=currency.decimal_places)
        text = formatLang(self.env, abs(value), digits=currency.decimal_places)
        return f"({text})" if value < 0 else text

    def _ia_fmt_row(self, row, currency):
        fmt = {k: self._ia_fmt(row[k], currency, blank_zero=True) for k in (
            "opening_debit", "opening_credit", "debit", "credit", "closing_debit", "closing_credit") if k in row}
        for k in ("opening", "closing"):
            if k in row:
                fmt[k] = self._ia_fmt(row[k], currency)
        return fmt

    def _ia_date(self, value):
        return format_date(self.env, value) if isinstance(value, date) else value

    def _ia_labels(self):
        return {
            "trial_balance": _("Trial Balance"), "general_ledger": _("General Ledger"),
            "account": _("Account"), "opening": _("Opening Balance"), "period": _("Period"),
            "closing": _("Closing Balance"), "debit": _("Debit"), "credit": _("Credit"), "balance": _("Balance"),
            "total": _("Total"), "date": _("Date"), "entry": _("Entry"), "partner": _("Partner"), "label": _("Label"),
            "from": _("From"), "to": _("To"), "posted_only": _("Posted entries only"),
            "include_closing": _("Include closing entries"), "show_zero": _("Show accounts without balance"),
            "show_balance": _("Show balance columns"), "journals": _("Journals"), "all_journals": _("All journals"),
            "group_by": _("Group by"), "group_type": _("Account type"), "group_prefix1": _("First digit of the code"),
            "group_prefix2": _("First two digits of the code"), "group_none": _("No grouping"),
            "pdf": _("PDF"), "xlsx": _("Excel"), "unfold_all": _("Unfold all"), "fold_all": _("Fold all"),
            "more": _("More journal items: print the PDF or the Excel file to see them all."),
            "fiscal_year_start": _("Fiscal year start"), "no_data": _("No journal items in this period."),
            "back_to_tb": _("Trial Balance"),
        }
