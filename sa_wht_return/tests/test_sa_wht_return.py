# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Known answers for the Saudi withholding tax return (20.0).

- Gross withholding (cash-basis tax on the bill): counted in the month of payment, pro rata.
- Deducted withholding (withholding on the payment): counted on the payment date.
- Payments annex, checks, states, Excel, reminders and multi-company isolation.
"""
import io
import zipfile

from freezegun import freeze_time

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestSaWhtReturn(AccountTestInvoicingCommon):

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sa")
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env["account.chart.template"].ref
        cls.rent_gross = ref("sa_withholding_tax_5_rental")
        cls.royalty_deducted = ref("sa_withholding_tax_15_royalties_d")
        cls.royalty_deducted.active = True
        cls.royalty_deducted.withholding_sequence_id = cls.env["ir.sequence"].create({
            "name": "WHT test", "implementation": "no_gap", "padding": 4,
        })
        cls.company_data["company"].withholding_tax_base_account_id = cls.env["account.account"].create({
            "code": "WHTB", "name": "Withholding Tax Base", "reconcile": True, "account_type": "asset_current",
        })
        cls.us = cls.env.ref("base.us")
        cls.partner_a.country_id = cls.us
        cls.partner_b.country_id = cls.us

    # ------------------------------------------------------------------ helpers
    def _bill(self, amount, date, taxes=None, partner=None):
        bill = self._create_invoice(
            move_type="in_invoice", invoice_date=date, partner_id=partner or self.partner_a,
            invoice_line_ids=[self._prepare_invoice_line(price_unit=amount, tax_ids=taxes or self.env["account.tax"])],
        )
        bill.action_post()
        return bill

    def _pay(self, bill, date, amount=None):
        vals = {"payment_date": date}
        if amount is not None:
            vals["amount"] = amount
        return self.env["account.payment.register"].with_context(
            active_model="account.move", active_ids=bill.ids).create(vals)._create_payments()

    def _pay_with_withholding(self, bill, date, tax, base):
        wizard = self.env["account.payment.register"].with_context(
            active_model="account.move", active_ids=bill.ids).create({"payment_date": date})
        with Form(wizard) as form:
            form.withhold = "withhold_pay"  # 20.0: a selection, was should_withhold_tax
            with form.withholding_line_ids.new() as line:
                line.tax_id = tax
                line.base_amount = base
        return wizard._create_payments()

    def _return(self, month):
        return self.env["sa.wht.return"].create({"date_from": month})

    def _line(self, wht_return, code):
        return wht_return.line_ids.filtered(lambda line: line.code == code)

    # ------------------------------------------------------------------ amounts
    def test_gross_counted_in_month_of_payment(self):
        """5% rent borne by the company: tax = 10,000 x 5 / 95 = 526.32, in the month paid."""
        bill = self._bill(10000.0, "2026-03-20", self.rent_gross)
        march = self._return("2026-03-01")
        self.assertEqual(march.total_tax, 0.0, "an unpaid bill is not in the return of its month")
        self._pay(bill, "2026-04-05")
        april = self._return("2026-04-01")
        rent = self._line(april, "1")
        self.assertAlmostEqual(rent.gross_base, 10000.0)
        self.assertAlmostEqual(rent.gross_tax, 526.32)
        self.assertAlmostEqual(april.total_tax, 526.32)
        self.assertAlmostEqual(april.gross_tax, 526.32)
        self.assertEqual(april.deducted_tax, 0.0)

    def test_gross_partial_payments_pro_rata(self):
        bill = self._bill(10000.0, "2026-05-02", self.rent_gross)
        self._pay(bill, "2026-05-10", amount=4000.0)
        self._pay(bill, "2026-06-10", amount=6000.0)
        may, june = self._return("2026-05-01"), self._return("2026-06-01")
        self.assertAlmostEqual(self._line(may, "1").gross_base, 4000.0)
        self.assertAlmostEqual(self._line(june, "1").gross_base, 6000.0)
        self.assertAlmostEqual(may.total_tax + june.total_tax, 526.32, places=1)

    def test_deducted_on_payment(self):
        """15% royalty taken from the supplier at payment: 20,000 x 15% = 3,000."""
        bill = self._bill(20000.0, "2026-07-03")
        self._pay_with_withholding(bill, "2026-07-15", self.royalty_deducted, 20000.0)
        july = self._return("2026-07-01")
        royalty = self._line(july, "6")
        self.assertAlmostEqual(royalty.deducted_base, 20000.0)
        self.assertAlmostEqual(royalty.deducted_tax, 3000.0)
        self.assertAlmostEqual(july.deducted_tax, 3000.0)
        self.assertEqual(len(july.line_ids), 8)

    def test_payments_annex(self):
        bill = self._bill(10000.0, "2026-08-01", self.rent_gross)
        self._pay(bill, "2026-08-20")
        august = self._return("2026-08-01")
        item = august.item_ids
        self.assertEqual(len(item), 1)
        self.assertRecordValues(item, [{
            "partner_id": self.partner_a.id, "country_id": self.us.id, "code": "1", "kind": "gross",
        }])
        self.assertIn(bill.name, item.documents)
        self.assertAlmostEqual(item.tax, 526.32)
        self.assertEqual(str(item.date), "2026-08-20")

    # ------------------------------------------------------------------ period, name, due date
    def test_month_name_due_date_and_overlap(self):
        march = self._return("2026-03-17")
        self.assertEqual(str(march.date_from), "2026-03-01")
        self.assertEqual(str(march.date_to), "2026-03-31")
        self.assertEqual(str(march.date_due), "2026-04-10")
        self.assertEqual(march.with_context(lang="en_US").name, "WHT March 2026")
        with self.assertRaises(ValidationError):
            self._return("2026-03-01")

    # ------------------------------------------------------------------ checks
    def test_checks(self):
        resident = self.env["res.partner"].create({"name": "Riyadh Landlord", "country_id": self.env.ref("base.sa").id})
        nowhere = self.env["res.partner"].create({"name": "No Country Co"})
        typed = self.env["res.partner"].create({"name": "Typed Supplier", "country_id": self.us.id, "sa_wht_type": "6"})
        self._pay(self._bill(1000.0, "2026-09-01", self.rent_gross, resident), "2026-09-05")
        self._pay(self._bill(1000.0, "2026-09-01", self.rent_gross, nowhere), "2026-09-05")
        self._bill(1000.0, "2026-09-02", self.rent_gross)  # not paid
        self._pay(self._bill(500.0, "2026-09-03", partner=typed), "2026-09-06")  # paid without withholding
        september = self._return("2026-09-01")
        text = "\n".join(september._get_checks())
        self.assertIn("Riyadh Landlord", text)
        self.assertIn("No Country Co", text)
        self.assertIn("not fully paid", text)
        self.assertIn("Typed Supplier", text)
        self.assertTrue(september.check_html)

    @freeze_time("2026-11-25")
    def test_late_fine_estimate(self):
        bill = self._bill(10000.0, "2026-10-01", self.rent_gross)
        self._pay(bill, "2026-10-02")
        october = self._return("2026-10-01")  # due 2026-11-10: 15 days late = one period of 30 days
        late = [msg for msg in october._get_checks() if "due date has passed" in msg]
        self.assertTrue(late)
        self.assertIn("5.26", late[0])

    # ------------------------------------------------------------------ states and outputs
    def test_states_file_and_delete(self):
        self._pay(self._bill(10000.0, "2026-02-01", self.rent_gross), "2026-02-02")
        feb = self._return("2026-02-01")
        with self.assertRaises(UserError):
            feb.action_file()
        feb.action_review()
        self.assertEqual(feb.state, "reviewed")
        with self.assertRaises(UserError):
            feb.action_refresh()
        feb.action_file()
        self.assertEqual(feb.state, "filed")
        self.assertTrue(self.env["ir.attachment"].search_count([("res_model", "=", "sa.wht.return"), ("res_id", "=", feb.id)]))
        with self.assertRaises(UserError):
            feb.action_draft()
        with self.assertRaises(UserError):
            feb.unlink()

    def test_excel_writes_names_as_text(self):
        """A supplier name that looks like a formula stays text in the export (formula injection)."""
        partner = self.env["res.partner"].create({"name": '=HYPERLINK("http://example.com","x")'})
        self._pay(self._bill(10000.0, "2026-01-05", self.rent_gross, partner=partner), "2026-01-06")
        content = self._return("2026-01-01")._xlsx_content()
        with zipfile.ZipFile(io.BytesIO(content)) as book:
            sheets = [book.read(n).decode() for n in book.namelist() if n.startswith("xl/worksheets/sheet")]
        self.assertFalse(any("<f>" in sheet for sheet in sheets), "no cell holds a formula")

    def test_excel(self):
        self._pay(self._bill(10000.0, "2026-01-05", self.rent_gross), "2026-01-06")
        jan = self._return("2026-01-01")
        content = jan._xlsx_content()
        with zipfile.ZipFile(io.BytesIO(content)) as book:
            names = book.namelist()
        self.assertEqual(len([n for n in names if n.startswith("xl/worksheets/sheet")]), 4)

    # ------------------------------------------------------------------ reminders
    def test_cron_creates_next_month_and_reminds(self):
        with freeze_time("2026-03-15"):
            feb = self._return("2026-02-01")
        with freeze_time("2026-04-07"):
            self.env["sa.wht.return"]._cron_reminders()
        march = self.env["sa.wht.return"].search([("date_from", "=", "2026-03-01")])
        self.assertTrue(march, "the March return is created once March has ended")
        self.assertTrue(march.activity_ids, "and its responsible person is reminded before the 10th")
        self.assertTrue(feb.activity_ids, "the late February return is reminded too")

    # ------------------------------------------------------------------ security
    def test_multi_company_isolation(self):
        self._pay(self._bill(10000.0, "2026-12-01", self.rent_gross), "2026-12-02")
        dec = self._return("2026-12-01")
        other = self.env["res.company"].sudo().create({"name": "Other Co"})
        stranger = new_test_user(self.env, login="wht_stranger", groups="account.group_account_manager",
                                 company_id=other.id, company_ids=[Command.set(other.ids)])
        with self.assertRaises(AccessError):
            dec.with_user(stranger).line_ids.read(["tax"])
        with self.assertRaises(AccessError):
            dec.item_ids.with_user(stranger).read(["tax"])
