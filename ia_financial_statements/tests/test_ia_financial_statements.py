# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The five statements on a small, known set of books (fiscal year = calendar year).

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
Report: 2026, compared with 2025.
"""
import io
import zipfile
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

from ..controllers.main import IaFinancialStatementsController
from ..models.ia_financial_statement import IaFinancialStatement


@tagged("post_install", "-at_install")
class TestIaFinancialStatements(AccountTestInvoicingCommon):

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

        cls.capital = account("IAFS01", "Share Capital", "equity")
        cls.dividends = account("IAFS02", "Dividends", "equity")
        cls.loan = account("IAFS03", "Long-term Loan", "liability_non_current")
        cls.zakat_payable = account("IAFS04", "Zakat Provision", "liability_current")
        cls.equipment = account("IAFS05", "Equipment", "asset_fixed")
        cls.depreciation = account("IAFS06", "Depreciation", "expense_depreciation")
        cls.zakat = account("IAFS07", "Zakat Expense", "expense")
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
            cls._entry(day, debit, credit, amount)
        cls.Statement = cls.env["ia.financial.statement"]

    @classmethod
    def _entry(cls, day, debit_account, credit_account, amount):
        move = cls.env["account.move"].create({
            "move_type": "entry", "date": day, "journal_id": cls.misc.id,
            "line_ids": [
                (0, 0, {"account_id": debit_account.id, "debit": amount, "credit": 0.0, "name": "test"}),
                (0, 0, {"account_id": credit_account.id, "debit": 0.0, "credit": amount, "name": "test"}),
            ],
        })
        move.action_post()
        return move

    def _report(self, **options):
        return self.Statement.get_report({"date_from": "2026-01-01", "date_to": "2026-12-31", **options})

    def _lines(self, data, key):
        statement = next(s for s in data["statements"] if s["key"] == key)
        return {row["code"]: row for row in statement["rows"]}

    def assertLine(self, rows, code, current, prior=None):
        self.assertAlmostEqual(rows[code].get("current", 0.0), current, msg=f"{code} current")
        if prior is not None:
            self.assertAlmostEqual(rows[code].get("prior", 0.0), prior, msg=f"{code} prior")

    def test_prior_period_is_the_fiscal_year_before(self):
        options = self._report()["options"]
        self.assertEqual((options["prior_from"], options["prior_to"]), ("2025-01-01", "2025-12-31"))

    def test_financial_position(self):
        bs = self._lines(self._report(), "balance_sheet")
        self.assertLine(bs, "CashAndBankBalances", 11200.0, 6000.0)
        self.assertLine(bs, "CurrentAmountReceivablesFromCustomers", 7000.0, 3000.0)
        self.assertLine(bs, "PropertyPlantAndEquipment", 3100.0, 3600.0)
        self.assertLine(bs, "Assets", 21300.0, 12600.0)
        self.assertLine(bs, "DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueNonCurrent", 5000.0, 0.0)
        self.assertLine(bs, "ZakatPayable", 250.0, 0.0)
        self.assertLine(bs, "Capital", 10000.0, 10000.0)
        # earlier profit + this year's profit - dividends, whether the year was closed or not
        self.assertLine(bs, "RetainedEarningsAccumulatedLosses", 6050.0, 2600.0)
        self.assertLine(bs, "LiabilitiesAndEquity", 21300.0, 12600.0)
        self.assertEqual(bs["CashAndBankBalances"]["full_code"], "mci-sas_CashAndBankBalances")

    def test_profit_or_loss(self):
        pl = self._lines(self._report(), "profit_loss")
        self.assertLine(pl, "SalesRevenue", 6000.0, 3000.0)
        self.assertLine(pl, "GeneralAndAdministrativeExpenses", 1000.0, 0.0)
        self.assertLine(pl, "OtherExpenseByFunction", 500.0, 400.0)  # depreciation, not inside G&A
        self.assertLine(pl, "ZakatExpenses", 250.0, 0.0)
        self.assertLine(pl, "ProfitLoss", 4250.0, 2600.0)
        self.assertLine(pl, "ProfitLossAttributableToOwnersOfParent", 4250.0, 2600.0)

    def test_cash_flows(self):
        cf = self._lines(self._report(), "cash_flows")
        self.assertLine(cf, "AdjustmentsForDepreciationOfPropertyPlantAndEquipment", 500.0, 400.0)
        self.assertLine(cf, "AdjustmentsForDecreaseIncreaseInTradeAndOtherReceivables", -4000.0, -3000.0)
        self.assertLine(cf, "AdjustmentsForIncreaseDecreaseInTradeAndOtherPayables", 250.0, 0.0)
        self.assertLine(cf, "CashFlowsFromUsedInOperatingActivities", 1000.0, 0.0)
        self.assertLine(cf, "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities", 0.0, -4000.0)
        self.assertLine(cf, "ProceedsFromIssuingShares", 0.0, 10000.0)
        self.assertLine(cf, "ProceedsFromDebtSecuritiesTermLoansBorrowingsSukuksAndMurabahasClassifiedAsFinancingActivities",
                        5000.0, 0.0)
        self.assertLine(cf, "DividendsPaidToEquityHoldersOfParentClassifiedAsFinancingActivities", -800.0, 0.0)
        self.assertLine(cf, "OtherInflowsOutflowsOfCashClassifiedAsFinancingActivities", 0.0, 0.0)
        self.assertLine(cf, "CashAndCashEquivalentsBeginning", 6000.0, 0.0)
        self.assertLine(cf, "CashAndCashEquivalentsEnd", 11200.0, 6000.0)

    def test_changes_in_equity(self):
        data = self._report()
        equity = next(s for s in data["statements"] if s["key"] == "equity")["equity"]
        codes = [c["code"] for c in equity["columns"]]
        current = {row["key"]: dict(zip(codes, row["values"])) for row in equity["blocks"][0]["rows"]}
        retained = "RetainedEarningsAccumulatedLosses"
        self.assertAlmostEqual(current["opening"][retained], 2600.0)
        self.assertAlmostEqual(current["profit"][retained], 4250.0)
        self.assertAlmostEqual(current["dividends"][retained], -800.0)
        self.assertAlmostEqual(current["other"][retained], 0.0)
        self.assertAlmostEqual(current["closing"]["Equity"], 16050.0)
        self.assertAlmostEqual(current["closing"]["Capital"], 10000.0)

    def test_checks_pass_on_sound_books(self):
        checks = self._report()["checks"]
        self.assertFalse([c for c in checks if c["level"] == "danger"], checks)
        messages = " ".join(c["message"] for c in checks)
        self.assertNotIn("Capital is zero", messages)
        self.assertNotIn("Zakat payable", messages)

    def test_account_placed_by_type_is_listed(self):
        other = self.env["account.account"].create({"code": "IAFS08", "name": "Sundry", "account_type": "asset_current"})
        self._entry("2026-06-01", other, self.cash, 10.0)
        checks = self._report()["checks"]
        listed = [a for c in checks for a in c.get("accounts", [])]
        self.assertIn("IAFS08 Sundry", listed)

    def test_outstanding_payment_account_is_cash(self):
        # money received but not yet matched with the bank statement is cash (stm19, 2027-01-01)
        outstanding = self.env["account.account"].create(
            {"code": "IAFS09", "name": "Outstanding Receipts Test", "account_type": "asset_current"})
        bank = self.company_data["default_journal_bank"]
        bank.inbound_payment_method_line_ids[:1].payment_account_id = outstanding
        self._entry("2026-06-01", outstanding, self.receivable, 100.0)
        data = self._report()
        bs = self._lines(data, "balance_sheet")
        self.assertLine(bs, "CashAndBankBalances", 11300.0)
        self.assertLine(bs, "CurrentAmountReceivablesFromCustomers", 6900.0)
        self.assertLine(self._lines(data, "cash_flows"), "CashAndCashEquivalentsEnd", 11300.0)
        listed = [a for c in data["checks"] for a in c.get("accounts", [])]
        self.assertNotIn("IAFS09 Outstanding Receipts Test", listed)

    def test_account_rows_follow_the_sign_of_their_line(self):
        # a liability, equity or income line is shown positive: so are its accounts (stm18, 2027-01-01)
        data = self._report()
        bs = self._lines(data, "balance_sheet")
        loan = bs["DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueNonCurrent"]["accounts"]
        self.assertEqual([a["fmt"]["current"] for a in loan], [bs[
            "DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueNonCurrent"]["fmt"]["current"]])
        sales = self._lines(data, "profit_loss")["SalesRevenue"]
        self.assertEqual([a["fmt"]["current"] for a in sales["accounts"]], [sales["fmt"]["current"]])

    def test_company_outstanding_account_is_cash(self):
        # a payment method with no account of its own posts to the company's Outstanding Receipts
        # (stm18 / stm19, 2027-01-01: the first fix only read the payment methods)
        outstanding = self.env["account.chart.template"].ref(
            "account_journal_payment_debit_account_id", raise_if_not_found=False)
        if not outstanding:
            self.skipTest("this chart has no outstanding receipts account")
        self._entry("2026-06-01", outstanding, self.receivable, 100.0)
        bs = self._lines(self._report(), "balance_sheet")
        self.assertLine(bs, "CashAndBankBalances", 11300.0)
        self.assertLine(bs, "CurrentAmountReceivablesFromCustomers", 6900.0)

    def test_mapping_must_fit_the_account(self):
        with self.assertRaises(ValidationError):
            self.env["ia.fs.account.map"].create({"account_id": self.revenue.id, "line": "Capital"})
        with self.assertRaises(ValidationError):
            self.env["ia.fs.account.map"].create({"account_id": self.receivable.id, "line": "SalesRevenue"})

    def test_default_map_needs_template_id_and_code(self):
        """An account made from the chart gets the default line only if its template id AND its code
        match: Odoo 20 gave some template ids of older charts to other accounts."""
        matching = self.env["account.account"].create({"code": "IAFS09", "name": "Reserve", "account_type": "equity"})
        moved = self.env["account.account"].create({"code": "IAFS10", "name": "Reused id", "account_type": "equity"})
        for acc, template_id in ((matching, "sa_account_test_1"), (moved, "sa_account_test_2")):
            self.env["ir.model.data"].create({"module": "account", "model": "account.account", "res_id": acc.id,
                                              "name": f"{self.company.id}_{template_id}"})
        default_map = {("sa_account_test_1", "IAFS09"): "StatutoryReserve",
                       ("sa_account_test_2", "OTHER"): "Capital"}
        with patch.object(IaFinancialStatement, "_fs_default_map", lambda self: default_map):
            lines = self.Statement._fs_account_lines(matching | moved)
        self.assertEqual(lines[matching.id], ("StatutoryReserve", "default"))
        self.assertEqual(lines[moved.id], ("OtherComponentsOfEquity", "check"))

    def test_default_map_marks_depreciation_of_a_plain_expense(self):
        """Odoo 18's Saudi chart types its depreciation accounts as plain expenses: the default map marks
        them, and the cash flows add them back instead of showing a "purchase of PPE" (stm18, 2027-01-01)."""
        plain = self.env["account.account"].create({"code": "IAFS11", "name": "Furniture Depreciation",
                                                    "account_type": "expense"})
        self.env["ir.model.data"].create({"module": "account", "model": "account.account", "res_id": plain.id,
                                          "name": f"{self.company.id}_sa_account_test_3"})
        self._entry("2026-12-31", plain, self.equipment, 300.0)
        key = ("sa_account_test_3", "IAFS11")
        with patch.object(IaFinancialStatement, "_fs_default_map", lambda self: {key: "OtherExpenseByFunction"}), \
                patch.object(IaFinancialStatement, "_fs_default_depreciation", lambda self: {key}):
            cf = self._lines(self._report(), "cash_flows")
        self.assertLine(cf, "AdjustmentsForDepreciationOfPropertyPlantAndEquipment", 800.0)
        self.assertLine(cf, "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities", 0.0)
        self.assertLine(cf, "CashAndCashEquivalentsEnd", 11200.0)

    def test_without_prior_period(self):
        data = self._report(comparative=False)
        bs = self._lines(data, "balance_sheet")
        self.assertNotIn("prior", bs["Assets"])

    def test_thousands(self):
        bs = self._lines(self._report(rounding="thousands"), "balance_sheet")
        self.assertEqual(bs["Assets"]["fmt"]["current"], "21")

    def test_excel_has_one_sheet_per_statement(self):
        data = self._report()
        content = IaFinancialStatementsController()._fs_xlsx(data)
        with zipfile.ZipFile(io.BytesIO(content)) as book:
            sheets = [n for n in book.namelist() if n.startswith("xl/worksheets/sheet")]
        self.assertEqual(len(sheets), 6)  # five statements and the checks

    def test_pdf_renders(self):
        report = self.env.ref("ia_financial_statements.action_report_ia_financial_statements")
        html = self.env["ir.actions.report"]._render_qweb_html(
            report.report_name, None, data={"options": {"date_from": "2026-01-01", "date_to": "2026-12-31"}})[0]
        self.assertIn(b"21,300.00", html)
