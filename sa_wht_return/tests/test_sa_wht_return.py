# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Known answers for the Saudi withholding tax return (17.0).

- The withholding tax is booked on the bill (17.0 taxes: 5% of the amount, borne by the company)
  and counted in the month of payment, pro rata for partial payments.
- The 13 taxes of the Saudi chart are the 13 types of the ZATCA form, grouped into Odoo's 8 lines.
- Returns made with 1.0.0 get their form from their payments annex.
- Payments annex, checks, states, Excel, reminders and multi-company isolation.
"""
import io
import zipfile

from freezegun import freeze_time

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestSaWhtReturn(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls, chart_template_ref="sa"):
        super().setUpClass(chart_template_ref=chart_template_ref)
        ref = cls.env["account.chart.template"].ref
        cls.rent = ref("sa_withholding_tax_5_rental")
        cls.sea_freight = ref("sa_withholding_tax_5_tickets_or_sea_freight")
        cls.royalty = ref("sa_withholding_tax_15_royalties")
        cls.others = ref("sa_withholding_tax_15_others")
        cls.managerial = ref("sa_withholding_tax_20_managerial")
        cls.air_freight = ref("sa_withholding_tax_5_tickets_or_air_freight")
        cls.main_branch = ref("sa_withholding_tax_15_paid_services_from_main_branch")
        cls.other_branch = ref("sa_withholding_tax_15_paid_services_from_another_branch")
        cls.us = cls.env.ref("base.us")
        cls.partner_a.country_id = cls.us
        cls.partner_b.country_id = cls.us

    # ------------------------------------------------------------------ helpers
    def _bill(self, amount, date, taxes=None, partner=None, move_type="in_invoice"):
        bill = self._create_invoice(
            move_type=move_type, invoice_date=date, partner_id=(partner or self.partner_a).id,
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

    def _supplier(self, name, wht_type=False):
        """A non-resident supplier paid in full (partner_b has a 30% advance payment term: the
        payment wizard of 18+ proposes only that installment)."""
        return self.env["res.partner"].create({"name": name, "country_id": self.us.id, "sa_wht_type": wht_type})

    def _return(self, month):
        return self.env["sa.wht.return"].create({"date_from": month})

    def _line(self, wht_return, code):
        return wht_return.line_ids.filtered(lambda line: line.code == code)

    # ------------------------------------------------------------------ amounts
    def test_counted_in_month_of_payment(self):
        """5% rent borne by the company: 10,000 x 5% = 500, in the month paid, not the month billed."""
        bill = self._bill(10000.0, "2026-03-20", self.rent)
        march = self._return("2026-03-01")
        self.assertEqual(march.total_tax, 0.0, "an unpaid bill is not in the return of its month")
        self._pay(bill, "2026-04-05")
        april = self._return("2026-04-01")
        rent = self._line(april, "1")
        self.assertAlmostEqual(rent.gross_base, 10000.0)
        self.assertAlmostEqual(rent.gross_tax, 500.0)
        self.assertAlmostEqual(april.total_base, 10000.0)
        self.assertAlmostEqual(april.total_tax, 500.0)
        self.assertEqual(april.deducted_tax, 0.0)
        self.assertEqual(len(april.line_ids), 8)

    def test_partial_payments_pro_rata(self):
        bill = self._bill(10000.0, "2026-05-02", self.rent)
        self._pay(bill, "2026-05-10", amount=4000.0)
        self._pay(bill, "2026-06-10", amount=6000.0)
        may, june = self._return("2026-05-01"), self._return("2026-06-01")
        self.assertAlmostEqual(self._line(may, "1").gross_base, 4000.0)
        self.assertAlmostEqual(self._line(may, "1").gross_tax, 200.0)
        self.assertAlmostEqual(self._line(june, "1").gross_base, 6000.0)
        self.assertAlmostEqual(may.total_tax + june.total_tax, 500.0)

    def test_taxes_grouped_into_lines(self):
        """Sea freight -> 2, royalty -> 6, "others" -> 7, managerial -> 8, on one bill."""
        bill = self._create_invoice(
            move_type="in_invoice", invoice_date="2026-07-03", partner_id=self.partner_a.id,
            invoice_line_ids=[
                self._prepare_invoice_line(price_unit=1000.0, tax_ids=self.sea_freight),
                self._prepare_invoice_line(price_unit=2000.0, tax_ids=self.royalty),
                self._prepare_invoice_line(price_unit=3000.0, tax_ids=self.others),
                self._prepare_invoice_line(price_unit=4000.0, tax_ids=self.managerial),
            ],
        )
        bill.action_post()
        self._pay(bill, "2026-07-15")
        july = self._return("2026-07-01")
        for code, base, tax in (("2", 1000.0, 50.0), ("6", 2000.0, 300.0), ("7", 3000.0, 450.0), ("8", 4000.0, 800.0)):
            line = self._line(july, code)
            self.assertAlmostEqual(line.base, base, msg=f"line {code}")
            self.assertAlmostEqual(line.tax, tax, msg=f"line {code}")
        self.assertAlmostEqual(july.total_tax, 1600.0)
        self.assertEqual(len(july.item_ids), 4, "one annex row per type of payment")

    def test_annex_shows_payment_date(self):
        """A bill booked after its payment: it counts in the month of the booking (the matching),
        and the annex keeps the payment's own date."""
        bill = self._create_invoice(
            move_type="in_invoice", invoice_date="2026-04-10", date="2026-04-24", partner_id=self.partner_a.id,
            invoice_line_ids=[self._prepare_invoice_line(price_unit=1000.0, tax_ids=self.rent)],
        )
        bill.action_post()
        self._pay(bill, "2026-04-15")
        april = self._return("2026-04-01")
        self.assertEqual(str(april.item_ids.date), "2026-04-15")

    def test_refund_lowers_the_return(self):
        bill = self._bill(10000.0, "2026-08-01", self.rent)
        self._pay(bill, "2026-08-05")
        refund = self._bill(2000.0, "2026-08-10", self.rent, move_type="in_refund")
        self._pay(refund, "2026-08-12")
        august = self._return("2026-08-01")
        self.assertAlmostEqual(self._line(august, "1").base, 8000.0)
        self.assertAlmostEqual(self._line(august, "1").tax, 400.0)

    def test_payments_annex(self):
        bill = self._bill(10000.0, "2026-08-01", self.rent)
        payment = self._pay(bill, "2026-08-20")
        august = self._return("2026-08-01")
        item = august.item_ids
        self.assertEqual(len(item), 1)
        self.assertRecordValues(item, [{
            "partner_id": self.partner_a.id, "country_id": self.us.id, "code": "1", "kind": "gross",
            "move_id": payment.move_id.id,
        }])
        self.assertIn(bill.name, item.documents)
        self.assertAlmostEqual(item.tax, 500.0)
        self.assertEqual(str(item.date), "2026-08-20")
        action = self._line(august, "1").action_open_items()
        self.assertEqual(set(self.env["account.move.line"].search(action["domain"]).move_id.ids), set(bill.ids))

    # ------------------------------------------------------------------ period, name, due date
    # ------------------------------------------------------------------ the ZATCA form
    def _row(self, wht_return, portal_type):
        return wht_return.portal_ids.filtered(lambda row: row.portal_type == portal_type)

    def test_portal_form_rows(self):
        """Each of the 13 taxes has its row; Odoo's line 2 and 7 hold several of them."""
        bill = self._create_invoice(
            move_type="in_invoice", invoice_date="2026-03-02", partner_id=self.partner_a.id,
            invoice_line_ids=[
                self._prepare_invoice_line(price_unit=1000.0, tax_ids=self.sea_freight),
                self._prepare_invoice_line(price_unit=2000.0, tax_ids=self.air_freight),
                self._prepare_invoice_line(price_unit=3000.0, tax_ids=self.main_branch),
                self._prepare_invoice_line(price_unit=4000.0, tax_ids=self.other_branch),
                self._prepare_invoice_line(price_unit=5000.0, tax_ids=self.others),
            ],
        )
        bill.action_post()
        self._pay(bill, "2026-03-20")
        march = self._return("2026-03-01")
        self.assertEqual(len(march.portal_ids), 13)
        self.assertEqual(march.portal_ids.mapped("sequence"), list(range(1, 14)))
        for ptype, tax in (("sea", 50.0), ("air", 100.0), ("head_office", 450.0), ("related", 600.0),
                           ("other", 750.0)):
            self.assertAlmostEqual(self._row(march, ptype).tax, tax, msg=ptype)
            self.assertTrue(self._row(march, ptype).applies)
        self.assertFalse(self._row(march, "rent").applies)
        self.assertAlmostEqual(self._line(march, "2").tax, 150.0)
        self.assertAlmostEqual(self._line(march, "7").tax, 1800.0)
        self.assertAlmostEqual(march.portal_tax, march.total_tax)
        self.assertEqual(len(march.item_ids), 5, "one payment line per type in the schedules")
        schedule = self._row(march, "related").action_open_items()
        self.assertAlmostEqual(self.env["sa.wht.return.item"].search(schedule["domain"]).tax, 600.0)

    def test_late_fine_rows(self):
        self._pay(self._bill(10000.0, "2026-10-01", self.rent), "2026-10-02")
        with freeze_time("2026-11-05"):
            october = self._return("2026-10-01")  # due 2026-11-10
            self.assertEqual(october.late_fine, 0.0)
            self.assertAlmostEqual(october.total_due, 500.0)
        with freeze_time("2026-12-15"):  # 35 days late: two periods of 30 days
            october.invalidate_recordset(["late_fine", "total_due"])
            self.assertAlmostEqual(october.late_fine, 10.0)
            self.assertAlmostEqual(october.total_due, 510.0)
            october.action_review()
            october.action_file()
        with freeze_time("2027-03-01"):  # filed: the estimate stays at the filing date
            october.invalidate_recordset(["late_fine", "total_due"])
            self.assertAlmostEqual(october.late_fine, 10.0)

    def test_upgrade_from_1_0_0(self):
        """A return of 1.0.0 has no form and its payments no type: the migration rebuilds them from
        the payments annex and the taxes of its bills, without reading the books again."""
        self._pay(self._bill(10000.0, "2026-04-02", self.sea_freight), "2026-04-05")
        self._pay(self._bill(10000.0, "2026-04-02", self.main_branch, self._supplier("Head Office Co")), "2026-04-05")
        april = self._return("2026-04-01")
        april.action_review()
        april.action_file()
        april.item_ids.portal_type = False
        april.portal_ids = [Command.clear()]
        for item in april.item_ids:
            item.portal_type = item._guess_portal_type()
        april._portal_from_items()
        self.assertEqual(april.state, "filed")
        self.assertAlmostEqual(self._row(april, "sea").tax, 500.0)
        self.assertAlmostEqual(self._row(april, "head_office").tax, 1500.0)
        self.assertAlmostEqual(april.portal_tax, april.total_tax)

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
        self._pay(self._bill(1000.0, "2026-09-01", self.rent, resident), "2026-09-05")
        self._pay(self._bill(1000.0, "2026-09-01", self.rent, nowhere), "2026-09-05")
        self._bill(1000.0, "2026-09-02", self.rent)  # not paid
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
        self._pay(self._bill(10000.0, "2026-10-01", self.rent), "2026-10-02")
        october = self._return("2026-10-01")  # due 2026-11-10: 15 days late = one period of 30 days
        late = [msg for msg in october._get_checks() if "due date has passed" in msg]
        self.assertTrue(late)
        self.assertIn("5.00", late[0])

    # ------------------------------------------------------------------ states and outputs
    def test_states_file_and_delete(self):
        self._pay(self._bill(10000.0, "2026-02-01", self.rent), "2026-02-02")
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
        self._pay(self._bill(10000.0, "2026-01-05", self.rent, partner=partner), "2026-01-06")
        content = self._return("2026-01-01")._xlsx_content()
        with zipfile.ZipFile(io.BytesIO(content)) as book:
            sheets = [book.read(n).decode() for n in book.namelist() if n.startswith("xl/worksheets/sheet")]
        self.assertFalse(any("<f>" in sheet for sheet in sheets), "no cell holds a formula")

    def test_excel(self):
        self._pay(self._bill(10000.0, "2026-01-05", self.rent), "2026-01-06")
        jan = self._return("2026-01-01")
        content = jan._xlsx_content()
        with zipfile.ZipFile(io.BytesIO(content)) as book:
            names = book.namelist()
        self.assertEqual(len([n for n in names if n.startswith("xl/worksheets/sheet")]), 6)

    def test_pdf_has_only_the_zatca_form(self):
        """The PDF is what is kept with the filing: the ZATCA form and its schedules, never Odoo's 8 lines
        (1.1.1: they read as a second return). The Excel file keeps them, as a reconciliation sheet after
        the payments."""
        self._pay(self._bill(10000.0, "2026-01-05", self.rent), "2026-01-06")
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
        self._pay(self._bill(10000.0, "2026-01-05", self.rent), "2026-01-06")
        jan = self._return("2026-01-01")
        self.assertFalse([m for m in jan._get_checks() if "differs from the total" in m])
        self._line(jan, "1").gross_tax += 0.01   # a rounding halala: no check
        self.assertFalse([m for m in jan._get_checks() if "differs from the total" in m])
        self._line(jan, "1").gross_tax += 10.0   # as if a line had been computed from other entries
        self.assertTrue([m for m in jan._get_checks() if "differs from the total" in m])

    # ------------------------------------------------------------------ reminders
    def test_cron_runs_every_day(self):
        """17.0: a cron runs numbercall times; ours must not stop after the first day."""
        cron = self.env.ref("sa_wht_return.ir_cron_sa_wht_return_reminders")
        self.assertEqual(cron.numbercall, -1)
        self.assertTrue(cron.active)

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
        self._pay(self._bill(10000.0, "2026-12-01", self.rent), "2026-12-02")
        dec = self._return("2026-12-01")
        other = self.env["res.company"].sudo().create({"name": "Other Co"})
        stranger = new_test_user(self.env, login="wht_stranger", groups="account.group_account_manager",
                                 company_id=other.id, company_ids=[Command.set(other.ids)])
        with self.assertRaises(AccessError):
            dec.with_user(stranger).line_ids.read(["tax"])
        with self.assertRaises(AccessError):
            dec.item_ids.with_user(stranger).read(["tax"])
