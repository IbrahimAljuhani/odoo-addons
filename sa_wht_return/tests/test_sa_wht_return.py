# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Known answers for the Saudi withholding tax return (20.0).

- Gross withholding (cash-basis tax on the bill): counted in the month of payment, pro rata.
- Deducted withholding (withholding on the payment): counted on the payment date.
- The ZATCA form (13 types): the supplier's type picks the row inside an Odoo line.
- Payments annex, checks, states, Excel, reminders and multi-company isolation.
- Returns made with 1.0.0 get their form from their payments annex.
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
        cls.freight_gross = ref("sa_withholding_tax_5_tickets_or_air_freight")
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

    def _supplier(self, name, wht_type=False):
        """A non-resident supplier paid in full (partner_b has a 30% advance payment term: the
        payment wizard of 18+ proposes only that installment)."""
        return self.env["res.partner"].create({"name": name, "country_id": self.us.id, "sa_wht_type": wht_type})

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

    # ------------------------------------------------------------------ the ZATCA form
    def _row(self, wht_return, portal_type):
        return wht_return.portal_ids.filtered(lambda row: row.portal_type == portal_type)

    def test_portal_form_rows(self):
        """Line 2 holds air and maritime freight: the supplier's type picks the row; without it the
        payment goes to the line's first row (air) and a check names the supplier."""
        sea_line = self._supplier("Sea Freight Line", "sea")
        self._pay(self._bill(10000.0, "2026-03-02", self.freight_gross, sea_line), "2026-03-05")
        self._pay(self._bill(20000.0, "2026-03-02", self.freight_gross, self.partner_a), "2026-03-06")
        self._pay(self._bill(10000.0, "2026-03-03", self.rent_gross), "2026-03-07")
        march = self._return("2026-03-01")
        self.assertEqual(len(march.portal_ids), 13)
        self.assertEqual(march.portal_ids.mapped("sequence"), list(range(1, 14)))
        self.assertAlmostEqual(self._row(march, "sea").tax, 526.32)
        self.assertAlmostEqual(self._row(march, "air").tax, 1052.63)
        self.assertAlmostEqual(self._row(march, "rent").tax, 526.32)
        self.assertTrue(self._row(march, "sea").applies)
        self.assertFalse(self._row(march, "royalty").applies)
        self.assertAlmostEqual(march.portal_tax, march.total_tax, places=2)
        self.assertEqual(set(march.item_ids.mapped("portal_type")), {"sea", "air", "rent"})
        text = "\n".join(march._get_checks())
        self.assertIn(self.partner_a.name, text.split("Suppliers without a withholding tax type")[1])
        schedule = self._row(march, "sea").action_open_items()
        self.assertEqual(self.env["sa.wht.return.item"].search(schedule["domain"]).partner_id, sea_line)

    def test_portal_form_deducted(self):
        bill = self._bill(20000.0, "2026-07-03")
        self._pay_with_withholding(bill, "2026-07-15", self.royalty_deducted, 20000.0)
        july = self._return("2026-07-01")
        self.assertAlmostEqual(self._row(july, "royalty").tax, 3000.0)
        self.assertAlmostEqual(july.portal_tax, 3000.0)

    def test_late_fine_rows(self):
        self._pay(self._bill(10000.0, "2026-10-01", self.rent_gross), "2026-10-02")
        with freeze_time("2026-11-05"):
            october = self._return("2026-10-01")  # due 2026-11-10
            self.assertEqual(october.late_fine, 0.0)
            self.assertAlmostEqual(october.total_due, 526.32)
        with freeze_time("2026-12-15"):  # 35 days late: two periods of 30 days
            october.invalidate_recordset(["late_fine", "total_due"])
            self.assertAlmostEqual(october.late_fine, 10.53)
            self.assertAlmostEqual(october.total_due, 536.85)
            october.action_review()
            october.action_file()
        with freeze_time("2027-03-01"):  # filed: the estimate stays at the filing date
            october.invalidate_recordset(["late_fine", "total_due"])
            self.assertAlmostEqual(october.late_fine, 10.53)

    def test_upgrade_from_1_0_0(self):
        """A return of 1.0.0 has no form and its payments no type: the migration rebuilds them from
        the payments annex, the supplier's type first, without reading the books again."""
        self._pay(self._bill(10000.0, "2026-04-02", self.freight_gross, self._supplier("Sea Freight Line", "sea")),
                  "2026-04-05")
        self._pay(self._bill(10000.0, "2026-04-02", self.freight_gross, self.partner_a), "2026-04-05")
        april = self._return("2026-04-01")
        april.action_review()
        april.action_file()
        april.item_ids.portal_type = False
        april.portal_ids = [Command.clear()]
        for item in april.item_ids:
            item.portal_type = item._guess_portal_type()
        april._portal_from_items()
        self.assertEqual(april.state, "filed")
        self.assertAlmostEqual(self._row(april, "sea").tax, 526.32)
        self.assertAlmostEqual(self._row(april, "air").tax, 526.32)
        self.assertAlmostEqual(april.portal_tax, april.total_tax, places=2)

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
        typed = self.env["res.partner"].create({"name": "Typed Supplier", "country_id": self.us.id, "sa_wht_type": "royalty"})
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
        self.assertEqual(len([n for n in names if n.startswith("xl/worksheets/sheet")]), 6)  # sheets: see test_pdf_has_only_the_zatca_form

    def test_pdf_has_only_the_zatca_form(self):
        """The PDF is what is kept with the filing: the ZATCA form and its schedules, never Odoo's 8 lines
        (1.1.1: they read as a second return). The Excel file keeps them, as a reconciliation sheet after
        the payments."""
        self._pay(self._bill(10000.0, "2026-01-05", self.rent_gross), "2026-01-06")
        jan = self._return("2026-01-01")
        html = self.env["ir.actions.report"]._render_qweb_html(
            "sa_wht_return.action_report_sa_wht_return", jan.ids)[0].decode()
        self.assertIn("ZATCA Form", html)
        self.assertIn("Schedule:", html)
        self.assertNotIn("Odoo Lines", html)
        self.assertNotIn("9. Total", html)
        with zipfile.ZipFile(io.BytesIO(jan._xlsx_content())) as book:
            workbook = book.read("xl/workbook.xml").decode()
        order = [workbook.index(f'name="{name}"') for name in (
            "ZATCA Form", "Schedules", "Payments", "Reconciliation with Odoo", "Journal items", "Checks")]
        self.assertEqual(order, sorted(order))

    def test_check_form_and_odoo_totals_agree(self):
        self._pay(self._bill(10000.0, "2026-01-05", self.rent_gross), "2026-01-06")
        jan = self._return("2026-01-01")
        self.assertFalse([m for m in jan._get_checks() if "differs from the total" in m])
        self._line(jan, "1").gross_tax += 0.01   # a rounding halala: no check
        self.assertFalse([m for m in jan._get_checks() if "differs from the total" in m])
        self._line(jan, "1").gross_tax += 10.0   # as if a line had been computed from other entries
        self.assertTrue([m for m in jan._get_checks() if "differs from the total" in m])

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
