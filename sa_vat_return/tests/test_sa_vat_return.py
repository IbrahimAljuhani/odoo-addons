# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Known answers for the Saudi VAT return.

- test_known_answers: twelve cases computed by hand (the same as the private lab test).
- test_official_example: ZATCA's worked example, "Simplified guidelines on filing the tax
  return" (2023), p.23, to the riyal, with proportional deduction and a correction.
- 1.1: Excel working paper, reminders, document checks.
- 1.2: settings (check levels, correction limit, box 15, negative amounts).
- 1.2.2: late documents check, Excel formula injection, search by name, delete rules.
"""
import io
import zipfile

from freezegun import freeze_time

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

from ..models.boxes import INPUT_BOXES, MANUAL_TAGS


@tagged("post_install", "-at_install")
class TestSaVatReturn(AccountTestInvoicingCommon):

    @classmethod
    @AccountTestInvoicingCommon.setup_country("sa")
    def setUpClass(cls):
        super().setUpClass()
        # the test user (accountman) changes settings in several tests: put it in the settings group
        cls.env.ref("sa_vat_return.group_sa_vat_settings").sudo().user_ids = [(4, cls.env.uid)]
        ref = cls.env["account.chart.template"].ref
        cls.tax = {x: ref(x) for x in (
            "sa_sales_tax_15", "sa_private_healthcare_tax_0", "sa_medicines_tax_0",
            "sa_export_sales_tax_0", "sa_exempt_sales_tax_0", "sa_local_sales_tax_0", "sa_purchase_tax_15",
            "sa_import_tax_paid_15_paid_to_customs", "sa_import_tax_paid_15_paid_to_customs_vat",
            "sa_rcp_tax_15", "sa_purchases_tax_0", "sa_exempt_purchases_tax",
        )}
        # Odoo 20 no longer ships the 15% tax for citizens (sa_ph_pe_hs_tax_15). The same case is a tax
        # the user made: base tagged 2(B) like the 0% healthcare tax, but a 15% tax line that is in no box.
        cls.tax["sa_ph_pe_hs_tax_15"] = cls.tax["sa_private_healthcare_tax_0"].copy(
            {"name": "15% citizens (user tax)", "amount": 15.0, "active": True})

    def _move(self, move_type, lines, date):
        move = self._create_invoice(
            move_type=move_type, invoice_date=date, partner_id=self.partner_a,
            invoice_line_ids=[
                self._prepare_invoice_line(
                    price_unit=p, tax_ids=self.env["account.tax"].union(*(self.tax[t] for t in taxes)))
                for p, taxes in lines
            ],
        )
        move.action_post()
        return move

    def _tag_entry(self, tag_name, amount, date):
        tag = self.env["account.account.tag"]._get_tax_tags(tag_name, self.env.ref("base.sa").id)
        move = self.env["account.move"].create({
            "move_type": "entry", "date": date, "journal_id": self.company_data["default_journal_misc"].id,
            "line_ids": [
                Command.create({"name": "c", "account_id": self.company_data["default_account_expense"].id,
                                "debit": amount}),
                Command.create({"name": "c", "account_id": self.env["account.chart.template"].ref("sa_account_201017").id,
                                "credit": amount, "tax_tag_ids": [Command.set(tag.ids)]}),
            ],
        })
        move.action_post()

    def _return(self, date_from, periodicity="quarterly"):
        return self.env["sa.vat.return"].create({"periodicity": periodicity, "date_from": date_from})

    def _box(self, ret, box):
        return ret.line_ids.filtered(lambda line: line.box == box)

    def _assert_box(self, ret, box, amount, vat=None, adjustment=0.0):
        line = self._box(ret, box)
        self.assertAlmostEqual(line.amount, amount, places=2, msg=f"box {box} amount")
        self.assertAlmostEqual(line.adjustment, adjustment, places=2, msg=f"box {box} adjustment")
        if vat is not None:
            self.assertAlmostEqual(line.vat, vat, places=2, msg=f"box {box} VAT")

    # ------------------------------------------------------------------ twelve cases
    def test_known_answers(self):
        d, after = "2026-02-10", "2026-04-05"
        self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], d)
        self._move("out_refund", [(200, ["sa_sales_tax_15"])], d)
        self._move("out_invoice", [(1000, ["sa_private_healthcare_tax_0"])], d)
        self._move("out_invoice", [(500, ["sa_ph_pe_hs_tax_15"])], d)
        self._move("out_invoice", [(500, ["sa_medicines_tax_0"])], d)
        self._move("out_invoice", [(2000, ["sa_export_sales_tax_0"])], d)
        self._move("out_invoice", [(300, ["sa_exempt_sales_tax_0"])], d)
        self._move("out_invoice", [(100, ["sa_local_sales_tax_0"])], d)
        self._move("in_invoice", [(400, ["sa_purchase_tax_15"])], d)
        self._move("in_invoice", [(1000, ["sa_import_tax_paid_15_paid_to_customs"]),
                                  (150, ["sa_import_tax_paid_15_paid_to_customs_vat"])], d)
        self._move("in_invoice", [(1000, ["sa_rcp_tax_15"])], d)
        self._move("in_invoice", [(250, ["sa_purchases_tax_0"])], d)
        self._move("in_invoice", [(150, ["sa_exempt_purchases_tax"])], d)
        self._tag_entry("14(T)", 100, d)
        self._move("out_invoice", [(9999, ["sa_sales_tax_15"])], after)

        ret = self._return("2026-01-01")
        self.assertEqual((ret.date_from.isoformat(), ret.date_to.isoformat()), ("2026-01-01", "2026-03-31"))
        self.assertEqual(ret.date_due.isoformat(), "2026-04-30")
        self._assert_box(ret, "1", 800, 120)
        self._assert_box(ret, "2", 1500)  # positive, unlike Odoo's report definition
        self._assert_box(ret, "3", 500)
        self._assert_box(ret, "4", 2000)
        self._assert_box(ret, "5", 300)
        self._assert_box(ret, "7", 400, 60)
        self._assert_box(ret, "8", 1000, 150)
        self._assert_box(ret, "9", 1000, 0)  # net reverse charge, as on the form
        self._assert_box(ret, "10", 250)
        self._assert_box(ret, "11", 150)
        self.assertAlmostEqual(ret.box6_amount, 5100)
        self.assertAlmostEqual(ret.box6_vat, 120)
        self.assertAlmostEqual(ret.box12_amount, 2800)
        self.assertAlmostEqual(ret.box12_vat, 210)
        self.assertAlmostEqual(ret.box13_vat, -90)
        # The entry tagged 14(T) is not taken (ambiguous sign in Odoo); the return warns.
        self.assertAlmostEqual(ret.box14_vat, 0)
        messages = " ".join(msg for _level, msg in ret._get_checks())
        self.assertIn("14(T)", messages)
        # The 15% citizen tax line (75) is in no box: warned.
        self.assertIn("in no box", messages)

        # A correction of 100 underpaid adds to the VAT due.
        ret.correction_ids = [Command.create({
            "name": "missed invoice", "period_date": "2025-11-15", "direction": "under", "amount": 100})]
        self.assertAlmostEqual(ret.box14_vat, 100)
        self.assertAlmostEqual(ret.box16_vat, 10)

    # ------------------------------------------------------------------ ZATCA's example
    def test_official_example(self):
        d = "2026-05-15"
        self._move("out_invoice", [(1_600_000, ["sa_sales_tax_15"])], d)
        self._move("out_invoice", [(400_000, ["sa_export_sales_tax_0"])], d)
        self._move("out_invoice", [(30_000, ["sa_exempt_sales_tax_0"])], d)
        self._move("in_invoice", [(400_000, ["sa_purchase_tax_15"])], d)
        self._move("in_invoice", [(800_000, ["sa_import_tax_paid_15_paid_to_customs"]),
                                  (120_000, ["sa_import_tax_paid_15_paid_to_customs_vat"])], d)
        self._move("in_invoice", [(80_000, ["sa_rcp_tax_15"])], d)

        ret = self._return("2026-05-01", periodicity="monthly")
        self.assertEqual(ret.date_to.isoformat(), "2026-05-31")
        # Default proportional deduction: 10% of the purchases serve exempt supplies.
        for box, adj in (("7", 40_000), ("8", 80_000), ("9", 8_000)):
            self._box(ret, box).write({"adjustment": adj, "adjustment_note": "proportional deduction 90%"})
        ret.correction_ids = [Command.create({
            "name": "underpaid VAT last return", "period_date": "2026-04-15", "direction": "under", "amount": 4_000})]

        self._assert_box(ret, "1", 1_600_000, 240_000)
        self._assert_box(ret, "4", 400_000)
        self._assert_box(ret, "5", 30_000)
        self._assert_box(ret, "7", 400_000, 54_000, adjustment=40_000)
        self._assert_box(ret, "8", 800_000, 108_000, adjustment=80_000)
        self._assert_box(ret, "9", 80_000, -1_200, adjustment=8_000)
        self.assertAlmostEqual(ret.box6_amount, 2_030_000)
        self.assertAlmostEqual(ret.box6_vat, 240_000)
        self.assertAlmostEqual(ret.box12_amount, 1_280_000)
        self.assertAlmostEqual(ret.box12_adjustment, 128_000)
        self.assertAlmostEqual(ret.box12_vat, 160_800)
        self.assertAlmostEqual(ret.box13_vat, 79_200)
        self.assertAlmostEqual(ret.box14_vat, 4_000)
        self.assertAlmostEqual(ret.box16_vat, 83_200)
        # The books hold the full VAT; the form figure differs only by the adjustments.
        self.assertAlmostEqual(self._box(ret, "9").ledger_vat, 0)
        # The proportional deduction is not in the books: no ledger-versus-form warning for it.
        self.assertNotIn("the books hold", " ".join(msg for _level, msg in ret._get_checks()))

    # ------------------------------------------------------------------ rules and workflow
    def test_correction_rules(self):
        ret = self._return("2026-07-01")
        ret.correction_ids = [
            Command.create({"name": "a", "period_date": "2026-01-10", "direction": "under", "amount": 10_000}),
            Command.create({"name": "b", "period_date": "2026-02-10", "direction": "under", "amount": 6_000}),
        ]
        with self.assertRaisesRegex(UserError, "15,000"):
            ret.action_review()
        ret.correction_ids.unlink()
        ret.correction_ids = [Command.create(
            {"name": "old", "period_date": "2019-03-10", "direction": "over", "amount": 500})]
        with self.assertRaisesRegex(UserError, "5 years"):
            ret.action_review()
        ret.correction_ids.unlink()
        ret.correction_ids = [Command.create(
            {"name": "ok", "period_date": "2026-03-10", "direction": "over", "amount": 500})]
        self.assertAlmostEqual(ret.box16_vat, -500)
        ret.action_review()
        self.assertEqual(ret.state, "reviewed")

    def test_workflow(self):
        self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], "2026-08-10")
        self._move("in_invoice", [(3000, ["sa_purchase_tax_15"])], "2026-08-11")
        ret = self._return("2026-08-01", periodicity="monthly")
        self.assertAlmostEqual(ret.box16_vat, -300)
        ret.action_review()
        ret.action_file()
        self.assertEqual(ret.state, "filed")
        self.assertTrue(self.env["ir.attachment"].search([("res_model", "=", ret._name), ("res_id", "=", ret.id)]))
        with self.assertRaises(UserError):
            ret.action_draft()
        with self.assertRaises(UserError):
            ret.unlink()
        ret.action_lock_period()
        self.assertEqual(ret.company_id.tax_lock_date, ret.date_to)
        # The credit of 300 is proposed as box 15 of the next return.
        nxt = self.env["sa.vat.return"].create({"periodicity": "monthly", "date_from": "2026-09-01",
                                                "date_to": "2026-09-30"})
        self.assertAlmostEqual(nxt.carried_forward, 300)
        self.assertAlmostEqual(nxt.box16_vat, -300)
        # An August invoice booked in September, after the lock: check 10 points at the filed return.
        late = self._create_invoice(
            move_type="out_invoice", invoice_date="2026-08-20", date="2026-09-05", partner_id=self.partner_a,
            invoice_line_ids=[self._prepare_invoice_line(price_unit=100, tax_ids=self.tax["sa_sales_tax_15"])])
        late.action_post()
        self.assertEqual(late.date.isoformat(), "2026-09-05")
        nxt._refresh_lines()
        messages = " ".join(msg for _level, msg in nxt._get_checks())
        self.assertIn(late.name, messages)
        self.assertIn(ret.name, messages)

    def test_names_and_reasons(self):
        self.assertEqual(self._return("2026-01-01").name, "VAT January - March 2026")
        ret = self._return("2026-04-01", periodicity="monthly")
        self.assertEqual(ret.name, "VAT April 2026")
        self.assertEqual(ret.search([("name", "ilike", "2026")]) & ret, ret)
        # Every box without a reason is named in one message.
        with self.assertRaisesRegex(ValidationError, "7, 8"):
            ret.write({"line_ids": [Command.update(self._box(ret, b).id, {"adjustment": 10}) for b in ("7", "8")]})

    def test_tags_match_odoo_report(self):
        """Guard: every tag of l10n_sa's VAT return is read by this module (or deliberately not)."""
        report = self.env.ref("l10n_sa.tax_report_vat_filing")
        odoo_tags = {e.formula.lstrip("-") for e in report.line_ids.expression_ids if e.engine == "tax_tags"}
        ours = {n for base, tax, _s, _sec in INPUT_BOXES.values() for n in (base, tax) if n} | set(MANUAL_TAGS)
        self.assertEqual(odoo_tags, ours)

    def test_arabic_terms(self):
        """i18n/ar.po loads: field labels, selection values, view words and messages from the code."""
        self.env["res.lang"]._activate_lang("ar_001")
        self.env["ir.module.module"]._load_module_terms(["sa_vat_return"], ["ar_001"])
        ar = self.env(context=dict(self.env.context, lang="ar_001"))
        fields_ar = ar["sa.vat.return"].fields_get(["periodicity", "state"], ["string", "selection"])
        self.assertEqual(fields_ar["periodicity"]["string"], "الوتيرة")
        self.assertIn(("monthly", "شهريا"), fields_ar["periodicity"]["selection"])
        self.assertIn(("filed", "مقدّم"), fields_ar["state"]["selection"])
        box_ar = dict(ar["sa.vat.return.line"].fields_get(["box"], ["selection"])["box"]["selection"])
        self.assertEqual(box_ar["4"], "4. الصادرات")
        form = ar["sa.vat.return"].get_view(view_type="form")["arch"]
        self.assertIn("تحديث من الدفاتر", form)
        ret = self._return("2026-04-01", "monthly")
        self.assertEqual(ar["sa.vat.return"].browse(ret.id).name, "إقرار أبريل 2026")
        ret.correction_ids = [Command.create({
            "name": "missed invoice", "period_date": "2026-02-10", "direction": "under", "amount": 100})]
        # Every fixed word of the PDF is translated (a label inside a paragraph with fields was not).
        html = ar["ir.actions.report"]._render_qweb_html("sa_vat_return.action_report_sa_vat_return", ret.ids)[0]
        html = html.decode() if isinstance(html, bytes) else html
        for word in ("الفترة:", "المبلغ (ريال)", "الضريبة (ريال)", "صافي الضريبة", "16. صافي الضريبة المستحقة",
                     "فترة الخطأ", "الاتجاه", "السبب", "في البند 14 (ريال)",
                     "1. المبيعات الخاضعة للنسبة الأساسية", "11. المشتريات المعفاة"):
            self.assertIn(word, html)
        for word in ("Period:", "Amount (SAR)", "Net VAT", "Period of the error", "In box 14"):
            self.assertNotIn(word, html)
        self.assertIn("قفل ضرائب هذه الفترة", form)
        self.assertEqual(ar._("Blocking:"), "مانع:")

    # ------------------------------------------------------------------ 1.1
    def test_xlsx(self):
        sale = self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], "2026-06-10")
        bill = self._move("in_invoice", [(400, ["sa_purchase_tax_15"])], "2026-06-11")
        ret = self._return("2026-06-01", periodicity="monthly")
        action = ret.action_export_xlsx()
        self.assertEqual(action["url"], f"/sa_vat_return/xlsx/{ret.id}")
        content = ret._xlsx_content()
        with zipfile.ZipFile(io.BytesIO(content)) as book:
            workbook = book.read("xl/workbook.xml").decode()
            strings = book.read("xl/sharedStrings.xml").decode()
        for sheet in ("Return", "Journal Items", "Sales Register", "Purchase Register", "Checks"):
            self.assertIn(f'name="{sheet}"', workbook)
        for text in (sale.name, bill.name, "1. Standard rated sales", "16. Net VAT due (or claimed)"):
            self.assertIn(text, strings)
        # Every item behind the boxes is listed, with the box's sign: sales VAT 150, purchase VAT 60.
        values = {(box, kind): value for box, _sec, kind, _line, value in ret._box_items()}
        self.assertAlmostEqual(values[("1", "base")], 1000)
        self.assertAlmostEqual(values[("1", "tax")], 150)
        self.assertAlmostEqual(values[("7", "tax")], 60)

    def test_reminders(self):
        user = self.env.user
        self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], "2026-08-10")
        with freeze_time("2026-09-03"):
            august = self._return("2026-08-01", periodicity="monthly")
            august.action_review()
            august.action_file()
        with freeze_time("2026-10-25"):
            self.env["sa.vat.return"]._cron_reminders()
            september = self.env["sa.vat.return"].search(
                [("company_id", "=", august.company_id.id), ("date_from", "=", "2026-09-01")])
            self.assertEqual(len(september), 1, "the next return is created once its period has ended")
            self.assertEqual((september.periodicity, september.date_to.isoformat()), ("monthly", "2026-09-30"))
            self.assertEqual(september.user_id, user)
            self.assertEqual(len(september.activity_ids), 1, "due on 31 October: reminded 10 days before")
            self.assertEqual(september.activity_ids.date_deadline.isoformat(), "2026-10-31")
            self.env["sa.vat.return"]._cron_reminders()
            self.assertEqual(len(september.activity_ids), 1, "no second reminder")
            self.assertFalse(self.env["sa.vat.return"].search(
                [("company_id", "=", august.company_id.id), ("date_from", "=", "2026-10-01")]),
                "October has not ended")
            september.action_review()
            september.action_file()
            self.assertFalse(september.activity_ids, "filing closes the reminder")
        with freeze_time("2026-12-20"):
            # October ended, but its due date (30 November) has passed: no back-dated return.
            self.env["sa.vat.return"]._cron_reminders()
            self.assertFalse(self.env["sa.vat.return"].search(
                [("company_id", "=", august.company_id.id), ("date_from", "=", "2026-10-01")]))
        # A return without a responsible (created before 1.1) reminds its creator, never OdooBot.
        september.user_id = False
        self.assertEqual(september._responsible(), september.create_uid)

    def test_document_checks(self):
        sa = self.env.ref("base.sa")
        # 20.0 computes is_company: a Saudi partner without VAT is a company when it has a commercial registration.
        self.partner_a.write({"vat": False, "country_id": sa.id, "additional_identifiers": {"SA_CRN": "1010123456"}})
        self.assertTrue(self.partner_a.is_company)
        self.partner_b.write({"is_company": True, "vat": "300000000000003", "country_id": sa.id,
                              "category_id": [Command.link(self.env.ref("sa_vat_return.partner_category_government").id)]})
        d = "2026-03-10"
        no_vat = self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], d)
        export = self._move("out_invoice", [(500, ["sa_export_sales_tax_0"])], d)
        rcm = self._move("in_invoice", [(300, ["sa_rcp_tax_15"])], d)
        note = self._move("out_refund", [(100, ["sa_sales_tax_15"])], d)
        government = self._create_invoice(
            move_type="out_invoice", invoice_date=d, partner_id=self.partner_b,
            invoice_line_ids=[self._prepare_invoice_line(price_unit=700, tax_ids=self.tax["sa_sales_tax_15"])])
        government.action_post()
        ret = self._return("2026-03-01", periodicity="monthly")
        messages = " ".join(msg for _level, msg in ret._get_checks())
        self.assertIn("without a VAT number", messages)
        self.assertIn(no_vat.name, messages)
        self.assertIn("Exports (box 4)", messages)
        self.assertIn(export.name, messages)
        self.assertIn("Reverse charge (box 9)", messages)
        self.assertIn(rcm.name, messages)
        self.assertIn("Credit notes without their original invoice", messages)
        self.assertIn(note.name, messages)
        self.assertIn("government entities", messages)
        self.assertIn(government.name, messages)
        self.assertNotIn("The books changed", messages)
        # A document posted after the figures were read is reported until the return is updated.
        self._move("out_invoice", [(50, ["sa_sales_tax_15"])], d)
        ret.invalidate_recordset()
        self.assertIn("The books changed after the figures were read, in box(es) 1", " ".join(
            msg for _level, msg in ret._get_checks()))
        ret.action_refresh()
        self.assertNotIn("The books changed", " ".join(msg for _level, msg in ret._get_checks()))
        # None of them blocks the review: the return itself is right.
        ret.action_review()
        self.assertEqual(ret.state, "reviewed")

    # ------------------------------------------------------------------ 1.2: settings
    def test_check_levels(self):
        """Each check can be off, a warning or blocking; the unknown-tags check always blocks."""
        company = self.env.company
        ret = self._return("2026-07-01")
        ret.correction_ids = [Command.create(
            {"name": "x", "period_date": "2026-03-10", "direction": "under", "amount": 16_000})]
        self.assertIn(("block", True), [(lvl, "16,000" in msg) for lvl, msg in ret._get_checks()])
        company._sa_vat_ensure_check_levels()
        level = company.sa_vat_check_level_ids.filtered(lambda r: r.code == "correction_limit")
        self.assertEqual(len(company.sa_vat_check_level_ids), 17)
        with self.assertRaisesRegex(UserError, "reason"):
            level.level = "warning"
        level.write({"level": "warning", "reason": "test"})
        self.assertFalse(any(lvl == "block" for lvl, _msg in ret._get_checks()))
        ret.action_review()
        self.assertEqual(ret.state, "reviewed")
        ret.action_draft()
        level.write({"level": "off", "reason": "test"})
        self.assertNotIn("16,000", " ".join(msg for _lvl, msg in ret._get_checks()))
        # A warning raised to blocking stops the review (October-December is missing).
        later = self._return("2027-01-01")
        later.action_review()
        later.action_draft()
        company.sa_vat_check_level_ids.filtered(lambda r: r.code == "gap").level = "block"
        with self.assertRaisesRegex(UserError, "gap"):
            later.action_review()
        # The settings button opens the 17 levels of the company.
        action = self.env["res.config.settings"].create({}).action_sa_vat_check_levels()
        self.assertEqual(self.env[action["res_model"]].search_count(action["domain"]), 17)

    def test_correction_settings(self):
        company = self.env.company
        ret = self._return("2026-07-01")
        ret.correction_ids = [
            Command.create({"name": "u", "period_date": "2026-01-10", "direction": "under", "amount": 12_000}),
            Command.create({"name": "o", "period_date": "2026-02-10", "direction": "over", "amount": 9_000}),
        ]
        ret.action_review()  # each direction below 15,000
        ret.action_draft()
        company.sa_vat_correction_limit = 10_000
        with self.assertRaisesRegex(UserError, "10,000"):
            ret.action_review()
        company.sa_vat_correction_basis = "net"  # 12,000 - 9,000 = 3,000 net underpaid
        ret.action_review()
        self.assertEqual(ret.state, "reviewed")

    def test_carry_forward_and_negative_style(self):
        self._move("in_invoice", [(3000, ["sa_purchase_tax_15"])], "2026-08-11")
        aug = self._return("2026-08-01", periodicity="monthly")
        self.assertAlmostEqual(aug.box16_vat, -450)
        self.env.company.sa_vat_carry_forward = "manual"
        sep = self._return("2026-09-01", periodicity="monthly")
        self.assertFalse(sep.carried_forward)
        self.assertIn("-450.00", aug._fmt_amount(aug.box16_vat))
        self.env.company.sa_vat_negative_style = "parentheses"
        self.assertEqual(aug._fmt_amount(aug.box16_vat), "(450.00)")
        self.assertEqual(aug._fmt_amount(-0.001), "0.00")
        html = self.env["ir.actions.report"]._render_qweb_html(
            "sa_vat_return.action_report_sa_vat_return", aug.ids)[0]
        html = html.decode() if isinstance(html, bytes) else html
        self.assertIn("(450.00)", html)
        self.assertNotIn("-450.00", html)
        # Box 14 label follows the company's correction limit.
        self.assertIn("±15,000)", html)
        self.env.company.sa_vat_correction_limit = 1_000
        self.assertEqual(aug._box14_label(), "14. Corrections from previous period (between SAR ±1,000)")
        self.env.company.sa_vat_correction_limit = 0
        self.assertEqual(aug._box14_label(), "14. Corrections from previous period")

    def test_settings_rights_log_and_defaults(self):
        """Only the settings group changes the settings; changes are logged; defaults restore."""
        company = self.env.company
        Log = self.env["sa.vat.return.settings.log"]
        outsider = new_test_user(self.env, login="sa_vat_outsider", company_id=company.id, company_ids=company.ids,
                                 groups="base.group_system,account.group_account_manager")
        with self.assertRaisesRegex(AccessError, "manage settings"):
            company.with_user(outsider).write({"sa_vat_correction_limit": 1000})
        # Saving the settings page unchanged is allowed (nothing changes, nothing is logged).
        company.with_user(outsider).write({"sa_vat_correction_limit": company.sa_vat_correction_limit})
        manager = new_test_user(self.env, login="sa_vat_manager", company_id=company.id, company_ids=company.ids,
                                groups="base.group_system,account.group_account_manager,"
                                       "sa_vat_return.group_sa_vat_settings")
        company.with_user(manager).write({"sa_vat_correction_limit": 1000, "sa_vat_negative_style": "parentheses"})
        logs = Log.search([("company_id", "=", company.id)])
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs.user_id, manager)
        limit_log = logs.filtered(lambda r: r.setting == "sa_vat_correction_limit")
        self.assertEqual((limit_log.setting_name, limit_log.old_display, limit_log.new_display),
                         ("Correction limit", "15,000.00", "1,000.00"))
        company._sa_vat_ensure_check_levels()
        gap = company.sa_vat_check_level_ids.filtered(lambda r: r.code == "gap")
        with self.assertRaises(AccessError):
            gap.with_user(outsider).write({"level": "block"})
        gap.with_user(manager).write({"level": "block"})  # stronger: no reason needed
        drafts = company.sa_vat_check_level_ids.filtered(lambda r: r.code == "drafts")
        drafts.with_user(manager).write({"level": "off", "reason": "drafts are reviewed monthly"})
        last = Log.search([("company_id", "=", company.id)], limit=1)
        self.assertEqual((last.old_display, last.new_display, last.reason),
                         ("Warning", "Off", "drafts are reviewed monthly"))
        # Restore defaults: settings and levels back, each change logged with its reason.
        settings = self.env["res.config.settings"].with_user(manager).create({})
        self.assertTrue(settings.sa_vat_can_manage)
        self.assertFalse(self.env["res.config.settings"].with_user(outsider).create({}).sa_vat_can_manage)
        with self.assertRaises(AccessError):
            self.env["res.config.settings"].with_user(outsider).create({}).action_sa_vat_restore_defaults()
        settings.action_sa_vat_restore_defaults()
        self.assertEqual(company.sa_vat_correction_limit, 15000)
        self.assertEqual(company.sa_vat_negative_style, "minus")
        self.assertEqual(gap.level, "warning")
        self.assertEqual(drafts.level, "warning")
        self.assertEqual(len(Log.search([("company_id", "=", company.id), ("reason", "=", "Defaults restored")])), 4)
        guide = settings.action_sa_vat_settings_guide()
        self.assertTrue(guide["url"].startswith("https://odoo.ia.sa/"))

    def test_ai_export(self):
        """The text for an AI assistant: settings and levels, never amounts or names."""
        company = self.env.company
        self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], "2026-08-10")
        company._sa_vat_ensure_check_levels()
        company.sa_vat_check_level_ids.filtered(lambda r: r.code == "gap").write(
            {"level": "off", "reason": "started mid-year"})
        settings = self.env["res.config.settings"].create({})
        action = settings.action_sa_vat_ai_export()
        text = self.env[action["res_model"]].browse(action["res_id"]).content
        self.assertIn("sa-vat-return-settings", text)
        self.assertIn("(reason: started mid-year)", text)
        self.assertIn("Gap between the previous return and this one, from Warning to Off", text)
        # back to its default: the reason column is cleared, the log keeps the reason
        gap = company.sa_vat_check_level_ids.filtered(lambda r: r.code == "gap")
        gap.write({"level": "warning"})
        self.assertFalse(gap.reason)
        self.assertIn("Gap between the previous return and this one | Off | Warning", text)
        for secret in (company.name, self.partner_a.name, "1,150"):
            self.assertNotIn(secret, text)

    def test_multi_company_isolation(self):
        """1.2.1: a user of another company reads no line of this company's return, adds no
        correction to it, and gets no copy of its settings for an AI assistant."""
        ret = self._return("2026-07-01")
        self.assertTrue(ret.line_ids)
        other = self.env["res.company"].sudo().create({"name": "Other company"})
        stranger = new_test_user(self.env, login="sa_vat_stranger", company_id=other.id, company_ids=other.ids,
                                 groups="account.group_account_manager,sa_vat_return.group_sa_vat_settings")
        self.assertFalse(self.env["sa.vat.return.line"].with_user(stranger).search([("return_id", "=", ret.id)]))
        with self.assertRaises(AccessError):
            self.env["sa.vat.return.correction"].with_user(stranger).create({
                "return_id": ret.id, "name": "x", "period_date": "2026-04-15", "direction": "under", "amount": 1.0})
        with self.assertRaises(AccessError):
            self.env["sa.vat.return.ai.export"].with_user(stranger).create({"company_id": self.env.company.id}).content

    # ------------------------------------------------------------------ 1.2.2
    def test_late_documents_of_a_filed_period(self):
        """Check 10 names customer invoices of a filed period booked later, never vendor bills: input
        VAT may be deducted in a later period (ZATCA input tax deduction guide, 9.2). Its message gives
        the company's correction limit, not a fixed SAR 15,000."""
        self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], "2026-08-10")
        august = self._return("2026-08-01", periodicity="monthly")
        august.action_review()
        august.action_file()
        late_sale = self._create_invoice(
            move_type="out_invoice", invoice_date="2026-08-20", date="2026-09-05", partner_id=self.partner_a,
            invoice_line_ids=[self._prepare_invoice_line(price_unit=100, tax_ids=self.tax["sa_sales_tax_15"])])
        late_sale.action_post()
        late_bill = self._create_invoice(
            move_type="in_invoice", invoice_date="2026-08-21", date="2026-09-06", partner_id=self.partner_a,
            invoice_line_ids=[self._prepare_invoice_line(price_unit=400, tax_ids=self.tax["sa_purchase_tax_15"])])
        late_bill.action_post()
        self.env.company.sa_vat_correction_limit = 1_000
        september = self._return("2026-09-01", periodicity="monthly")
        messages = " ".join(msg for _level, msg in september._get_checks())
        self.assertIn(late_sale.name, messages)
        self.assertNotIn(late_bill.name, messages)
        self.assertIn("1,000.00", messages)
        self.assertNotIn("15,000", messages)

    def test_excel_writes_names_as_text(self):
        """A partner name that looks like a formula stays text in the working paper (formula injection)."""
        self.partner_a.name = '=HYPERLINK("http://example.com","x")'
        self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], "2026-06-10")
        ret = self._return("2026-06-01", periodicity="monthly")
        with zipfile.ZipFile(io.BytesIO(ret._xlsx_content())) as book:
            sheets = [book.read(n).decode() for n in book.namelist() if n.startswith("xl/worksheets/sheet")]
            strings = book.read("xl/sharedStrings.xml").decode()
        self.assertFalse(any("<f>HYPERLINK" in sheet for sheet in sheets), "no cell holds the name as a formula")
        self.assertIn("HYPERLINK", strings, "the name is written as text")
        # A filed return: the Checks sheet says checks are not run, not that there is nothing to report.
        ret.action_review()
        ret.action_file()
        with zipfile.ZipFile(io.BytesIO(ret._xlsx_content())) as book:
            self.assertIn("Checks are not run on a filed return.", book.read("xl/sharedStrings.xml").decode())

    def test_search_by_name(self):
        """The name is computed: a search compares it as the user reads it."""
        january = self._return("2026-01-01")
        april = self._return("2026-04-01", periodicity="monthly")
        Return = self.env["sa.vat.return"]
        self.assertEqual(Return.search([("name", "ilike", "april")]) & (january | april), april)
        self.assertEqual(Return.search([("name", "ilike", "2026")]) & (january | april), january | april)
        self.assertFalse(Return.search([("name", "ilike", "no such return")]) & (january | april))
        self.assertEqual(Return.search([("name", "not ilike", "april")]) & (january | april), january)
        self.assertEqual(Return.search([("name", "=", april.name)]) & (january | april), april)

    def test_delete_rules(self):
        """A filed return and the corrections of a reviewed return cannot be deleted."""
        self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], "2026-08-10")
        ret = self._return("2026-08-01", periodicity="monthly")
        ret.correction_ids = [Command.create({
            "name": "missed invoice", "period_date": "2026-05-15", "direction": "under", "amount": 10})]
        ret.action_review()
        with self.assertRaises(UserError):
            ret.correction_ids.unlink()
        ret.action_file()
        with self.assertRaises(UserError):
            ret.unlink()

    def test_accounting_manager_without_settings_rights(self):
        """1.2.3: an accounting manager who is not a Settings administrator, with no email address,
        locks the period and changes the settings from Accounting > Configuration."""
        company = self.env.company
        accountant = new_test_user(
            self.env, login="sa_vat_accountant", company_id=company.id, company_ids=company.ids, email=False,
            groups="account.group_account_manager,sa_vat_return.group_sa_vat_settings")
        self.assertFalse(accountant.has_group("base.group_system"))
        self._move("out_invoice", [(1000, ["sa_sales_tax_15"])], "2026-08-10")
        ret = self._return("2026-08-01", periodicity="monthly")
        ret.action_review()
        ret.action_file()
        reader = new_test_user(self.env, login="sa_vat_reader", company_id=company.id, company_ids=company.ids,
                               groups="account.group_account_readonly")
        with self.assertRaises(AccessError):
            ret.with_user(reader).action_lock_period()
        ret.with_user(accountant).action_lock_period()
        self.assertEqual(company.tax_lock_date, ret.date_to)
        self.assertTrue(ret.message_ids.filtered(lambda m: "Tax lock date" in str(m.body)))

        # The settings window: same values as the company, saved on it and logged under the user.
        window = self.env["sa.vat.return.settings"].with_user(accountant).create({})
        self.assertTrue(window.sa_vat_can_manage)
        self.assertEqual((window.sa_vat_correction_limit, window.sa_vat_negative_style), (15000, "minus"))
        window.write({"sa_vat_correction_limit": 5000, "sa_vat_negative_style": "parentheses"})
        window.action_save()
        self.assertEqual((company.sa_vat_correction_limit, company.sa_vat_negative_style), (5000, "parentheses"))
        log = self.env["sa.vat.return.settings.log"].search([("company_id", "=", company.id)], limit=1)
        self.assertEqual(log.user_id, accountant)
        window.action_sa_vat_restore_defaults()
        self.assertEqual(company.sa_vat_correction_limit, 15000)
        levels = window.action_sa_vat_check_levels()
        self.assertEqual(levels["res_model"], "sa.vat.return.check.level")

        # Without the settings group: read-only, and saving is refused.
        manager = new_test_user(self.env, login="sa_vat_plain_manager", company_id=company.id,
                                company_ids=company.ids, groups="account.group_account_manager")
        window = self.env["sa.vat.return.settings"].with_user(manager).create({"sa_vat_correction_limit": 1})
        self.assertFalse(window.sa_vat_can_manage)
        with self.assertRaises(AccessError):
            window.action_save()
        self.assertEqual(company.sa_vat_correction_limit, 15000)
        # Another company cannot be reached through the window.
        other = self.env["res.company"].create({"name": "Other SA Co"})
        with self.assertRaises(AccessError):
            self.env["sa.vat.return.settings"].with_user(accountant).create({"company_id": other.id})

    def test_settings_fixes_1_2_3(self):
        company = self.env.company
        with self.assertRaises(ValidationError):
            company.sa_vat_correction_limit = -1
        company.sa_vat_correction_limit = 0  # zero: no limit
        # The minus stays before the number on right-to-left screens.
        label = dict(company._fields["sa_vat_negative_style"].selection)["minus"]
        self.assertTrue(label.startswith("\u200e-1,200.00"))
        # The e-invoicing check says when it does not apply.
        company._sa_vat_ensure_check_levels()
        edi = bool(self.env["ir.module.module"].search_count(
            [("name", "=", "l10n_sa_edi"), ("state", "=", "installed")]))
        einvoice = company.sa_vat_check_level_ids.filtered(lambda r: r.code == "einvoice")
        self.assertEqual((einvoice.applies, bool(einvoice.note)), (edi, not edi))
        gap = company.sa_vat_check_level_ids.filtered(lambda r: r.code == "gap")
        self.assertEqual((gap.applies, gap.note), (True, False))
