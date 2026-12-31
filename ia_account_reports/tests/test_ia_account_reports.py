# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Trial Balance and General Ledger on a small, known set of entries.

Books (fiscal year = calendar year):
  2025-03-01  receivable 1,000 / revenue 1,000      (previous year: revenue goes to "Undistributed")
  2026-02-01  expense 400 / receivable 400           (this year, before the period)
  2026-03-15  receivable 250 / revenue 250           (in the period, sale journal)
  2026-03-20  expense 99 / receivable 99             (draft, in the period)
Report: 1 to 31 March 2026.
"""
import io
import zipfile

from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

from ..controllers.main import IaAccountReportController


@tagged("post_install", "-at_install")
class TestIaAccountReports(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.write({"fiscalyear_last_day": 31, "fiscalyear_last_month": "12"})
        cls.receivable = cls.company_data["default_account_receivable"]
        cls.revenue = cls.company_data["default_account_revenue"]
        cls.expense = cls.company_data["default_account_expense"]
        cls.misc = cls.company_data["default_journal_misc"]
        cls.sale = cls.company_data["default_journal_sale"]
        cls._entry("2025-03-01", cls.receivable, cls.revenue, 1000.0, cls.misc)
        cls._entry("2026-02-01", cls.expense, cls.receivable, 400.0, cls.misc)
        cls._entry("2026-03-15", cls.receivable, cls.revenue, 250.0, cls.sale, entry_type="entry")
        cls._entry("2026-03-20", cls.expense, cls.receivable, 99.0, cls.misc, post=False)
        cls.Report = cls.env["ia.account.report"]

    @classmethod
    def _entry(cls, day, debit_account, credit_account, amount, journal, post=True, entry_type="entry"):
        move = cls.env["account.move"].create({
            "move_type": entry_type, "date": day, "journal_id": journal.id,
            "line_ids": [
                (0, 0, {"account_id": debit_account.id, "debit": amount, "credit": 0.0, "name": "test"}),
                (0, 0, {"account_id": credit_account.id, "debit": 0.0, "credit": amount, "name": "test"}),
            ],
        })
        if post:
            move.action_post()
        return move

    def _tb(self, **options):
        options = {"report": "trial_balance", "date_from": "2026-03-01", "date_to": "2026-03-31",
                   "group_by": "none", **options}
        return self.Report.get_report(options)

    def _rows(self, data):
        return {row["account_id"]: row for group in data["groups"] for row in group["rows"]}

    def test_trial_balance_figures(self):
        data = self._tb()
        rows = self._rows(data)
        rec, rev, exp, und = rows[self.receivable.id], rows[self.revenue.id], rows[self.expense.id], rows[False]
        self.assertAlmostEqual(rec["opening"], 600.0)
        self.assertAlmostEqual(rec["debit"], 250.0)
        self.assertAlmostEqual(rec["closing"], 850.0)
        self.assertAlmostEqual(rev["opening"], 0.0, msg="income starts at the fiscal year")
        self.assertAlmostEqual(rev["credit"], 250.0)
        self.assertAlmostEqual(exp["opening"], 400.0)
        self.assertAlmostEqual(exp["debit"], 0.0, msg="the draft entry is left out by default")
        self.assertAlmostEqual(und["opening"], -1000.0, msg="last year's revenue is undistributed")
        self.assertFalse(data["warnings"])

    def test_trial_balance_balances(self):
        rows = list(self._rows(self._tb()).values())
        for left, right in (("opening_debit", "opening_credit"), ("debit", "credit"), ("closing_debit", "closing_credit")):
            self.assertAlmostEqual(sum(r[left] for r in rows), sum(r[right] for r in rows), msg=left)
        self.assertAlmostEqual(sum(r["closing_debit"] for r in rows), 1250.0)

    def test_drafts_on_request(self):
        rows = self._rows(self._tb(posted_only=False))
        self.assertAlmostEqual(rows[self.expense.id]["debit"], 99.0)

    def test_journal_filter(self):
        rows = self._rows(self._tb(journal_ids=[self.sale.id]))
        self.assertAlmostEqual(rows[self.revenue.id]["credit"], 250.0)
        self.assertNotIn(self.expense.id, rows, "the expense was booked in another journal")

    def test_grouping(self):
        data = self._tb(group_by="type")
        self.assertTrue(all(group["name"] for group in data["groups"]))
        data = self._tb(group_by="prefix1")
        keys = {group["key"] for group in data["groups"]}
        self.assertIn(self.receivable.code[:1], keys)

    def test_general_ledger(self):
        data = self.Report.get_report({"report": "general_ledger", "date_from": "2026-03-01",
                                       "date_to": "2026-03-31", "account_id": self.receivable.id})
        self.assertEqual(len(data["accounts"]), 1)
        entry = data["accounts"][0]
        self.assertAlmostEqual(entry["row"]["opening"], 600.0)
        self.assertEqual(len(entry["lines"]), 1)
        self.assertAlmostEqual(entry["lines"][0]["balance"], 850.0)
        self.assertFalse(data["warnings"], "one account alone is not an unbalanced report")

    def test_ledger_matches_trial_balance(self):
        """The closing balance of every account in the ledger equals the trial balance's."""
        tb = self._rows(self._tb())
        gl = self.Report._ia_compute(self.Report._ia_options({
            "report": "general_ledger", "date_from": "2026-03-01", "date_to": "2026-03-31"}), line_limit=None)
        for entry in gl["accounts"]:
            row = entry["row"]
            self.assertAlmostEqual(row["closing"], tb[row["account_id"]]["closing"])
            if entry["lines"]:
                self.assertAlmostEqual(entry["lines"][-1]["balance"], row["closing"])

    def test_bad_options_refused(self):
        with self.assertRaises(UserError):
            self._tb(date_from="2026-04-01", date_to="2026-03-01")
        data = self._tb(group_by="drop table", journal_ids=["1; select", 0])
        self.assertEqual(data["options"]["group_by"], "type")

    def test_pdf_and_excel(self):
        action = self.Report.action_print_pdf({"date_from": "2026-03-01", "date_to": "2026-03-31"})
        html = self.env["ir.actions.report"]._render_qweb_html(
            "ia_account_reports.action_report_ia_trial_balance", [], data=action["data"])[0]
        self.assertIn(self.receivable.code.encode(), html)
        self.assertEqual(action["report_name"], "ia_account_reports.report_ia_trial_balance")
        # the download names the file after the action found by report_name: each report has its own
        Reports = self.env["ir.actions.report"]
        self.assertEqual(Reports._get_report_from_name("ia_account_reports.report_ia_trial_balance").name, "Trial Balance")
        self.assertEqual(Reports._get_report_from_name("ia_account_reports.report_ia_general_ledger").name, "General Ledger")
        gl = self.Report.action_print_pdf({"report": "general_ledger", "date_from": "2026-03-01", "date_to": "2026-03-31"})
        self.assertEqual(gl["name"], "General Ledger")
        data = self.Report._ia_compute(self.Report._ia_options({"date_from": "2026-03-01", "date_to": "2026-03-31"}))
        content = IaAccountReportController()._ia_xlsx(data)
        self.assertTrue(zipfile.is_zipfile(io.BytesIO(content)))
