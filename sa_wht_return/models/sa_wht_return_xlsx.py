# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Excel working paper of a withholding tax return: the ZATCA form, the schedule of every type of
payment, Odoo's lines, the payments, the journal items of every line and the checks. ZATCA takes the return by entry on its portal: this file is for
review, audit and entering the figures."""
import io
from datetime import datetime

import xlsxwriter

from odoo import _, models


class SaWhtReturn(models.Model):
    _inherit = "sa.wht.return"

    def _xlsx_filename(self):
        return f"{self.name}.xlsx".replace("/", "-")

    def _xlsx_content(self):
        self.ensure_one()
        rtl = (self.env.lang or "en_US").startswith("ar")
        out = io.BytesIO()
        book = xlsxwriter.Workbook(out, {
            "in_memory": True,
            # names come from users (a supplier called "=HYPERLINK(...)"): write text, never a formula
            "strings_to_formulas": False,
        })
        money = "#,##0.00;-#,##0.00"
        f = {
            "title": book.add_format({"bold": True, "font_size": 14}),
            "label": book.add_format({"bold": True}),
            "head": book.add_format({"bold": True, "bg_color": "#E8E1EC", "border": 1, "text_wrap": True,
                                     "valign": "top"}),
            "text": book.add_format({"border": 1, "valign": "top"}),
            "wrap": book.add_format({"border": 1, "text_wrap": True, "valign": "top"}),
            "money": book.add_format({"border": 1, "num_format": money}),
            "date": book.add_format({"border": 1, "num_format": "yyyy-mm-dd"}),
            "total": book.add_format({"bold": True, "border": 1, "top": 2, "num_format": money}),
            "total_text": book.add_format({"bold": True, "border": 1, "top": 2}),
            "amber": book.add_format({"border": 1, "font_color": "#8A5300", "text_wrap": True}),
        }
        Line = self.env["sa.wht.return.line"]
        Item = self.env["sa.wht.return.item"]
        Row = self.env["sa.wht.return.portal"]
        codes = dict(Line.fields_get(["code"], ["selection"])["code"]["selection"])
        ptypes = dict(Row.fields_get(["portal_type"], ["selection"])["portal_type"]["selection"])
        row_str = Row.fields_get(["portal_type", "rate", "applies", "base", "tax"], ["string"])
        kinds = dict(Item.fields_get(["kind"], ["selection"])["kind"]["selection"])
        line_str = Line.fields_get(
            ["code", "rate", "gross_base", "gross_tax", "deducted_base", "deducted_tax", "base", "tax"], ["string"])
        item_str = Item.fields_get(
            ["date", "partner_id", "country_id", "portal_type", "code", "kind", "rate", "documents", "move_id",
             "base", "tax"], ["string"])

        def sheet(name, widths):
            ws = book.add_worksheet(name[:31])
            if rtl:
                ws.right_to_left()
            for col, width in enumerate(widths):
                ws.set_column(col, col, width)
            return ws

        def header(ws, row, labels):
            for col, label in enumerate(labels):
                ws.write(row, col, label, f["head"])
            ws.freeze_panes(row + 1, 0)

        # ---- 1. The ZATCA form, row by row as the e-service asks for it
        ws = sheet(_("ZATCA Form"), [6, 44, 10, 14, 20, 20])
        ws.write(0, 0, self.name, f["title"])
        ws.write(1, 0, _("Company"), f["label"])
        ws.write(1, 2, self.company_id.name)
        ws.write(2, 0, _("Due Date"), f["label"])
        ws.write_datetime(2, 2, self._xlsx_dt(self.date_due), book.add_format({"num_format": "yyyy-mm-dd"}))
        header(ws, 4, ["#"] + [row_str[x]["string"] for x in ("portal_type", "rate", "applies", "base", "tax")])
        row = 5
        for line in self.portal_ids:
            ws.write_number(row, 0, line.sequence, f["text"])
            ws.write(row, 1, ptypes.get(line.portal_type, line.portal_type), f["wrap"])
            ws.write_number(row, 2, line.rate, f["text"])
            ws.write(row, 3, _("Applies") if line.applies else _("Does not apply"), f["text"])
            ws.write_number(row, 4, line.base, f["money"])
            ws.write_number(row, 5, line.tax, f["money"])
            row += 1
        for number, label, value, fmt in (
                (14, _("Monthly total"), self.portal_tax, "total"),
                (15, _("Late payment fine (estimate)"), self.late_fine, "money"),
                (16, _("Total tax and fine due"), self.total_due, "total")):
            text = f["total_text"] if fmt == "total" else f["text"]
            ws.write_number(row, 0, number, text)
            ws.write(row, 1, label, text)
            for col in (2, 3, 4):
                ws.write(row, col, "", text)
            ws.write_number(row, 5, value, f[fmt])
            row += 1

        # ---- 2. The schedule of every type that applies (the e-service asks to attach it)
        ws = sheet(_("Schedules"), [44, 34, 16, 12, 30, 18, 18])
        header(ws, 0, [item_str[x]["string"] for x in ("portal_type", "partner_id", "country_id", "date",
                                                         "documents", "base", "tax")])
        row = 1
        for line in self.portal_ids.filtered("applies"):
            schedule = self.item_ids.filtered(lambda i: i.portal_type == line.portal_type)
            for item in schedule:
                ws.write(row, 0, ptypes.get(item.portal_type, item.portal_type), f["wrap"])
                ws.write(row, 1, item.partner_id.display_name or "", f["text"])
                ws.write(row, 2, item.country_id.name or "", f["text"])
                ws.write_datetime(row, 3, self._xlsx_dt(item.date), f["date"])
                ws.write(row, 4, item.documents or "", f["wrap"])
                ws.write_number(row, 5, item.base, f["money"])
                ws.write_number(row, 6, item.tax, f["money"])
                row += 1
            ws.write(row, 0, _("Total"), f["total_text"])
            for col in (1, 2, 3, 4):
                ws.write(row, col, "", f["total_text"])
            ws.write_number(row, 5, sum(schedule.mapped("base")), f["total"])
            ws.write_number(row, 6, sum(schedule.mapped("tax")), f["total"])
            row += 2

        # ---- 3. Payments
        ws = sheet(_("Payments"), [12, 34, 16, 44, 50, 26, 8, 30, 22, 16, 16])
        cols = ["date", "partner_id", "country_id", "portal_type", "code", "kind", "rate", "documents", "move_id",
                "base", "tax"]
        header(ws, 0, [item_str[x]["string"] for x in cols])
        row = 1
        for item in self.item_ids:
            ws.write_datetime(row, 0, self._xlsx_dt(item.date), f["date"])
            ws.write(row, 1, item.partner_id.display_name or "", f["text"])
            ws.write(row, 2, item.country_id.name or "", f["text"])
            ws.write(row, 3, ptypes.get(item.portal_type, item.portal_type or ""), f["wrap"])
            ws.write(row, 4, codes.get(item.code, item.code or ""), f["wrap"])
            ws.write(row, 5, kinds.get(item.kind, item.kind or ""), f["text"])
            ws.write_number(row, 6, item.rate, f["text"])
            ws.write(row, 7, item.documents or "", f["wrap"])
            ws.write(row, 8, item.move_id.name or "", f["text"])
            ws.write_number(row, 9, item.base, f["money"])
            ws.write_number(row, 10, item.tax, f["money"])
            row += 1
        ws.write(row, 0, _("Total"), f["total_text"])
        for col in range(1, 9):
            ws.write(row, col, "", f["total_text"])
        ws.write_number(row, 9, sum(self.item_ids.mapped("base")), f["total"])
        ws.write_number(row, 10, sum(self.item_ids.mapped("tax")), f["total"])

        # ---- 4. Odoo's lines, to reconcile with the books (not a second return)
        ws = sheet(_("Reconciliation with Odoo"), [60, 22, 16, 16, 16, 16, 16, 16])
        ws.write(0, 0, self.name, f["title"])
        ws.write(1, 0, _("Company"), f["label"])
        ws.write(1, 1, self.company_id.name)
        ws.write(2, 0, _("Due Date"), f["label"])
        ws.write_datetime(2, 1, self._xlsx_dt(self.date_due), book.add_format({"num_format": "yyyy-mm-dd"}))
        ws.write(3, 0, _("The same payments in the 8 lines of Odoo's withholding tax report, to reconcile "
                         "with the books: not a second return."))
        fields_ = ["code", "rate", "gross_base", "gross_tax", "deducted_base", "deducted_tax", "base", "tax"]
        header(ws, 4, [line_str[x]["string"] for x in fields_])
        row = 5
        for line in self.line_ids:
            ws.write(row, 0, codes.get(line.code, line.code), f["wrap"])
            ws.write_number(row, 1, line.rate, f["text"])
            for col, fname in enumerate(fields_[2:], start=2):
                ws.write_number(row, col, line[fname], f["money"])
            row += 1
        ws.write(row, 0, _("9. Total"), f["total_text"])
        ws.write(row, 1, "", f["total_text"])
        for col, fname in enumerate(fields_[2:], start=2):
            ws.write_number(row, col, sum(self.line_ids.mapped(fname)), f["total"])

        # ---- 5. Journal items behind the lines
        ws = sheet(_("Journal items"), [12, 22, 34, 30, 50, 12, 16])
        header(ws, 0, [_("Date"), _("Journal Entry"), _("Partner"), _("Account"), _("Type of payment"),
                       _("Part"), _("Amount")])
        row = 1
        for aml in self._wht_items():
            for code, part, _kind, value in self._item_parts(aml):
                ws.write_datetime(row, 0, self._xlsx_dt(aml.date), f["date"])
                ws.write(row, 1, aml.move_id.name or "", f["text"])
                ws.write(row, 2, aml.partner_id.display_name or "", f["text"])
                ws.write(row, 3, aml.account_id.display_name or "", f["text"])
                ws.write(row, 4, codes.get(code, code), f["wrap"])
                ws.write(row, 5, _("Amount paid") if part == "B" else _("Tax"), f["text"])
                ws.write_number(row, 6, value, f["money"])
                row += 1

        # ---- 6. Checks
        ws = sheet(_("Checks"), [110])
        header(ws, 0, [_("Checks")])
        checks = self._get_checks() if self.state != "filed" else []
        for row, msg in enumerate(checks or [_("No check to read.")], start=1):
            ws.write(row, 0, msg, f["amber"] if checks else f["text"])

        book.close()
        return out.getvalue()

    @staticmethod
    def _xlsx_dt(value):
        return datetime(value.year, value.month, value.day)
