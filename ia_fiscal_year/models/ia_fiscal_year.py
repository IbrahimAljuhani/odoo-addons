# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class IaFiscalYear(models.Model):
    _name = "ia.fiscal.year"
    _description = "Fiscal Year"
    _inherit = ["mail.thread"]
    _order = "date_from desc, id desc"
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    date_from = fields.Date(string="Start Date", required=True, tracking=True)
    date_to = fields.Date(string="End Date", required=True, tracking=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True)
    currency_id = fields.Many2one(related="company_id.currency_id")
    state = fields.Selection(
        [("open", "Open"), ("closed", "Closed")], default="open", required=True, readonly=True,
        tracking=True, copy=False)
    closing_move_id = fields.Many2one(
        "account.move", string="Closing Entry", readonly=True, copy=False, check_company=True)
    closing_move_ids = fields.Many2many(
        "account.move", string="Closing Entries and Reversals", readonly=True, copy=False,
        check_company=True,
        help="Every closing entry of this year and the reversal of each reopening, in order.")
    retained_earnings_account_id = fields.Many2one(
        "account.account", string="Retained Earnings Account", readonly=True, copy=False,
        check_company=True)
    net_income = fields.Monetary(
        string="Net Income Closed", readonly=True, copy=False,
        help="Profit (positive) or loss (negative) moved to the retained earnings by the closing entry.")

    # ------------------------------------------------------------------ checks
    @api.constrains("date_from", "date_to", "company_id")
    def _check_dates(self):
        for year in self:
            if year.date_to < year.date_from:
                raise ValidationError(_("The end date of a fiscal year must be after its start date."))
            # Companies Law: the first year is 6 to 18 months; later years are 12 months.
            if (year.date_to - year.date_from).days > 550:
                raise ValidationError(_("A fiscal year cannot be longer than 18 months."))
            overlap = self.search_count([
                ("id", "!=", year.id),
                ("company_id", "=", year.company_id.id),
                ("date_from", "<=", year.date_to),
                ("date_to", ">=", year.date_from),
            ])
            if overlap:
                raise ValidationError(_("Fiscal year '%s' overlaps another fiscal year of the same company.", year.name))

    def write(self, vals):
        if {"date_from", "date_to", "company_id"} & set(vals) and self.filtered(lambda y: y.state == "closed"):
            raise UserError(_("Reopen the fiscal year before changing its dates."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_if_open_without_entries(self):
        if self.filtered(lambda y: y.state == "closed" or y.closing_move_ids):
            raise UserError(_("A fiscal year that was closed keeps its history: it cannot be deleted."))

    # ------------------------------------------------------------------ defaults
    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        company = self.env["res.company"].browse(values.get("company_id")) or self.env.company
        last = self.search([("company_id", "=", company.id)], order="date_to desc", limit=1)
        start = last.date_to + timedelta(days=1) if last else fields.Date.context_today(self)
        dates = company.compute_fiscalyear_dates(start)
        if last:
            dates["date_from"] = start
        values.setdefault("date_from", dates["date_from"])
        values.setdefault("date_to", dates["date_to"])
        values.setdefault("name", self._default_name(dates["date_from"], dates["date_to"]))
        return values

    @api.model
    def _default_name(self, date_from, date_to):
        if date_from.year == date_to.year:
            return str(date_from.year)
        return f"{date_from.year}/{date_to.year}"

    # ------------------------------------------------------------------ actions
    def action_create_next_year(self):
        """Create the fiscal year that follows this one (12 months, from the company's fiscal year end)."""
        self.ensure_one()
        start = self.date_to + timedelta(days=1)
        if self.search_count([("company_id", "=", self.company_id.id), ("date_from", "=", start)]):
            raise UserError(_("The next fiscal year already exists."))
        end = self.company_id.compute_fiscalyear_dates(start)["date_to"]
        year = self.create({
            "name": self._default_name(start, end),
            "date_from": start,
            "date_to": end,
            "company_id": self.company_id.id,
        })
        return {
            "type": "ir.actions.act_window",
            "res_model": "ia.fiscal.year",
            "res_id": year.id,
            "view_mode": "form",
        }

    def action_open_close_wizard(self):
        self.ensure_one()
        if self.state == "closed":
            raise UserError(_("This fiscal year is already closed."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Close Fiscal Year"),
            "res_model": "ia.fiscal.year.close",
            "view_mode": "form",
            "target": "new",
            "context": {"default_fiscal_year_id": self.id},
        }

    def action_reopen(self):
        """Reverse the closing entry and lift the lock date back to the start of the year."""
        self.ensure_one()
        self._check_manager()
        if self.state != "closed":
            raise UserError(_("Only a closed fiscal year can be reopened."))
        company = self.company_id
        if company.hard_lock_date and company.hard_lock_date >= self.date_to:
            raise UserError(_(
                "The hard lock date (%s) covers this fiscal year. A hard lock cannot be undone, so the "
                "year cannot be reopened.", company.hard_lock_date))
        later = self.search([
            ("company_id", "=", company.id), ("state", "=", "closed"), ("date_from", ">", self.date_to)])
        if later:
            raise UserError(_("Reopen the later fiscal year(s) first: %s.", ", ".join(later.mapped("name"))))
        if company.fiscalyear_lock_date and company.fiscalyear_lock_date >= self.date_from:
            self._write_lock_dates(company, {"fiscalyear_lock_date": self.date_from - timedelta(days=1)})
        move = self.closing_move_id
        if move:
            reversal = move._reverse_moves([{
                "date": self.date_to,
                "ref": _("Reopening of fiscal year %s", self.name),
                "ia_is_closing": True,
            }])
            reversal.action_post()
            self.closing_move_ids = [fields.Command.link(reversal.id)]
        self.write({"state": "open", "closing_move_id": False, "net_income": 0.0})
        self._message_log(body=_("Fiscal year reopened: the closing entry was reversed."))
        return True

    # ------------------------------------------------------------------ helpers
    def _check_manager(self):
        if not self.env.user.has_group("account.group_account_manager"):
            raise UserError(_("Only an accounting administrator can close, reopen or lock a fiscal year."))

    @api.model
    def _write_lock_dates(self, company, values):
        """Write lock dates on the company.

        res.company is writable by Settings administrators only (base.group_erp_manager). Closing a
        year is the accounting administrator's job, so after _check_manager() we write the lock date
        fields, and only them, with sudo. Odoo's own checks (_validate_locks: hard lock never goes
        back, no draft entries before a hard lock, reconciled bank lines) still run.
        """
        self._check_manager()
        allowed = {"fiscalyear_lock_date", "tax_lock_date", "sale_lock_date", "purchase_lock_date",
                   "hard_lock_date"}
        if set(values) - allowed:
            raise UserError(_("Only lock dates can be changed here."))
        company.sudo().write(values)

    def _closing_balances(self):
        """{account: balance} of the income and expense accounts for the year (posted, before closing)."""
        self.ensure_one()
        groups = self.env["account.move.line"]._read_group(
            [
                ("company_id", "=", self.company_id.id),
                ("parent_state", "=", "posted"),
                ("date", ">=", self.date_from),
                ("date", "<=", self.date_to),
                ("move_id.ia_is_closing", "=", False),
                ("account_id.include_initial_balance", "=", False),
            ],
            groupby=["account_id"], aggregates=["balance:sum"])
        currency = self.company_id.currency_id
        return {account: balance for account, balance in groups if not currency.is_zero(balance)}
