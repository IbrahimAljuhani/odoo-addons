# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Fixed assets: creation from a vendor bill, the depreciation schedule, sale and disposal, the setup
wizard and the depreciation schedule report.

Known answer (the same scenario was run on the Odoo Mates assets module in the lab, 2027-01-01):
a vehicle of 120,000 bought on 15 January 2026, 60 months straight line, gives 1,096.77 for January
(17/31 of 2,000), then 2,000 a month, 23,096.77 for 2026 and 903.23 in January 2031. Sold for 110,000 on
31 December 2026: book value 96,903.23, gain 13,096.77, and the asset accounts are back to zero.
"""
import unittest
from datetime import date

from freezegun import freeze_time

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.modules.registry import Registry
from odoo.tests import Form, new_test_user, tagged
from odoo.tests.common import get_db_name

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


class IaAssetsCommon(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        Account = cls.env["account.account"]

        def account(code, name, account_type):
            return Account.create({"code": code, "name": name, "account_type": account_type,
                                   "company_ids": [Command.set(cls.company.ids)]})

        cls.acc_vehicles = account("111290", "Test Vehicles", "asset_fixed")
        cls.acc_accumulated = account("111390", "Test Accumulated Depreciation", "asset_fixed")
        cls.acc_expense = account("424390", "Test Depreciation of Vehicles", "expense_depreciation")
        cls.acc_gain = account("510690", "Test Gain on Assets", "income_other")
        cls.acc_loss = account("440790", "Test Loss on Assets", "expense")
        cls.company.write({"ia_asset_gain_account_id": cls.acc_gain.id, "ia_asset_loss_account_id": cls.acc_loss.id})
        cls.category = cls.env["ia.asset.category"].create({
            "name": "Vehicles",
            "account_asset_id": cls.acc_vehicles.id,
            "account_depreciation_id": cls.acc_accumulated.id,
            "account_expense_id": cls.acc_expense.id,
            "journal_id": cls.company_data["default_journal_misc"].id,
            "method_number": 60,
            "tax_group": "3",
        })

    def _bill(self, amount=120000.0, when="2026-01-15", quantity=1, post=True):
        bill = self.env["account.move"].create({
            "move_type": "in_invoice",
            "partner_id": self.partner_a.id,
            "invoice_date": when,
            "date": when,
            "invoice_line_ids": [Command.create({
                "name": "Delivery van",
                "quantity": quantity,
                "price_unit": amount / quantity,
                "account_id": self.acc_vehicles.id,
                "tax_ids": [Command.set(self.company_data["default_tax_purchase"].ids)],
            })],
        })
        if post:
            bill.action_post()
        return bill

    def _asset(self, **values):
        return self.env["ia.asset"].create({
            "name": "Van", "category_id": self.category.id, "original_value": 60000.0,
            "acquisition_date": date(2026, 1, 1), **values})

    def _balance(self, account, until="2099-12-31"):
        return sum(self.env["account.move.line"].search([
            ("account_id", "=", account.id), ("parent_state", "=", "posted"), ("date", "<=", until),
        ]).mapped("balance"))


@tagged("post_install", "-at_install")
class TestIaAssets(IaAssetsCommon):

    # ------------------------------------------------------------------ bill and schedule
    @freeze_time("2026-12-31")
    def test_bill_creates_asset_and_schedule(self):
        bill = self._bill()
        asset = bill.ia_asset_ids
        self.assertEqual(len(asset), 1)
        self.assertEqual(asset.state, "open")
        self.assertEqual(asset.original_value, 120000.0, "the cost is the amount before the recoverable VAT")
        self.assertEqual(asset.acquisition_date, date(2026, 1, 15))
        self.assertEqual(asset.ownership_doc_type, "invoice")
        moves = asset.depreciation_move_ids.sorted("date")
        self.assertEqual(len(moves), 61)
        self.assertEqual(moves[0].date, date(2026, 1, 31))
        self.assertAlmostEqual(moves[0].ia_asset_depreciation, 1096.77)
        self.assertAlmostEqual(moves[1].ia_asset_depreciation, 2000.0)
        self.assertAlmostEqual(moves[-1].ia_asset_depreciation, 903.23)
        self.assertEqual(moves[-1].date, date(2031, 1, 31))
        self.assertAlmostEqual(sum(moves.mapped("ia_asset_depreciation")), 120000.0)
        posted = moves.filtered(lambda m: m.state == "posted")
        self.assertEqual(len(posted), 12, "the months up to today are posted")
        self.assertAlmostEqual(sum(posted.mapped("ia_asset_depreciation")), 23096.77)
        self.assertEqual(set((moves - posted).mapped("auto_post")), {"at_date"}, "Odoo posts the rest on their date")
        self.assertAlmostEqual(asset.book_value, 96903.23)
        line_accounts = posted[1].line_ids.mapped(lambda l: (l.account_id, l.balance))
        self.assertIn((self.acc_expense, 2000.0), line_accounts)
        self.assertIn((self.acc_accumulated, -2000.0), line_accounts)
        self.assertEqual(posted[1].ia_asset_move_type, "depreciation")

    @freeze_time("2026-12-31")
    def test_sale_with_gain(self):
        asset = self._bill().ia_asset_ids
        invoice = self.env["account.move"].create({
            "move_type": "out_invoice",
            "partner_id": self.partner_b.id,
            "invoice_date": "2026-12-31",
            "invoice_line_ids": [Command.create({
                "name": "Sale of the delivery van", "quantity": 1, "price_unit": 110000.0,
                "account_id": self.acc_vehicles.id,
                "tax_ids": [Command.set(self.company_data["default_tax_sale"].ids)],
            })],
        })
        invoice.action_post()
        wizard = Form(self.env["ia.asset.dispose"].with_context(default_asset_id=asset.id))
        wizard.date = date(2026, 12, 31)
        wizard.invoice_ids.add(invoice)
        wizard = wizard.save()
        self.assertAlmostEqual(wizard.sale_amount, 110000.0)
        wizard.action_confirm()

        self.assertEqual(asset.state, "close")
        self.assertEqual(asset.disposal_move_id.state, "posted", "the disposal entry is posted, not left in draft")
        self.assertEqual(asset.disposal_move_id.ia_asset_move_type, "disposal")
        self.assertAlmostEqual(asset.disposal_gain, 13096.77)
        self.assertAlmostEqual(self._balance(self.acc_gain), -13096.77)
        self.assertAlmostEqual(self._balance(self.acc_vehicles), 0.0)
        self.assertAlmostEqual(self._balance(self.acc_accumulated), 0.0)
        self.assertFalse(asset.depreciation_move_ids.filtered(lambda m: m.state == "draft"))
        self.assertEqual(asset.book_value, 0.0)

    @freeze_time("2027-03-15")
    def test_scrap_mid_month(self):
        asset = self._bill().ia_asset_ids
        wizard = self.env["ia.asset.dispose"].create({"asset_id": asset.id, "action": "scrap",
                                                     "date": date(2027, 3, 15), "note": "Accident"})
        wizard.action_confirm()
        # 17/31 + 13 months + 15/31 of 2,000
        self.assertAlmostEqual(asset.depreciated_value, 28064.52)
        self.assertAlmostEqual(self._balance(self.acc_loss), 120000.0 - 28064.52)
        self.assertAlmostEqual(self._balance(self.acc_vehicles), 0.0)
        self.assertAlmostEqual(self._balance(self.acc_accumulated), 0.0)
        self.assertEqual(asset.disposal_note, "Accident")

    def test_sale_needs_invoice_lines_and_gain_accounts(self):
        asset = self._asset()
        asset.action_confirm()
        wizard = self.env["ia.asset.dispose"].create({"asset_id": asset.id, "action": "sell"})
        with self.assertRaises(UserError):
            wizard.action_confirm()
        vendor_line = self._bill().invoice_line_ids
        wizard.sale_line_ids = vendor_line
        with self.assertRaises(UserError, msg="only lines of posted customer invoices record a sale"):
            wizard.action_confirm()
        self.company.write({"ia_asset_gain_account_id": False, "ia_asset_loss_account_id": False})
        wizard = self.env["ia.asset.dispose"].create({"asset_id": asset.id, "action": "scrap"})
        with self.assertRaises(UserError):
            wizard.action_confirm()

    @freeze_time("2026-12-31")
    def test_accountant_without_settings_right(self):
        """The web client sends every value of a new wizard: nothing may write on the company as the user."""
        user = new_test_user(self.env, login="ia_assets_accountant", groups="account.group_account_user",
                             company_id=self.company.id, company_ids=self.company.ids)
        manager = new_test_user(self.env, login="ia_assets_manager", groups="account.group_account_manager",
                                company_id=self.company.id, company_ids=self.company.ids)
        # Odoo 18: message_post refuses a user without an email address; the disposal note must not need one
        user.partner_id.email = False
        asset = self._bill().ia_asset_ids
        wizard = Form(self.env["ia.asset.dispose"].with_user(user).with_context(default_asset_id=asset.id))
        wizard.action = "scrap"
        wizard.save().action_confirm()
        self.assertEqual(asset.state, "close")

        self.company.write({"ia_asset_gain_account_id": False, "ia_asset_loss_account_id": False})
        setup = Form(self.env["ia.asset.setup"].with_user(manager))
        setup.gain_account_id = self.acc_gain
        setup.loss_account_id = self.acc_loss
        setup.save().action_apply()
        self.assertEqual(self.company.ia_asset_loss_account_id, self.acc_loss)

    # ------------------------------------------------------------------ method
    @freeze_time("2026-06-30")
    def test_opening_depreciation(self):
        asset = self._asset(acquisition_date=date(2024, 1, 1), opening_depreciation=24000.0,
                            opening_date=date(2025, 12, 31))
        asset.action_confirm()
        moves = asset.depreciation_move_ids.sorted("date")
        self.assertEqual(moves[0].date, date(2026, 1, 31), "nothing is created up to the cut-off date")
        self.assertAlmostEqual(moves[0].ia_asset_depreciation, 1000.0)
        self.assertEqual(len(moves), 36)
        self.assertEqual(len(moves.filtered(lambda m: m.state == "posted")), 6)
        self.assertAlmostEqual(asset.depreciated_value, 30000.0)

        # a depreciation before Odoo that differs from the straight line is caught up by the first entry
        other = self._asset(acquisition_date=date(2024, 1, 1), opening_depreciation=24500.0,
                            opening_date=date(2025, 12, 31))
        other.action_confirm()
        self.assertAlmostEqual(other.depreciation_move_ids.sorted("date")[0].ia_asset_depreciation, 500.0)

    def test_yearly_rate_equals_months(self):
        by_rate = self._asset(duration_mode="rate", method_rate=25.0)
        by_months = self._asset(method_number=48)
        self.assertEqual(by_rate._ia_months(), 48)
        self.assertEqual(by_rate._ia_board(), by_months._ia_board())
        self.assertEqual(len(by_rate._ia_board()), 48, "started on the 1st: 48 full months")

    def test_salvage_value(self):
        asset = self._asset(salvage_value=6000.0, method_number=12)
        board = asset._ia_board()
        self.assertAlmostEqual(sum(amount for _day, amount in board), 54000.0)
        self.assertAlmostEqual(board[0][1], 4500.0)

    def test_checks(self):
        with self.assertRaises(ValidationError):
            self._asset(salvage_value=70000.0)
        with self.assertRaises(ValidationError):
            self._asset(opening_depreciation=1000.0)  # no cut-off date
        with self.assertRaises(ValidationError):
            self._asset(duration_mode="rate", method_rate=0.0)
        asset = self._asset()
        asset.action_confirm()
        with self.assertRaises(UserError):
            asset.original_value = 1.0

    @freeze_time("2026-12-31")
    def test_lock_date_moves_entries_to_the_open_period(self):
        """Odoo 20 does not refuse an entry dated in a locked period: posting moves it to the first open day,
        as for any other entry. The depreciation is not lost, only dated after the lock."""
        self.company.fiscalyear_lock_date = date(2026, 6, 30)
        asset = self._asset(name="Locked van")
        asset.action_confirm()
        posted = asset.depreciation_move_ids.filtered(lambda m: m.state == "posted")
        self.assertEqual(len(posted), 12)
        self.assertTrue(all(move.date > date(2026, 6, 30) for move in posted))
        self.assertAlmostEqual(asset.depreciated_value, 12000.0)

    def test_fields_given_at_create_keep_the_others_from_the_category(self):
        asset = self._asset(method_number=48)
        self.assertEqual(asset.method_number, 48)
        self.assertEqual(asset.duration_mode, "months")
        self.assertEqual(asset.account_asset_id, self.acc_vehicles)
        self.assertEqual(asset.journal_id, self.company_data["default_journal_misc"])

    @freeze_time("2026-03-31")
    def test_set_to_draft_and_delete(self):
        asset = self._asset(acquisition_date=date(2026, 4, 1))
        asset.action_confirm()
        self.assertFalse(asset.depreciation_move_ids.filtered(lambda m: m.state == "posted"))
        asset.action_set_to_draft()
        self.assertFalse(asset.depreciation_move_ids)
        asset.unlink()

        posted = self._asset()
        posted.action_confirm()
        with self.assertRaises(UserError):
            posted.unlink()
        # posted depreciation goes too: a wrong asset is corrected in one click
        posted.action_set_to_draft()
        self.assertEqual(posted.state, "draft")
        self.assertFalse(posted.move_ids)
        posted.unlink()

    def test_set_to_draft_respects_locks_and_audit_trail(self):
        asset = self._asset()
        asset.action_confirm()
        self.company.fiscalyear_lock_date = date(2026, 6, 30)
        with self.assertRaises(UserError, msg="an entry of a locked period is never taken back"):
            asset.action_set_to_draft()
        self.assertEqual(asset.state, "open")
        self.assertTrue(asset.depreciation_move_ids.filtered(lambda m: m.state == "posted" and m.date <= date(2026, 6, 30)))

        self.company.fiscalyear_lock_date = False
        self.company.check_account_audit_trail = True
        posted = asset.depreciation_move_ids.filtered(lambda m: m.state == "posted")
        asset.action_set_to_draft()
        self.assertFalse(asset.move_ids)
        self.assertEqual(set(posted.exists().mapped("state")), {"cancel"},
                         "with the audit trail on, the posted entries are cancelled and kept, not deleted")
        self.assertEqual(len(posted.exists()), len(posted))

    # ------------------------------------------------------------------ bills
    def test_bill_reset_to_draft(self):
        with freeze_time("2026-01-20"):
            bill = self._bill()
            asset = bill.ia_asset_ids
            self.assertFalse(asset.move_ids.filtered(lambda m: m.state == "posted"))
            bill.button_draft()
            self.assertFalse(asset.exists(), "an asset without posted entries leaves with its bill")
        with freeze_time("2026-03-31"):
            bill.action_post()
            asset = bill.ia_asset_ids
            self.assertEqual(len(asset.depreciation_move_ids.filtered(lambda m: m.state == "posted")), 3)
            bill.button_draft()
            self.assertFalse(asset.exists(), "a wrong bill is corrected in one click, posted depreciation included")
            bill.action_post()
            asset = bill.ia_asset_ids
            self.env["ia.asset.dispose"].create({"asset_id": asset.id, "action": "scrap",
                                                "date": date(2026, 3, 31)}).action_confirm()
            with self.assertRaises(UserError, msg="a sold or scrapped asset is corrected with a credit note"):
                bill.button_draft()

    @freeze_time("2026-01-20")
    def test_split_units_and_draft_assets(self):
        self.category.write({"split_units": True, "confirm_from_bill": False})
        assets = self._bill(amount=10000.0, quantity=3).ia_asset_ids
        self.assertEqual(len(assets), 3)
        self.assertEqual(set(assets.mapped("state")), {"draft"})
        self.assertAlmostEqual(sum(assets.mapped("original_value")), 10000.0)

    @freeze_time("2026-01-20")
    def test_bill_without_category_creates_nothing(self):
        self.category.create_from_bill = False
        self.assertFalse(self._bill().ia_asset_ids)

    @freeze_time("2026-01-20")
    def test_invoicing_user_posts_a_bill_with_an_asset(self):
        user = new_test_user(self.env, login="ia_assets_billing", groups="account.group_account_invoice",
                             company_id=self.company.id, company_ids=self.company.ids)
        bill = self._bill(post=False)
        bill.with_user(user).action_post()
        self.assertEqual(len(bill.ia_asset_ids), 1)
        with self.assertRaises(AccessError):
            self.env["ia.asset"].with_user(user).search([]).read(["name"])

    # ------------------------------------------------------------------ setup wizard
    def test_setup_wizard_without_saudi_chart(self):
        wizard = self.env["ia.asset.setup"].create({})
        if self.env["account.chart.template"].with_company(self.company).ref("sa_account_106004", raise_if_not_found=False):
            self.skipTest("the test company has the Saudi chart")
        self.assertFalse(wizard.line_ids)
        self.assertTrue(wizard.note)
        self.assertEqual(wizard.gain_account_id, self.acc_gain, "the accounts set before are kept")
        self.assertEqual(wizard.journal_id, self.company_data["default_journal_misc"],
                         "the chart's Miscellaneous Operations journal, not the first general journal")
        other_asset = self.env["account.account"].create({
            "code": "110890", "name": "Test Furniture", "account_type": "asset_fixed",
            "company_ids": [Command.set(self.company.ids)]})
        wizard.line_ids = [Command.create({"name": "Furniture", "account_asset_id": other_asset.id,
                                           "new_depreciation_code": "110891",
                                           "account_expense_id": self.acc_expense.id, "method_number": 120})]
        wizard.action_apply()
        category = self.env["ia.asset.category"].search([("account_asset_id", "=", other_asset.id)])
        self.assertEqual(category.method_number, 120)
        self.assertEqual(category.account_depreciation_id.code, "110891")
        self.assertEqual(category.account_depreciation_id.account_type, "asset_fixed")

    # ------------------------------------------------------------------ report
    @freeze_time("2026-12-31")
    def test_schedule_report(self):
        asset = self._bill().ia_asset_ids
        self.env["ia.asset.dispose"].create({"asset_id": asset.id, "action": "scrap",
                                            "date": date(2026, 12, 31)}).action_confirm()
        self._asset(name="Old van", acquisition_date=date(2025, 1, 1), method_number=12).action_confirm()
        report = self.env["ia.asset.schedule"].create({"date_from": date(2026, 1, 1), "date_to": date(2026, 12, 31)})
        data = report._ia_data()
        total = data["columns"][-1]["values"]
        self.assertAlmostEqual(total["cost_opening"], 60000.0)
        self.assertAlmostEqual(total["cost_additions"], 120000.0)
        self.assertAlmostEqual(total["cost_disposals"], 120000.0)
        self.assertAlmostEqual(total["cost_closing"], 60000.0)
        self.assertAlmostEqual(total["dep_opening"], 60000.0)
        self.assertAlmostEqual(total["dep_charge"], 23096.77)
        self.assertAlmostEqual(total["dep_closing"], 60000.0)
        self.assertAlmostEqual(total["nbv_closing"], 0.0)
        # the schedule agrees with the books
        self.assertAlmostEqual(total["cost_closing"], self._balance(self.acc_vehicles, "2026-12-31") + 60000.0,
                               msg="the old van was never booked on the account; the rest matches it")
        self.assertEqual(len(data["register"]), 2)
        scrapped = next(row for row in data["register"] if row["disposal"])
        # a disposed asset shows its values on the disposal day, not a cost with zero depreciation
        self.assertAlmostEqual(scrapped["cost"], 120000.0)
        self.assertAlmostEqual(scrapped["depreciation"], 23096.77)
        self.assertAlmostEqual(scrapped["book_value"], 96903.23)
        self.assertIn("2026", data["period"])
        action = report.action_export_xlsx()
        self.assertTrue(report.xlsx_file)
        self.assertIn("/web/content/ia.asset.schedule/", action["url"])
        pdf = self.env["ir.actions.report"]._render_qweb_html("ia_assets.action_report_ia_asset_schedule", report.ids)[0]
        self.assertIn(b"Vehicles", pdf)

    def test_schedule_wrong_dates(self):
        report = self.env["ia.asset.schedule"].create({"date_from": date(2026, 2, 1), "date_to": date(2026, 1, 1)})
        with self.assertRaises(UserError):
            report.action_print_pdf()

    # ------------------------------------------------------------------ companies
    def test_multi_company_isolation(self):
        other = self.setup_other_company(name="Other Co")["company"]
        asset = self._asset()
        user = new_test_user(self.env, login="ia_assets_other", groups="account.group_account_user",
                             company_id=other.id, company_ids=other.ids)
        self.assertFalse(self.env["ia.asset"].with_user(user).search([("id", "=", asset.id)]))
        self.assertFalse(self.env["ia.asset.category"].with_user(user).search([("id", "=", self.category.id)]))


@tagged("post_install", "-at_install")
class TestIaAssetsSaudiSetup(AccountTestInvoicingCommon):
    """The setup wizard on the Saudi chart (runs when l10n_sa is installed in the test database)."""

    chart_template = "sa"

    @classmethod
    def setUpClass(cls):
        if "l10n_sa" not in Registry(get_db_name())._init_modules:
            raise unittest.SkipTest("l10n_sa is not installed in the test database")
        super().setUpClass()

    def test_one_category_per_account_with_its_own_accounts(self):
        wizard = self.env["ia.asset.setup"].create({})
        self.assertEqual(len(wizard.line_ids), 4)
        self.assertEqual(wizard.loss_account_id.code, "400052")
        self.assertEqual(wizard.gain_account_id.code, "500013")
        by_code = {line.account_asset_id.code: line for line in wizard.line_ids}
        self.assertEqual(by_code["106004"].account_depreciation_id.code, "106009")
        self.assertEqual(by_code["106004"].account_expense_id.code, "400066")
        self.assertEqual(by_code["106004"].method_number, 60)
        self.assertEqual(by_code["106003"].method_number, 36)
        self.assertFalse(wizard.line_ids.filtered("new_depreciation_code"), "the chart has every account already")
        wizard.action_apply()
        categories = self.env["ia.asset.category"].search([("company_id", "=", self.env.company.id)])
        self.assertEqual(len(categories), 4)
        self.assertEqual(len(set(categories.mapped("account_depreciation_id"))), 4,
                         "every category has its own accumulated depreciation account")
        self.assertFalse(self.env["ia.asset.setup"].create({}).line_ids, "a second run proposes nothing twice")
