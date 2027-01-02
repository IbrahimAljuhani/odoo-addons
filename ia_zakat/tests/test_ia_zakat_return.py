# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The zakat return on a small, known set of books (fiscal year = calendar year).

2025-01-01  cash 10,000 / capital 10,000
2025-06-01  receivable 3,000 / revenue 3,000
2025-07-01  equipment 4,000 / cash 4,000
2025-12-31  depreciation 400 / equipment 400
2026-02-01  cash 5,000 / long-term loan 5,000
2026-03-01  cash 2,000 / receivable 2,000
2026-04-01  receivable 6,000 / revenue 6,000
2026-05-01  expense 1,000 / cash 1,000
2026-12-31  depreciation 500 / equipment 500
2026-12-31  zakat expense 250 / zakat payable 250
2026-12-31  dividends 800 / cash 800

Zakat 2026 by hand: equity 10,000 + retained earnings 6,050 = 16,050; loan 5,000 added up to the equipment
deducted 3,100 (art. 25/4); adjustment: zakat charged 250; base 16,050 + 3,100 + 250 - 3,100 = 16,300
(= the maximum, art. 28); zakat 16,300 x 2.5% x 365/354 = 420.16; provision still to record 170.16.
"""
from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestIaZakatReturn(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.write({"fiscalyear_last_day": 31, "fiscalyear_last_month": "12"})
        cls.cash = cls.company_data["default_journal_bank"].default_account_id
        cls.receivable = cls.company_data["default_account_receivable"]
        cls.revenue = cls.company_data["default_account_revenue"]
        cls.expense = cls.company_data["default_account_expense"]
        cls.misc = cls.company_data["default_journal_misc"]

        def account(code, name, account_type):
            return cls.env["account.account"].create({"code": code, "name": name, "account_type": account_type})

        cls.capital = account("IAZK01", "Share Capital", "equity")
        cls.dividends = account("IAZK02", "Dividends", "equity")
        cls.loan = account("IAZK03", "Long-term Loan", "liability_non_current")
        cls.zakat_payable = account("IAZK04", "Zakat Provision", "liability_current")
        cls.equipment = account("IAZK05", "Equipment", "asset_fixed")
        cls.depreciation = account("IAZK06", "Depreciation", "expense_depreciation")
        cls.zakat = account("IAZK07", "Zakat Expense", "expense")
        Map = cls.env["ia.fs.account.map"]
        for acc, line in ((cls.capital, "Capital"), (cls.dividends, "DividendsDeclared"),
                          (cls.loan, "DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueNonCurrent"),
                          (cls.zakat_payable, "ZakatPayable"), (cls.zakat, "ZakatExpenses")):
            Map.create({"account_id": acc.id, "line": line})
        for day, debit, credit, amount in (
            ("2025-01-01", cls.cash, cls.capital, 10000.0),
            ("2025-06-01", cls.receivable, cls.revenue, 3000.0),
            ("2025-07-01", cls.equipment, cls.cash, 4000.0),
            ("2025-12-31", cls.depreciation, cls.equipment, 400.0),
            ("2026-02-01", cls.cash, cls.loan, 5000.0),
            ("2026-03-01", cls.cash, cls.receivable, 2000.0),
            ("2026-04-01", cls.receivable, cls.revenue, 6000.0),
            ("2026-05-01", cls.expense, cls.cash, 1000.0),
            ("2026-12-31", cls.depreciation, cls.equipment, 500.0),
            ("2026-12-31", cls.zakat, cls.zakat_payable, 250.0),
            ("2026-12-31", cls.dividends, cls.cash, 800.0),
        ):
            move = cls.env["account.move"].create({
                "move_type": "entry", "date": day, "journal_id": cls.misc.id,
                "line_ids": [
                    Command.create({"account_id": debit.id, "debit": amount, "name": "test"}),
                    Command.create({"account_id": credit.id, "credit": amount, "name": "test"}),
                ],
            })
            move.action_post()
        cls.Return = cls.env["ia.zakat.return"]

    def _return(self, **vals):
        ret = self.Return.create({"date_from": "2026-01-01", "date_to": "2026-12-31", **vals})
        ret.action_compute()
        return ret

    def _line(self, ret, code):
        return ret.line_ids.filtered(lambda l: l.code == code)

    def test_names_in_every_language(self):
        # a return computed by an Arabic user kept its names in Arabic only, so an English reader saw Arabic and the
        # other way round (manual check on zk20, 2027-01-02): the names are stored in every installed language
        self.env["res.lang"]._activate_lang("ar_001")

        def label(report, code):
            return "%s [%s]" % (code, report.env.lang or "en_US")

        def name(ret):
            return "Z [%s]" % (ret.env.lang or "en_US")

        with patch.object(self.registry["ia.financial.statement"], "_zakat_label", label), \
                patch.object(self.registry["ia.zakat.return"], "_zakat_name", name):
            ret = self.Return.with_context(lang="ar_001").create({"date_from": "2026-01-01", "date_to": "2026-12-31"})
            ret.action_compute()
        for lang in ("en_US", "ar_001"):
            ret_lang = ret.with_context(lang=lang)
            self.assertEqual(ret_lang.name, "Z [%s]" % lang)
            self.assertEqual(self._line(ret_lang, "Capital").name, "Capital [%s]" % lang)

    def test_base_from_books(self):
        ret = self._return()
        self.assertEqual(ret.name, "Zakat 2026")
        self.assertEqual(str(ret.date_due), "2027-04-30")
        self.assertAlmostEqual(self._line(ret, "Capital").amount, 10000.0)
        self.assertAlmostEqual(self._line(ret, "RetainedEarningsAccumulatedLosses").amount, 6050.0)
        self.assertAlmostEqual(ret.equity_total, 16050.0)
        self.assertAlmostEqual(ret.liability_total, 5000.0)
        self.assertAlmostEqual(ret.deduction_total, 3100.0)
        self.assertAlmostEqual(ret.liability_added, 3100.0)
        self.assertAlmostEqual(ret.book_profit, 4250.0)
        self.assertAlmostEqual(ret.adjustment_total, 250.0)
        self.assertAlmostEqual(ret.adjusted_profit, 4500.0)
        self.assertAlmostEqual(ret.zakat_base, 16300.0)
        self.assertEqual(ret.base_rule, "calculated")
        self.assertAlmostEqual(ret.rate_percent, 2.5777, places=4)
        self.assertAlmostEqual(ret.zakat_amount, 420.16)
        self.assertAlmostEqual(ret.zakat_charged, 250.0)
        self.assertAlmostEqual(ret.provision_difference, 170.16)
        self.assertEqual(ret.expense_account_id, self.zakat)
        self.assertEqual(ret.payable_account_id, self.zakat_payable)
        # the drill-down opens the journal items of the accounts behind the line
        action = self._line(ret, "PropertyPlantAndEquipment").action_open_entries()
        self.assertEqual(self.env["account.move.line"].search(action["domain"]).account_id, self.equipment)

    def test_manual_lines(self):
        ret = self._return()
        with self.assertRaises(ValidationError):
            self.env["ia.zakat.line"].create({"return_id": ret.id, "section": "equity", "name": "Partners' loan",
                                              "amount": 1000.0})
        self.env["ia.zakat.line"].create({"return_id": ret.id, "section": "equity", "name": "Partners' loan",
                                          "amount": 1000.0, "reason": "art. 30: loan of the partners, note 12"})
        self.assertAlmostEqual(ret.zakat_base, 17300.0)
        with self.assertRaises(UserError):
            self._line(ret, "Capital").amount = 1.0
        with self.assertRaises(UserError):
            self._line(ret, "Capital").unlink()
        # computing again keeps the manual line and reads the books again
        ret.action_compute()
        self.assertEqual(len(ret.line_ids.filtered("is_manual")), 1)
        self.assertAlmostEqual(ret.zakat_base, 17300.0)

    def test_leap_year_and_hijri(self):
        ret = self.Return.create({"date_from": "2024-01-01", "date_to": "2024-12-31"})
        self.assertAlmostEqual(ret.rate_percent, 2.5847, places=4)
        ret.hijri_year = True
        self.assertAlmostEqual(ret.rate_percent, 2.5, places=4)

    def test_overlap(self):
        self.Return.create({"date_from": "2026-01-01", "date_to": "2026-12-31"})
        with self.assertRaises(ValidationError):
            self.Return.create({"date_from": "2026-06-01", "date_to": "2027-05-31"})

    def test_provision_entry(self):
        ret = self._return()
        ret.action_create_provision()
        move = ret.provision_move_id
        self.assertEqual(move.state, "draft")
        self.assertEqual(str(move.date), "2026-12-31")
        debit = move.line_ids.filtered(lambda l: l.debit)
        self.assertEqual(debit.account_id, self.zakat)
        self.assertAlmostEqual(debit.debit, 170.16)
        with self.assertRaises(UserError):
            ret.action_create_provision()
        # once posted, the books hold the zakat due: nothing more to record
        move.action_post()
        ret.action_compute()
        self.assertAlmostEqual(ret.zakat_charged, 420.16)
        self.assertAlmostEqual(ret.provision_difference, 0.0)
        # the zakat charged is added back: the base does not change with the provision
        self.assertAlmostEqual(ret.zakat_base, 16300.0)

    def _user(self, login, *groups):
        return self.env["res.users"].create({
            "name": login, "login": login, "email": False,
            "company_id": self.company.id, "company_ids": [Command.set(self.company.ids)],
            self.env["res.users"]._fields.get("group_ids") and "group_ids" or "groups_id": [
                Command.set(self.env.ref("base.group_user").ids + [self.env.ref(g).id for g in groups])],
        })

    def test_states_and_rights(self):
        ret = self._return()
        # the one who computed cannot review, unless the company turns it off
        with self.assertRaises(UserError):
            ret.action_review()
        # another manager computed it: the review (which reads the books again) keeps that author
        # (the manual check on zk20 found every review refused, 2027-01-02)
        other = self._user("ia_zakat_manager2", "account.group_account_manager")
        ret.with_user(other).action_compute()
        ret.action_review()
        self.assertEqual(ret.state, "reviewed")
        self.assertEqual(ret.computed_by_id, other)
        self.assertEqual(ret.reviewed_by_id, self.env.user)
        ret.action_draft()
        self.company.ia_zakat_separate_review = False
        ret.action_compute()
        ret.action_review()
        self.assertEqual(ret.state, "reviewed")
        with self.assertRaises(UserError):
            ret.action_compute()
        with self.assertRaises(UserError):
            ret.action_file()  # no ZATCA number yet
        ret.zatca_reference = "ZK-2026-001"
        ret.action_file()
        self.assertEqual(ret.state, "filed")
        with self.assertRaises(UserError):
            ret.unlink()
        ret.action_draft()
        self.assertEqual(ret.state, "draft")
        self.assertFalse(ret.filed_date)
        # a draft return with its lines read from the books can be deleted (the database drops the lines)
        ret.unlink()
        self.assertFalse(ret.exists())

    def test_bookkeeper(self):
        """An accountant without Settings and without an email computes, adds lines and the provision, but does
        not review."""
        user = self._user("ia_zakat_bookkeeper", "account.group_account_user")
        ret = self._return().with_user(user)
        ret.action_compute()
        self.env["ia.zakat.line"].with_user(user).create({
            "return_id": ret.id, "section": "adjustment", "name": "Fine", "amount": 100.0,
            "reason": "disallowed cost, invoice 55"})
        line = ret.line_ids.filtered("is_manual")
        with self.assertRaises(UserError):
            ret.line_ids.filtered(lambda l: l.code == "Capital").action_remove()
        line.action_remove()
        self.assertFalse(line.exists())
        ret.action_create_provision()
        with self.assertRaises(AccessError):
            ret.action_review()

    def test_buttons_only(self):
        """What the buttons guard cannot be written around them through RPC (review 2027-01-02): the state, the
        authors, the book totals, a line posing as a line of the books, the year of a reviewed return."""
        user = self._user("ia_zakat_bookkeeper3", "account.group_account_user")
        ret = self._return()
        as_user = ret.with_user(user)
        for vals in ({"state": "reviewed"}, {"reviewed_by_id": user.id}, {"book_profit": 1.0}):
            with self.assertRaises(AccessError):
                as_user.write(vals)
        with self.assertRaises(AccessError):
            self.Return.with_user(user).with_context(default_state="filed").create(
                {"date_from": "2027-01-01", "date_to": "2027-12-31"})
        Line = self.env["ia.zakat.line"].with_user(user)
        with self.assertRaises(UserError):
            Line.create({"return_id": ret.id, "section": "equity", "name": "Capital", "amount": -9000.0,
                         "code": "Capital"})
        manual = Line.create({"return_id": ret.id, "section": "equity", "name": "Loan", "amount": 10.0,
                              "reason": "contract 7"})
        with self.assertRaises(UserError):
            manual.write({"code": "Capital"})
        ret.with_user(self._user("ia_zakat_manager3", "account.group_account_manager")).action_compute()
        ret.action_review()
        with self.assertRaises(UserError):
            ret.write({"hijri_year": True})
        with self.assertRaises(AccessError):
            as_user.write({"zatca_reference": "X"})
        ret.zatca_reference = "ZK-2026-002"  # the manager enters the ZATCA number

    def test_no_gate_by_context_or_computed_fields(self):
        """An RPC caller sends any context and may write any field the ORM computes: neither opens a gate (security
        review of phase 3 on zk20, 2027-01-02: {"ia_zakat_action": True} moved a return to reviewed, and a write
        set the zakat due to 1)."""
        self._invest()
        user = self._user("ia_zakat_bookkeeper4", "account.group_account_user")
        ret = self._return()
        ret.write({"investment_ids": [Command.create({
            "name": "UAE company", "kind": "foreign", "account_ids": [Command.set(self.invest_uae.ids)]})]})
        ret.action_compute()
        zakat = ret.zakat_amount
        old_keys = {"ia_zakat_action": True, "ia_zakat_compute": True}
        as_user = ret.with_user(user).with_context(**old_keys)
        with self.assertRaises(AccessError):
            as_user.write({"state": "reviewed", "reviewed_by_id": self.env.user.id})
        with self.assertRaises(AccessError):
            self.Return.with_user(user).with_context(default_state="filed", **old_keys).create(
                {"date_from": "2028-01-01", "date_to": "2028-12-31"})
        with self.assertRaises(UserError):
            self.env["ia.zakat.line"].with_user(user).with_context(**old_keys).create(
                {"return_id": ret.id, "section": "equity", "name": "Capital", "amount": -9000.0, "code": "Capital"})
        for vals in ({"zakat_amount": 1.0}, {"zakat_base": 1.0}, {"investment_zakat": 0.0}):
            with self.assertRaises(AccessError):
                ret.with_user(user).write(vals)
        inv = ret.investment_ids.with_user(user)
        with self.assertRaises(AccessError):
            inv.write({"deducted": True, "reason": "deducted", "zakat_due": 0.0})
        # a value given to create, or in the context, is replaced by the computation
        forged = self.env["ia.zakat.investment"].with_user(user).with_context(default_zakat_due=0.0).create({
            "return_id": ret.id, "name": "Forged", "kind": "foreign", "amount": 500.0, "deducted": True,
            "reason": "deducted"})
        self.assertFalse(forged.deducted)
        self.assertEqual(forged.reason, "not_paid")
        forged.unlink()
        draft = self.Return.with_user(user).create(
            {"date_from": "2028-01-01", "date_to": "2028-12-31", "zakat_amount": 99.0})
        self.assertEqual(draft.zakat_amount, 0.0)
        self.assertEqual(ret.zakat_amount, zakat)
        self.assertEqual(ret.state, "draft")

    # ------------------------------------------------------------------ mixed ownership (phase 2)
    # 60% subject to zakat: base of the share 16,300 x 60% = 9,780; zakat 9,780 x 2.5% x 365/354 = 252.10;
    # provision still to record 252.10 - 250 = 2.10.

    def _company_owners(self, *rows, company=None):
        company = company or self.company
        return self.env["ia.zakat.owner"].create([{
            "company_id": company.id, "name": name, "category": category, "share": share}
            for name, category, share in rows])

    def test_mixed_ownership(self):
        self._company_owners(("Saudi partner", "zakat", 60.0), ("Foreign partner", "income_tax", 40.0))
        ret = self._return()
        self.assertEqual(len(ret.owner_ids), 2)
        self.assertAlmostEqual(ret.zakat_share, 60.0)
        self.assertAlmostEqual(ret.income_tax_share, 40.0)
        self.assertAlmostEqual(ret.zakat_base, 16300.0)  # the limits use the whole company
        self.assertAlmostEqual(ret.zakat_base_share, 9780.0)
        self.assertAlmostEqual(ret.zakat_amount, 252.10)
        self.assertAlmostEqual(ret.provision_difference, 2.10)
        ret.action_create_provision()
        self.assertAlmostEqual(ret.provision_move_id.line_ids.filtered("debit").debit, 2.10)

    def test_ownership_is_a_snapshot(self):
        """The return keeps the shares at the end of its year; the company list changes later (art. 13/4)."""
        owners = self._company_owners(("Saudi partner", "zakat", 60.0), ("Foreign partner", "income_tax", 40.0))
        ret = self._return()
        owners[0].share, owners[1].share = 100.0 - 25.0, 25.0
        ret.action_compute()
        self.assertAlmostEqual(ret.zakat_share, 60.0)
        ret.action_take_company_owners()
        self.assertAlmostEqual(ret.zakat_share, 75.0)
        # no ownership at all: wholly Saudi, as in phase 1
        ret.owner_ids.unlink()
        self.assertAlmostEqual(ret.zakat_share, 100.0)
        self.assertAlmostEqual(ret.zakat_amount, 420.16)

    def test_ownership_total_and_lock(self):
        self._company_owners(("Saudi partner", "zakat", 60.0), ("Foreign partner", "income_tax", 30.0))
        ret = self._return()
        self.assertIn("90", ret.warning_html)
        ret.with_user(self._user("ia_zakat_manager4", "account.group_account_manager")).action_compute()
        with self.assertRaises(UserError):
            ret.action_review()
        ret.owner_ids[1].share = 40.0
        ret.action_review()
        self.assertEqual(ret.state, "reviewed")
        with self.assertRaises(UserError):
            ret.owner_ids[0].share = 70.0
        with self.assertRaises(UserError):
            ret.owner_ids[0].unlink()
        with self.assertRaises(UserError):
            self.env["ia.zakat.owner"].create({"company_id": self.company.id, "return_id": ret.id, "name": "X",
                                               "share": 1.0})
        with self.assertRaises(ValidationError):
            self._company_owners(("Nobody", "zakat", 0.0))
        # a line of the company list cannot be moved into a return
        with self.assertRaises(UserError):
            self._company_owners(("Other", "zakat", 5.0)).return_id = ret

    def test_wholly_income_tax(self):
        self._company_owners(("Foreign partner", "income_tax", 100.0))
        ret = self._return()
        self.assertAlmostEqual(ret.zakat_amount, 0.0)
        self.assertIn("art. 6/1", ret.warning_html)

    def test_ownership_bookkeeper(self):
        """The accountant takes and edits the ownership of a draft return, not the company list."""
        self._company_owners(("Saudi partner", "zakat", 60.0), ("Foreign partner", "income_tax", 40.0))
        user = self._user("ia_zakat_bookkeeper4", "account.group_account_user")
        ret = self.Return.with_user(user).create({"date_from": "2026-01-01", "date_to": "2026-12-31"})
        ret.action_compute()
        self.assertEqual(len(ret.owner_ids), 2)
        ret.owner_ids[0].share = 55.0
        ret.owner_ids[1].share = 45.0
        ret.action_take_company_owners()
        self.assertAlmostEqual(ret.zakat_share, 60.0)
        Owner = self.env["ia.zakat.owner"].with_user(user)
        company_list = Owner.search([("return_id", "=", False)])
        self.assertEqual(len(company_list), 2)  # read
        with self.assertRaises(AccessError):
            company_list[0].share = 10.0
        with self.assertRaises(AccessError):
            Owner.create({"company_id": self.company.id, "name": "Me", "share": 1.0})
        with self.assertRaises(AccessError):
            company_list.unlink()

    def test_ownership_companies(self):
        other = self.setup_other_company()["company"]
        self._company_owners(("Other partner", "income_tax", 100.0), company=other)
        self._company_owners(("Saudi partner", "zakat", 100.0))
        ret = self._return()
        self.assertEqual(ret.owner_ids.mapped("name"), ["Saudi partner"])
        with self.assertRaises(UserError):  # check_company: incompatible companies
            self.env["ia.zakat.owner"].create({"company_id": other.id, "return_id": ret.id, "name": "X",
                                               "share": 1.0})

    # ------------------------------------------------------------------ investments (phase 3)
    # 2026-06-30 the company buys from the bank a Saudi subsidiary (2,000, equity method) and 20% of a company in
    # the UAE (1,000, base 10,000 per its certificate). Cash becomes investments: total assets unchanged.
    # Nothing decided: kept 3,000 of 6,100 non-current assets, excluded 5,000 x 3,000 / 6,100 = 2,459.02
    # (art. 25/2), base 15,740.98, zakat 405.75.
    # Both deducted, the UAE one paid: base 15,200; zakat of the base 391.81 + of the investment
    # 10,000 x 20% x 2.5% x 365/354 = 51.55; total 443.36. The UAE one kept: base 15,380.33, zakat 396.46.

    def _invest(self):
        def account(code, name, line):
            acc = self.env["account.account"].create({"code": code, "name": name,
                                                      "account_type": "asset_non_current"})
            self.env["ia.fs.account.map"].create({"account_id": acc.id, "line": line})
            return acc
        self.invest_sa = account("IAZK08", "Investment in a Saudi subsidiary", "InvestmentAccountedForUsingEquityMethod")
        self.invest_uae = account("IAZK09", "Investment in a UAE company", "OtherNonCurrentAssets")
        move = self.env["account.move"].create({
            "move_type": "entry", "date": "2026-06-30", "journal_id": self.misc.id,
            "line_ids": [
                Command.create({"account_id": self.invest_sa.id, "debit": 2000.0, "name": "test"}),
                Command.create({"account_id": self.invest_uae.id, "debit": 1000.0, "name": "test"}),
                Command.create({"account_id": self.cash.id, "credit": 3000.0, "name": "test"}),
            ],
        })
        move.action_post()

    def _investments(self, ret, pay=True):
        ret.write({"investment_ids": [
            Command.create({"name": "Saudi subsidiary", "kind": "saudi", "registered": True,
                            "account_ids": [Command.set(self.invest_sa.ids)]}),
            Command.create({"name": "UAE company", "kind": "foreign", "pay_zakat": pay, "ownership": 20.0,
                            "investee_base": 10000.0, "account_ids": [Command.set(self.invest_uae.ids)]}),
        ]})
        ret.action_compute()
        return ret.investment_ids.sorted("id")

    def test_investments_undecided_stay_in_the_base(self):
        self._invest()
        ret = self._return()
        self.assertAlmostEqual(ret.ncl_excluded, 2459.02, places=2)
        self.assertAlmostEqual(ret.zakat_amount, 405.75)
        self.assertIn("tab Investments", ret.warning_html)

    def test_investments_deducted_and_paid(self):
        self._invest()
        ret = self._return()
        sa, uae = self._investments(ret)
        self.assertEqual((sa.amount, uae.amount), (2000.0, 1000.0))  # read from the accounts
        self.assertEqual((sa.deducted, sa.reason, uae.deducted), (True, "deducted", True))
        self.assertAlmostEqual(ret.investment_deducted, 3000.0)
        self.assertAlmostEqual(ret.zakat_base, 15200.0)
        self.assertAlmostEqual(uae.zakat_computed, 51.55)
        self.assertAlmostEqual(ret.zakat_base_amount, 391.81)
        self.assertAlmostEqual(ret.investment_zakat, 51.55)
        self.assertAlmostEqual(ret.zakat_amount, 443.36)
        self.assertAlmostEqual(ret.provision_difference, 193.36)
        self.assertAlmostEqual(uae.other_choice_total, 396.46)  # kept instead
        self.assertIn("art. 44/3", ret.warning_html)
        self.assertNotIn("tab Investments", ret.warning_html)
        # the certificate is the amount filed
        uae.certificate_zakat = 60.0
        self.assertAlmostEqual(ret.investment_zakat, 60.0)
        self.assertAlmostEqual(ret.zakat_amount, 451.81)
        self.assertNotIn("art. 44/3", ret.warning_html)

    def test_investment_amount_from_accounts_at_once(self):
        """Choosing the accounts in the form shows their balance at the end of the year before any computation
        (manual check on zk20, 2027-01-02: it stayed 0.00)."""
        self._invest()
        ret = self._return()
        with Form(ret) as form:
            with form.investment_ids.new() as line:
                line.name = "Saudi subsidiary"
                line.kind = "saudi"
                line.account_ids.add(self.invest_sa)
                self.assertEqual(line.amount, 2000.0)
        self.assertEqual(ret.investment_ids.amount, 2000.0)

    def test_investment_not_paid_is_apportioned(self):
        self._invest()
        ret = self._return()
        _sa, uae = self._investments(ret, pay=False)
        self.assertEqual((uae.deducted, uae.reason, uae.zakat_due), (False, "not_paid", 0.0))
        self.assertAlmostEqual(ret.investment_deducted, 2000.0)
        self.assertAlmostEqual(ret.ncl_excluded, 819.67, places=2)
        self.assertAlmostEqual(ret.zakat_amount, 396.46)
        self.assertAlmostEqual(uae.other_choice_total, 443.36)  # paid instead
        # held for trading or current: never deducted, whatever the rest says
        uae.write({"pay_zakat": True, "trading": True})
        self.assertEqual((uae.deducted, uae.reason), (False, "trading"))
        uae.write({"trading": False, "is_current": True})
        self.assertEqual((uae.deducted, uae.reason), (False, "current"))
        self.assertAlmostEqual(ret.investment_deducted, 2000.0)

    def test_investments_mixed_ownership(self):
        self._invest()
        self._company_owners(("Saudi partner", "zakat", 60.0), ("Foreign partner", "income_tax", 40.0))
        ret = self._return()
        self._investments(ret)
        self.assertAlmostEqual(ret.zakat_base_amount, 235.08)
        self.assertAlmostEqual(ret.investment_zakat, 30.93)
        self.assertAlmostEqual(ret.zakat_amount, 266.01)
        self.assertIn("share subject to zakat", ret.warning_html)

    def test_investments_exceed_and_lock(self):
        ret = self._return()  # no investment in the books: nothing to move
        ret.write({"investment_ids": [Command.create({"name": "Typed twice", "kind": "saudi", "registered": True,
                                                      "amount": 500.0})]})
        self.assertIn("exceed", ret.warning_html)
        with self.assertRaises(UserError):
            ret.action_review()
        ret.investment_ids.registered = False
        self.assertEqual(ret.investment_ids.reason, "not_registered")
        ret.with_user(self._user("ia_zakat_manager5", "account.group_account_manager")).action_compute()
        ret.action_review()
        with self.assertRaises(UserError):
            ret.investment_ids.amount = 100.0
        with self.assertRaises(UserError):
            ret.investment_ids.unlink()
        with self.assertRaises(UserError):
            self.env["ia.zakat.investment"].create({"return_id": ret.id, "name": "X", "kind": "deposit"})
        with self.assertRaises(ValidationError):
            self._return(date_from="2025-01-01", date_to="2025-12-31").write({"investment_ids": [
                Command.create({"name": "X", "kind": "foreign", "ownership": 120.0})]})

    def test_take_previous_investments(self):
        self._invest()
        old = self._return(date_from="2025-01-01", date_to="2025-12-31")
        old.write({"investment_ids": [Command.create({
            "name": "UAE company", "kind": "foreign", "pay_zakat": True, "ownership": 20.0, "investee_base": 9000.0,
            "certificate_zakat": 45.0, "account_ids": [Command.set(self.invest_uae.ids)]})]})
        ret = self._return()
        ret.action_take_previous_investments()
        inv = ret.investment_ids
        self.assertEqual((inv.name, inv.kind, inv.pay_zakat, inv.ownership), ("UAE company", "foreign", True, 20.0))
        self.assertEqual((inv.investee_base, inv.certificate_zakat), (0.0, 0.0))  # one year's figures
        ret.action_compute()
        self.assertEqual(inv.amount, 1000.0)
        # a copied return keeps the names of its lines (Odoo 20 adds "(copy)" to a `name` without copy=True)
        self._company_owners(("Saudi partner", "zakat", 100.0))
        ret.action_take_company_owners()
        dup = ret.copy({"date_from": "2027-01-01", "date_to": "2027-12-31"})
        self.assertEqual(dup.investment_ids.name, "UAE company")
        self.assertEqual(dup.owner_ids.name, "Saudi partner")
        with self.assertRaises(UserError):
            old.action_take_previous_investments()  # nothing before 2025

    def test_investment_bookkeeper(self):
        """The accountant (no email, no settings) lists and answers the investments of a draft return."""
        self._invest()
        user = self._user("ia_zakat_bookkeeper5", "account.group_account_user")
        ret = self.Return.with_user(user).create({"date_from": "2026-01-01", "date_to": "2026-12-31"})
        ret.action_compute()
        self._investments(ret)
        self.assertAlmostEqual(ret.zakat_amount, 443.36)
        ret.investment_ids[1].pay_zakat = False
        self.assertAlmostEqual(ret.zakat_amount, 396.46)
        ret.investment_ids[1].unlink()
        self.assertEqual(len(ret.investment_ids), 1)

    def test_investment_companies(self):
        other = self.setup_other_company()["company"]
        foreign_account = self.env["account.account"].with_company(other).create({
            "code": "IAZK10", "name": "Other company investment", "account_type": "asset_non_current"})
        ret = self._return()
        with self.assertRaises(UserError):  # check_company: incompatible companies
            ret.write({"investment_ids": [Command.create({"name": "X", "kind": "saudi",
                                                          "account_ids": [Command.set(foreign_account.ids)]})]})

    def test_worksheet_pdf_and_excel(self):
        # one dictionary feeds the PDF and the Excel: both show the figures of the return, with their articles
        import zipfile
        from io import BytesIO

        from odoo.addons.ia_zakat.controllers.main import IaZakatController

        self._invest()
        self._company_owners(("Saudi partner", "zakat", 60.0), ("Foreign partner", "income_tax", 40.0))
        ret = self._return()
        self._investments(ret)
        ret.write({"line_ids": [Command.create({"section": "current", "name": "Spare parts", "amount": 100.0,
                                                "reason": "Art. 25/3: not for sale"})]})
        data = ret._worksheet_data()
        self.assertEqual([s["key"] for s in data["sections"]],
                         ["equity", "liability", "deduction", "kept", "current", "adjustment"])
        steps = {s["key"]: s for s in data["steps"]}
        self.assertAlmostEqual(steps["zakat_amount"]["value"], ret.zakat_amount)
        self.assertAlmostEqual(steps["zakat_base_share"]["value"], ret.zakat_base_share)
        self.assertEqual(steps["base_maximum"]["article"], "28")
        self.assertEqual(steps["rate_percent"]["fmt"], "2.5777%")
        self.assertIn("base_rule", steps)
        self.assertIn("investment_zakat", steps)
        self.assertEqual(len(data["owners"]), 2)
        self.assertEqual(len(data["investments"]), 2)
        self.assertEqual(data["sections"][4]["rows"][0]["reason"], "Art. 25/3: not for sale")

        html = self.env["ir.actions.report"]._render_qweb_html(
            "ia_zakat.action_report_ia_zakat_worksheet", ret.ids)[0].decode()
        for text in (ret.name, "Spare parts", "Foreign partner", "Saudi subsidiary",
                     steps["zakat_amount"]["fmt"], "2.5777%"):
            self.assertIn(text, html)
        # an admin of a company without a document layout first gets Odoo's layout window, which carries the print
        action = ret.action_print_worksheet()
        self.assertEqual(action.get("report_name") or action["context"]["report_action"]["report_name"],
                         "ia_zakat.report_ia_zakat_worksheet")
        action = ret.with_context(discard_logo_check=True).action_print_worksheet()
        self.assertEqual(action["report_name"], "ia_zakat.report_ia_zakat_worksheet")

        content = IaZakatController()._ia_zakat_xlsx(data)
        with zipfile.ZipFile(BytesIO(content)) as book:
            strings = book.read("xl/sharedStrings.xml").decode()
            sheet = book.read("xl/worksheets/sheet1.xml").decode()
        for text in ("Spare parts", "Foreign partner", "Saudi subsidiary", "Art. 25/3: not for sale"):
            self.assertIn(text, strings)
        self.assertIn("<v>%s</v>" % round(ret.zakat_amount, 2), sheet)
        self.assertEqual(ret.action_export_worksheet()["url"], "/ia_zakat/worksheet/%s/xlsx" % ret.id)

        # the Excel route finds the return with search(), under the user's rules: a user of another company does not
        other = self.setup_other_company()["company"]
        stranger = self._user("ia_zakat_stranger", "account.group_account_user")
        stranger.write({"company_ids": [Command.set(other.ids)], "company_id": other.id})
        self.assertFalse(self.Return.with_user(stranger).search([("id", "=", ret.id)]))
        user = self._user("ia_zakat_reader", "account.group_account_user")
        self.assertEqual(self.Return.with_user(user).search([("id", "=", ret.id)]), ret)
