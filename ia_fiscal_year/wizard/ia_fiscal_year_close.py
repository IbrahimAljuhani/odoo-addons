# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_date

CLOSING_JOURNAL_CODE = "CLOS"
RETAINED_EARNINGS_CODE = "604000"  # l10n_sa 20.0 chart: "Retained Earnings"


class IaFiscalYearClose(models.TransientModel):
    _name = "ia.fiscal.year.close"
    _description = "Close Fiscal Year"

    fiscal_year_id = fields.Many2one("ia.fiscal.year", required=True, readonly=True)
    company_id = fields.Many2one(related="fiscal_year_id.company_id")
    currency_id = fields.Many2one(related="company_id.currency_id")
    date_to = fields.Date(related="fiscal_year_id.date_to")
    journal_id = fields.Many2one(
        "account.journal", string="Closing Journal",
        domain="[('company_id', '=', company_id), ('type', '=', 'general')]",
        help="Leave empty to create a 'Closing Entries' journal (code CLOS).")
    retained_earnings_account_id = fields.Many2one(
        "account.account", string="Retained Earnings Account",
        domain="[('company_ids', 'in', company_id), ('account_type', '=', 'equity')]")
    create_account = fields.Boolean(
        string="Create the retained earnings account",
        help="The chart of accounts has no retained earnings account: create one (type Equity).")
    new_account_code = fields.Char(string="Code", default=RETAINED_EARNINGS_CODE)
    new_account_name = fields.Char(string="Name", default=lambda self: _("Retained Earnings"))

    net_income = fields.Monetary(compute="_compute_preview")
    account_count = fields.Integer(string="Accounts to Close", compute="_compute_preview")
    draft_count = fields.Integer(string="Draft Entries in the Year", compute="_compute_preview")
    open_years = fields.Char(string="Earlier Open Years", compute="_compute_preview")
    blocking_reason = fields.Char(compute="_compute_preview")
    confirm_drafts = fields.Boolean(
        string="Close the year with its draft entries left out",
        help="Draft entries are not counted. They cannot be posted in the year once it is locked.")

    # ------------------------------------------------------------------ defaults
    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        year = self.env["ia.fiscal.year"].browse(values.get("fiscal_year_id"))
        if not year:
            return values
        company = year.company_id
        journal = self.env["account.journal"].search([
            ("company_id", "=", company.id), ("type", "=", "general"), ("code", "=", CLOSING_JOURNAL_CODE)], limit=1)
        values.setdefault("journal_id", journal.id or False)
        previous = self.env["ia.fiscal.year"].search([
            ("company_id", "=", company.id), ("retained_earnings_account_id", "!=", False)],
            order="date_to desc", limit=1)
        account = previous.retained_earnings_account_id or self.env["account.account"].with_company(company).search([
            ("company_ids", "in", company.id), ("account_type", "=", "equity"),
            ("code", "=", RETAINED_EARNINGS_CODE)], limit=1)
        values.setdefault("retained_earnings_account_id", account.id or False)
        values.setdefault("create_account", not account)
        return values

    # ------------------------------------------------------------------ preview
    @api.depends("fiscal_year_id")
    def _compute_preview(self):
        for wizard in self:
            year = wizard.fiscal_year_id
            if not year:
                wizard.update({"net_income": 0.0, "account_count": 0, "draft_count": 0,
                               "open_years": False, "blocking_reason": False})
                continue
            company = year.company_id
            balances = year._closing_balances()
            wizard.net_income = -sum(balances.values())
            wizard.account_count = len(balances)
            wizard.draft_count = self.env["account.move"].search_count([
                ("company_id", "=", company.id), ("state", "=", "draft"),
                ("date", ">=", year.date_from), ("date", "<=", year.date_to)])
            earlier = self.env["ia.fiscal.year"].search([
                ("company_id", "=", company.id), ("state", "=", "open"), ("date_to", "<", year.date_from)])
            wizard.open_years = ", ".join(earlier.mapped("name"))
            wizard.blocking_reason = wizard._blocking_reason()

    def _blocking_reason(self):
        year = self.fiscal_year_id
        if not year:
            return False
        if year.state == "closed":
            return _("This fiscal year is already closed.")
        hard = year.company_id.hard_lock_date
        if hard and hard >= year.date_to:
            return _("The hard lock date (%s) covers this year: the closing entry cannot be posted in it.", hard)
        return False

    # ------------------------------------------------------------------ closing
    def action_close(self):
        self.ensure_one()
        year = self.fiscal_year_id
        year._check_manager()
        company = year.company_id
        if self.blocking_reason:
            raise UserError(self.blocking_reason)
        if self.draft_count and not self.confirm_drafts:
            raise UserError(_(
                "Draft entries in this fiscal year: %s. Post or delete them, or tick "
                "'Close the year with its draft entries left out'.", self.draft_count))
        balances = year._closing_balances()
        account = self._get_retained_earnings_account() if balances else self.env["account.account"]

        # The closing entry is dated on the last day of the year: lift a soft lock that covers it.
        old_lock = company.fiscalyear_lock_date
        if old_lock and old_lock >= year.date_from:
            year._write_lock_dates(company, {"fiscalyear_lock_date": year.date_from - timedelta(days=1)})

        move = self.env["account.move"]
        if balances:
            move = self._create_closing_move(balances, account)
        new_lock = max(old_lock or year.date_to, year.date_to)
        year._write_lock_dates(company, {"fiscalyear_lock_date": new_lock})
        year.write({
            "state": "closed",
            "closing_move_id": move.id or False,
            "closing_move_ids": [fields.Command.link(move.id)] if move else [],
            "retained_earnings_account_id": account.id or False,
            "net_income": -sum(balances.values()),
        })
        year._message_log(body=_(
            "Fiscal year closed. Net income moved to the retained earnings: %(amount)s. Lock date: %(lock)s.",
            amount=company.currency_id.format(-sum(balances.values())), lock=format_date(self.env, new_lock)))
        return {
            "type": "ir.actions.act_window",
            "res_model": "ia.fiscal.year",
            "res_id": year.id,
            "view_mode": "form",
        }

    def _get_retained_earnings_account(self):
        if not self.create_account:
            if not self.retained_earnings_account_id:
                raise UserError(_("Choose the retained earnings account, or tick 'Create the retained earnings account'."))
            return self.retained_earnings_account_id
        if not (self.new_account_code and self.new_account_name):
            raise UserError(_("Give the code and the name of the retained earnings account to create."))
        company = self.company_id
        return self.env["account.account"].with_company(company).create({
            "code": self.new_account_code,
            "name": self.new_account_name,
            "account_type": "equity",
            "company_ids": [fields.Command.set(company.ids)],
        })

    def _get_journal(self):
        if self.journal_id:
            return self.journal_id
        return self.env["account.journal"].create({
            "name": _("Closing Entries"),
            "code": CLOSING_JOURNAL_CODE,
            "type": "general",
            "company_id": self.company_id.id,
        })

    def _create_closing_move(self, balances, account):
        year = self.fiscal_year_id
        lines = []
        for income_account, balance in sorted(balances.items(), key=lambda item: item[0].code or ""):
            lines.append(fields.Command.create({
                "account_id": income_account.id,
                "name": _("Closing of %s", year.name),
                "debit": -balance if balance < 0 else 0.0,
                "credit": balance if balance > 0 else 0.0,
            }))
        net = sum(balances.values())
        lines.append(fields.Command.create({
            "account_id": account.id,
            "name": _("Net income of %s", year.name),
            "debit": net if net > 0 else 0.0,
            "credit": -net if net < 0 else 0.0,
        }))
        move = self.env["account.move"].create({
            "move_type": "entry",
            "journal_id": self._get_journal().id,
            "date": year.date_to,
            "ref": _("Year-end closing %s", year.name),
            "ia_is_closing": True,
            "line_ids": lines,
        })
        move.action_post()
        return move
