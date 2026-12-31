# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Fiscal years, the year-end closing entry, reopening and lock dates.

Known answer: sales 1,000 and expenses 400 in 2025 give a closing entry that credits
600 to the retained earnings and leaves every income and expense account at zero.
"""
from datetime import date

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestIaFiscalYear(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.write({"fiscalyear_last_day": 31, "fiscalyear_last_month": "12"})
        cls.revenue = cls.company_data["default_account_revenue"]
        cls.expense = cls.company_data["default_account_expense"]
        cls.year = cls.env["ia.fiscal.year"].create({
            "name": "2025", "date_from": date(2025, 1, 1), "date_to": date(2025, 12, 31)})

    def _entry(self, account, amount, when="2025-06-15", post=True):
        """amount > 0: income (credit the account); amount < 0: expense (debit it)."""
        other = self.company_data["default_account_receivable"]
        move = self.env["account.move"].create({
            "move_type": "entry",
            "date": when,
            "journal_id": self.company_data["default_journal_misc"].id,
            "line_ids": [
                Command.create({"account_id": account.id, "debit": max(-amount, 0), "credit": max(amount, 0)}),
                Command.create({"account_id": other.id, "debit": max(amount, 0), "credit": max(-amount, 0)}),
            ],
        })
        if post:
            move.action_post()
        return move

    def _wizard(self, year=None, **values):
        year = year or self.year
        form = Form(self.env["ia.fiscal.year.close"].with_context(default_fiscal_year_id=year.id))
        for name, value in values.items():
            setattr(form, name, value)
        return form.save()

    def _balance(self, account, include_closing=True):
        domain = [("account_id", "=", account.id), ("parent_state", "=", "posted"),
                  ("date", "<=", "2025-12-31")]
        if not include_closing:
            domain.append(("move_id.ia_is_closing", "=", False))
        return sum(self.env["account.move.line"].search(domain).mapped("balance"))

    # ------------------------------------------------------------------ closing
    def test_close_moves_net_income_to_retained_earnings(self):
        self._entry(self.revenue, 1000)
        self._entry(self.expense, -400)
        wizard = self._wizard(create_account=True, new_account_code="604001")
        self.assertEqual(wizard.net_income, 600)
        self.assertEqual(wizard.account_count, 2)
        wizard.action_close()

        year = self.year
        self.assertEqual(year.state, "closed")
        self.assertEqual(year.net_income, 600)
        self.assertEqual(self.company.fiscalyear_lock_date, date(2025, 12, 31))
        move = year.closing_move_id
        self.assertTrue(move.ia_is_closing)
        self.assertEqual(move.state, "posted")
        self.assertEqual(move.date, date(2025, 12, 31))
        self.assertEqual(move.journal_id.code, "CLOS")
        retained = year.retained_earnings_account_id
        self.assertEqual(retained.account_type, "equity")
        self.assertEqual(self._balance(retained), -600)
        self.assertEqual(self._balance(self.revenue), 0)
        self.assertEqual(self._balance(self.expense), 0)
        # reports leave the closing entry out: the year still shows its profit
        self.assertEqual(self._balance(self.revenue, include_closing=False), -1000)

    def test_loss_debits_retained_earnings(self):
        self._entry(self.revenue, 300)
        self._entry(self.expense, -500)
        self._wizard(create_account=True, new_account_code="604001").action_close()
        self.assertEqual(self.year.net_income, -200)
        self.assertEqual(self._balance(self.year.retained_earnings_account_id), 200)

    def test_next_year_reuses_account_and_journal(self):
        self._entry(self.revenue, 1000)
        self._wizard(create_account=True, new_account_code="604001").action_close()
        action = self.year.action_create_next_year()
        year_2026 = self.env["ia.fiscal.year"].browse(action["res_id"])
        self.assertEqual((year_2026.name, year_2026.date_from, year_2026.date_to),
                         ("2026", date(2026, 1, 1), date(2026, 12, 31)))
        self._entry(self.revenue, 50, when="2026-03-01")
        wizard = self._wizard(year_2026)
        self.assertEqual(wizard.retained_earnings_account_id, self.year.retained_earnings_account_id)
        self.assertEqual(wizard.journal_id, self.year.closing_move_id.journal_id)
        wizard.action_close()
        self.assertEqual(year_2026.net_income, 50)

    def test_empty_year_closes_without_entry(self):
        self._wizard().action_close()
        self.assertEqual(self.year.state, "closed")
        self.assertFalse(self.year.closing_move_id)

    def test_drafts_need_confirmation(self):
        self._entry(self.revenue, 1000)
        self._entry(self.revenue, 99, post=False)
        wizard = self._wizard(create_account=True, new_account_code="604001")
        self.assertEqual(wizard.draft_count, 1)
        with self.assertRaises(UserError):
            wizard.action_close()
        wizard.confirm_drafts = True
        wizard.action_close()
        self.assertEqual(self.year.net_income, 1000)

    def test_close_with_existing_soft_lock_inside_year(self):
        self._entry(self.revenue, 1000)
        self.company.fiscalyear_lock_date = date(2025, 9, 30)
        self._wizard(create_account=True, new_account_code="604001").action_close()
        self.assertEqual(self.year.closing_move_id.state, "posted")
        self.assertEqual(self.company.fiscalyear_lock_date, date(2025, 12, 31))

    # ------------------------------------------------------------------ reopening
    def test_reopen_reverses_and_close_again(self):
        self._entry(self.revenue, 1000)
        self._wizard(create_account=True, new_account_code="604001").action_close()
        retained = self.year.retained_earnings_account_id
        self.year.action_reopen()
        self.assertEqual(self.year.state, "open")
        self.assertEqual(self.company.fiscalyear_lock_date, date(2024, 12, 31))
        self.assertEqual(self._balance(retained), 0)
        self.assertEqual(self._balance(self.revenue), -1000)
        self.assertEqual(len(self.year.closing_move_ids), 2)
        # an entry forgotten in the year, then close again
        self._entry(self.revenue, 200)
        self._wizard().action_close()
        self.assertEqual(self.year.net_income, 1200)
        self.assertEqual(self._balance(retained), -1200)
        self.assertEqual(len(self.year.closing_move_ids), 3)

    def test_hard_lock_blocks_reopen_and_close(self):
        self._entry(self.revenue, 1000)
        self._wizard(create_account=True, new_account_code="604001").action_close()
        lock = Form(self.env["ia.lock.dates"])
        lock.hard_lock_date = date(2025, 12, 31)
        wizard = lock.save()
        with self.assertRaises(UserError):  # not confirmed
            wizard.action_save()
        wizard.confirm_hard_lock = True
        wizard.action_save()
        self.assertEqual(self.company.hard_lock_date, date(2025, 12, 31))
        with self.assertRaises(UserError):
            self.year.action_reopen()

    def test_reopen_later_year_first(self):
        self._wizard().action_close()
        action = self.year.action_create_next_year()
        year_2026 = self.env["ia.fiscal.year"].browse(action["res_id"])
        self._wizard(year_2026).action_close()
        with self.assertRaises(UserError):
            self.year.action_reopen()
        year_2026.action_reopen()
        self.year.action_reopen()
        self.assertEqual(self.year.state, "open")

    # ------------------------------------------------------------------ rules
    def test_dates_rules(self):
        with self.assertRaises(ValidationError):
            self.env["ia.fiscal.year"].create({
                "name": "overlap", "date_from": date(2025, 6, 1), "date_to": date(2026, 5, 31)})
        with self.assertRaises(ValidationError):
            self.env["ia.fiscal.year"].create({
                "name": "too long", "date_from": date(2026, 1, 1), "date_to": date(2027, 12, 31)})
        with self.assertRaises(ValidationError):
            self.env["ia.fiscal.year"].create({
                "name": "reversed", "date_from": date(2026, 12, 31), "date_to": date(2026, 1, 1)})
        # first year of a new company: 18 months is allowed
        self.env["ia.fiscal.year"].create({
            "name": "first", "date_from": date(2026, 7, 1), "date_to": date(2027, 12, 31)})

    def test_closed_year_is_protected(self):
        self._wizard().action_close()
        with self.assertRaises(UserError):
            self.year.date_to = date(2025, 11, 30)
        with self.assertRaises(UserError):
            self.year.unlink()

    def test_default_dates_follow_last_year(self):
        new = Form(self.env["ia.fiscal.year"])
        self.assertEqual((new.date_from, new.date_to, new.name), (date(2026, 1, 1), date(2026, 12, 31), "2026"))

    # ------------------------------------------------------------------ access
    def test_manager_without_settings_rights_can_close_and_lock(self):
        """An accounting administrator who is not a Settings administrator closes the year:
        the lock date is written through the module, nothing else on the company."""
        self._entry(self.revenue, 1000)
        user = self.simple_accountman
        user.partner_id.email = False  # the closing must not need an email (Odoo 18 refused message_post)
        self.assertFalse(user.has_group("base.group_erp_manager"))
        year = self.year.with_user(user)
        form = Form(self.env["ia.fiscal.year.close"].with_user(user).with_context(default_fiscal_year_id=year.id))
        form.create_account = True
        form.new_account_code = "604001"
        form.save().action_close()
        self.assertEqual(self.company.fiscalyear_lock_date, date(2025, 12, 31))
        year.action_reopen()
        self.assertEqual(year.state, "open")
        with self.assertRaises(UserError):
            self.env["ia.fiscal.year"].with_user(user)._write_lock_dates(self.company, {"name": "x"})

    def test_billing_user_cannot_close(self):
        billing = new_test_user(self.env, login="ia_fy_billing", groups="account.group_account_invoice",
                                company_id=self.company.id)
        with self.assertRaises(UserError):
            self.env["ia.fiscal.year"].with_user(billing)._write_lock_dates(
                self.company, {"fiscalyear_lock_date": date(2025, 12, 31)})
        with self.assertRaises(UserError):
            self.year.with_user(billing).sudo(False)._check_manager()
