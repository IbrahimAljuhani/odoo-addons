# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Excel working paper of a VAT return: the form, the journal items of every box, the sales and
purchase registers, the corrections of box 14 and the checks. ZATCA takes the return by manual
entry on its portal and publishes no upload layout: this file is for review and audit."""
import io
from collections import OrderedDict
from datetime import datetime

import xlsxwriter

from odoo import _, fields, models


class SaVatReturn(models.Model):
    _inherit = "sa.vat.return"

    def _xlsx_filename(self):
        return f"{self.name}.xlsx".replace("/", "-")

    def _xlsx_content(self):
        self.ensure_one()
        lang = self.env.lang or "en_US"
        rtl = lang.startswith("ar")
        out = io.BytesIO()
        book = xlsxwriter.Workbook(out, {
            "in_memory": True,
            # names and reasons come from users (a partner called "=HYPERLINK(...)"): write text, never a formula
            "strings_to_formulas": False,
        })
        money_fmt = ("#,##0.00;(#,##0.00)" if self.company_id.sa_vat_negative_style == "parentheses"
                     else "#,##0.00;-#,##0.00")
        f = {
            "title": book.add_format({"bold": True, "font_size": 14}),
            "label": book.add_format({"bold": True}),
            "head": book.add_format({"bold": True, "bg_color": "#E8E1EC", "border": 1, "text_wrap": True,
                                     "valign": "top"}),
            "text": book.add_format({"border": 1, "valign": "top"}),
            "wrap": book.add_format({"border": 1, "text_wrap": True, "valign": "top"}),
            "money": book.add_format({"border": 1, "num_format": money_fmt}),
            "date": book.add_format({"border": 1, "num_format": "yyyy-mm-dd"}),
            "total": book.add_format({"bold": True, "border": 1, "top": 2, "num_format": money_fmt}),
            "total_text": book.add_format({"bold": True, "border": 1, "top": 2}),
            "red": book.add_format({"border": 1, "font_color": "#B00020", "text_wrap": True}),
            "amber": book.add_format({"border": 1, "font_color": "#8A5300", "text_wrap": True}),
        }
        strings = self.env["sa.vat.return"].fields_get(
            ["box6_amount", "box12_amount", "box13_vat", "box14_vat", "box15_vat", "box16_vat"], ["string"])
        boxes = dict(self.env["sa.vat.return.line"].fields_get(["box"], ["selection"])["box"]["selection"])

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

        # ---- 1. The return, as the form shows it
        ws = sheet(_("Return"), [26, 60, 18, 18, 18, 40])
        ws.write(0, 0, self.name, f["title"])
        info = [
            (_("Company"), self.company_id.name),
            (_("VAT Number"), self.company_id.vat or ""),
            (_("Period"), f"{self.date_from} - {self.date_to}"),
            (_("Due Date"), str(self.date_due or "")),
            (_("Status"), dict(self._fields["state"]._description_selection(self.env)).get(self.state)),
            (_("ZATCA Reference"), self.zatca_reference or ""),
            (_("Updated from the books on"), self.computed_at and fields.Datetime.context_timestamp(
                self, self.computed_at).strftime("%Y-%m-%d %H:%M") or ""),
        ]
        for i, (label, value) in enumerate(info, start=2):
            ws.write(i, 0, label, f["label"])
            ws.write(i, 1, value)
        row = len(info) + 3
        header(ws, row, [_("Box"), _("Description"), _("Amount (SAR)"), _("Adjustment (SAR)"),
                         _("VAT (SAR)"), _("Adjustment Reason")])

        def box_rows(lines, row):
            for line in lines.sorted("sequence"):
                row += 1
                ws.write(row, 0, line.box, f["text"])
                ws.write(row, 1, boxes.get(line.box, line.box), f["wrap"])
                ws.write_number(row, 2, line.amount, f["money"])
                ws.write_number(row, 3, line.adjustment, f["money"])
                if line.has_vat:
                    ws.write_number(row, 4, line.vat, f["money"])
                else:
                    ws.write(row, 4, "", f["text"])
                ws.write(row, 5, line.adjustment_note or "", f["wrap"])
            return row

        def total_row(row, label, amount=None, adjustment=None, vat=None):
            row += 1
            ws.write(row, 0, "", f["total_text"])
            ws.write(row, 1, label, f["total_text"])
            for col, value in ((2, amount), (3, adjustment), (4, vat)):
                if value is None:
                    ws.write(row, col, "", f["total_text"])
                else:
                    ws.write_number(row, col, value, f["total"])
            ws.write(row, 5, "", f["total_text"])
            return row

        row = box_rows(self.sale_line_ids, row)
        row = total_row(row, strings["box6_amount"]["string"], self.box6_amount, self.box6_adjustment, self.box6_vat)
        row = box_rows(self.purchase_line_ids, row)
        row = total_row(row, strings["box12_amount"]["string"], self.box12_amount, self.box12_adjustment,
                        self.box12_vat)
        for key in ("box13_vat", "box14_vat", "box15_vat", "box16_vat"):
            row = total_row(row, strings[key]["string"], vat=self[key])

        # ---- 2. Journal items of every box
        items = self._box_items()
        ws = sheet(_("Journal Items"), [8, 10, 12, 22, 12, 30, 18, 30, 36, 16])
        header(ws, 0, [_("Box"), _("Column"), _("Date"), _("Journal Entry"), _("Invoice Date"), _("Partner"),
                       _("VAT Number"), _("Account"), _("Label"), _("Amount (SAR)")])
        kinds = {"base": _("Amount"), "tax": _("VAT")}
        for row, (box, _section, kind, line, value) in enumerate(items, start=1):
            partner = line.move_id.commercial_partner_id
            ws.write(row, 0, box, f["text"])
            ws.write(row, 1, kinds[kind], f["text"])
            ws.write_datetime(row, 2, _as_datetime(line.date), f["date"])
            ws.write(row, 3, line.move_id.name or "", f["text"])
            if line.move_id.invoice_date:
                ws.write_datetime(row, 4, _as_datetime(line.move_id.invoice_date), f["date"])
            else:
                ws.write(row, 4, "", f["text"])
            ws.write(row, 5, partner.name or "", f["text"])
            ws.write(row, 6, partner.vat or "", f["text"])
            ws.write(row, 7, line.account_id.display_name or "", f["text"])
            ws.write(row, 8, line.name or "", f["text"])
            ws.write_number(row, 9, value, f["money"])
        if items:
            ws.autofilter(0, 0, len(items), 9)

        # ---- 3, 4. Sales and purchase registers: one row per document
        for section, title, who in (("sale", _("Sales Register"), _("Customer")),
                                    ("purchase", _("Purchase Register"), _("Vendor"))):
            docs = OrderedDict()
            for box, sec, kind, line, value in items:
                if sec != section:
                    continue
                doc = docs.setdefault(line.move_id, {"boxes": [], "base": 0.0, "tax": 0.0})
                if box not in doc["boxes"]:
                    doc["boxes"].append(box)
                doc[kind] += value
            ws = sheet(title, [12, 22, 12, 30, 18, 16, 10, 18, 18])
            header(ws, 0, [_("Date"), _("Number"), _("Invoice Date"), who, _("VAT Number"), _("Country"),
                           _("Box"), _("Amount (SAR)"), _("VAT (SAR)")])
            row = 0
            for move, doc in docs.items():
                row += 1
                partner = move.commercial_partner_id
                ws.write_datetime(row, 0, _as_datetime(move.date), f["date"])
                ws.write(row, 1, move.name or "", f["text"])
                if move.invoice_date:
                    ws.write_datetime(row, 2, _as_datetime(move.invoice_date), f["date"])
                else:
                    ws.write(row, 2, "", f["text"])
                ws.write(row, 3, partner.name or "", f["text"])
                ws.write(row, 4, partner.vat or "", f["text"])
                ws.write(row, 5, partner.country_id.code or "", f["text"])
                ws.write(row, 6, ", ".join(doc["boxes"]), f["text"])
                ws.write_number(row, 7, doc["base"], f["money"])
                ws.write_number(row, 8, doc["tax"], f["money"])
            if row:
                ws.write(row + 1, 6, _("Total"), f["total_text"])
                ws.write_formula(row + 1, 7, f"=SUM(H2:H{row + 1})", f["total"],
                                 sum(d["base"] for d in docs.values()))
                ws.write_formula(row + 1, 8, f"=SUM(I2:I{row + 1})", f["total"],
                                 sum(d["tax"] for d in docs.values()))
                ws.autofilter(0, 0, row, 8)

        # ---- 5. Corrections of box 14
        if self.correction_ids:
            ws = sheet(_("Corrections (box 14)"), [14, 40, 18, 40, 18])
            header(ws, 0, [_("Period of the error"), _("Direction"), _("VAT difference (SAR)"), _("Reason"),
                           _("In box 14 (SAR)")])
            directions = dict(self.correction_ids._fields["direction"]._description_selection(self.env))
            for row, corr in enumerate(self.correction_ids, start=1):
                ws.write_datetime(row, 0, _as_datetime(corr.period_date), f["date"])
                ws.write(row, 1, directions.get(corr.direction, ""), f["wrap"])
                ws.write_number(row, 2, corr.amount, f["money"])
                ws.write(row, 3, corr.name or "", f["wrap"])
                ws.write_number(row, 4, corr.signed_amount, f["money"])

        # ---- 6. Checks
        ws = sheet(_("Checks"), [14, 110])
        header(ws, 0, [_("Level"), _("Message")])
        checks = self._get_checks() if self.state != "filed" else []
        if not checks:
            ws.write(1, 0, "", f["text"])
            ws.write(1, 1, _("Checks are not run on a filed return.") if self.state == "filed"
                     else _("No check to report."), f["wrap"])
        for row, (level, msg) in enumerate(checks, start=1):
            style = f["red"] if level == "block" else f["amber"]
            ws.write(row, 0, _("Blocking:") if level == "block" else _("Warning:"), style)
            ws.write(row, 1, msg, style)

        book.close()
        return out.getvalue()


def _as_datetime(value):
    return datetime(value.year, value.month, value.day)
