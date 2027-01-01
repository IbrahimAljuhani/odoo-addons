# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
import io
import json

import xlsxwriter

from odoo import http
from odoo.http import request
from odoo.http.stream import content_disposition


class IaFinancialStatementsController(http.Controller):

    @http.route("/ia_financial_statements/xlsx", type="http", auth="user", methods=["POST"])
    def ia_financial_statements_xlsx(self, options="{}", **kwargs):
        """The five statements in one Excel file, one sheet each, in the order and with the line codes
        of the filing template, so the figures can be copied line by line. It reads with the user's
        own rights (no sudo)."""
        Statement = request.env["ia.financial.statement"]
        data = Statement._fs_compute(Statement._fs_options(json.loads(options or "{}")))
        lang = request.env.user.lang
        rtl = bool(lang) and request.env["res.lang"]._lang_get(lang).direction == "rtl"
        content = self._fs_xlsx(data, rtl=rtl)
        opts = data["options"]
        filename = f"{data['company']} {opts['date_from']} {opts['date_to']}.xlsx"
        return request.make_response(content, headers=[
            ("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("Content-Disposition", content_disposition(filename)),
        ])

    def _fs_xlsx(self, data, rtl=False):
        output = io.BytesIO()
        # strings_to_formulas off: account names are user text, never formulas
        book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False})
        lab = data["labels"]
        thousands = data["options"]["rounding"] == "thousands"
        fmt = "#,##0;(#,##0);" if thousands else "#,##0.00;(#,##0.00);"
        bold = book.add_format({"bold": True})
        head = book.add_format({"bold": True, "bg_color": "#EEEEEE", "border": 1})
        num = book.add_format({"num_format": fmt})
        num_bold = book.add_format({"num_format": fmt, "bold": True, "top": 1})
        periods = ["current"] + (["prior"] if data["options"]["comparative"] else [])

        def amount(value):
            return round(value / 1000.0) if thousands else value

        def header(sheet, title):
            if rtl:
                sheet.right_to_left()
            sheet.write(0, 0, f"{title} - {data['company']}", bold)
            sheet.write(1, 0, f"{lab['nature']} - {lab['current']} - {lab['level']}")

        for statement in data["statements"]:
            sheet = book.add_worksheet(statement["title"][:31])
            header(sheet, statement["title"])
            r = 3
            if statement["key"] == "equity":
                table = statement["equity"]
                sheet.set_column(0, 0, 45)
                sheet.set_column(1, len(table["columns"]), 18)
                for block in table["blocks"]:
                    sheet.write(r, 0, block["title"], head)
                    sheet.write_row(r, 1, [c["label"] for c in table["columns"]], head)
                    for row in block["rows"]:
                        r += 1
                        sheet.write(r, 0, row["label"], bold if row["total"] else None)
                        for c, value in enumerate(row["values"], 1):
                            # an empty cell stays empty, not zero (filing template rule)
                            if value:
                                sheet.write_number(r, c, amount(value), num_bold if row["total"] else num)
                    r += 2
                continue
            sheet.set_column(0, 0, 55)
            sheet.set_column(1, 1, 45)
            sheet.set_column(2, 2, 8)
            sheet.set_column(3, 4, 18)
            sheet.write_row(r, 0, [lab["code"], lab["line"], lab["note"]] + [lab[f"{p}_end"] for p in periods], head)
            for row in statement["rows"]:
                r += 1
                sheet.write(r, 0, row["full_code"])
                total = row["kind"] == "total"
                sheet.write(r, 1, row["label"], bold if row["kind"] in ("title", "total") else None)
                if row["kind"] == "title":
                    continue
                for c, p in enumerate(periods, 3):
                    if row.get(p):
                        sheet.write_number(r, c, amount(row[p]), num_bold if total else num)
        sheet = book.add_worksheet(lab["checks"][:31])
        if rtl:
            sheet.right_to_left()
        sheet.set_column(0, 0, 110)
        r = 0
        for check in data["checks"] or [{"message": lab["no_checks"]}]:
            sheet.write(r, 0, check["message"])
            for account in check.get("accounts", []):
                r += 1
                sheet.write(r, 0, f"    {account}")
            r += 1
        book.close()
        return output.getvalue()
