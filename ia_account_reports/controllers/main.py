# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
import io
import json

import xlsxwriter

from odoo import http
from odoo.http import request
from odoo.http.stream import content_disposition


class IaAccountReportController(http.Controller):

    @http.route("/ia_account_reports/xlsx", type="http", auth="user", methods=["POST"])
    def ia_account_report_xlsx(self, options="{}", **kwargs):
        """The Excel file of the report on screen. It reads with the user's own rights (no sudo)."""
        Report = request.env["ia.account.report"]
        data = Report._ia_compute(Report._ia_options(json.loads(options or "{}")), line_limit=None)
        content = self._ia_xlsx(data, rtl=request.env.user.lang and request.env["res.lang"]._lang_get(request.env.user.lang).direction == "rtl")
        filename = f"{data['title']} {data['options']['date_from']} {data['options']['date_to']}.xlsx"
        return request.make_response(content, headers=[
            ("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("Content-Disposition", content_disposition(filename)),
        ])

    def _ia_xlsx(self, data, rtl=False):
        output = io.BytesIO()
        # strings_to_formulas off: account names and labels are user text, never formulas
        book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False})
        sheet = book.add_worksheet(data["title"][:31])
        if rtl:
            sheet.right_to_left()
        bold = book.add_format({"bold": True})
        head = book.add_format({"bold": True, "bg_color": "#EEEEEE", "border": 1})
        # third section empty: a zero shows blank, as on screen, and stays a number for sums
        num = book.add_format({"num_format": "#,##0.00;(#,##0.00);"})
        num_bold = book.add_format({"num_format": "#,##0.00;(#,##0.00);", "bold": True})
        lab = data["labels"]
        sheet.write(0, 0, f"{data['title']} - {data['company']}", bold)
        sheet.write(1, 0, f"{data['period']} - {data['currency']}")
        r = 3
        if data["report"] == "trial_balance":
            headers = [lab["account"], f"{lab['opening']} {lab['debit']}", f"{lab['opening']} {lab['credit']}",
                       f"{lab['period']} {lab['debit']}", f"{lab['period']} {lab['credit']}",
                       f"{lab['closing']} {lab['debit']}", f"{lab['closing']} {lab['credit']}"]
            keys = ("opening_debit", "opening_credit", "debit", "credit", "closing_debit", "closing_credit")
            sheet.write_row(r, 0, headers, head)
            sheet.set_column(0, 0, 45)
            sheet.set_column(1, 6, 16)
            for group in data["groups"]:
                if group["name"]:
                    r += 1
                    sheet.write(r, 0, group["name"], bold)
                for row in group["rows"]:
                    r += 1
                    sheet.write(r, 0, f"{row['code']} {row['name']}".strip())
                    for c, k in enumerate(keys, 1):
                        sheet.write_number(r, c, row[k], num)
            r += 1
            sheet.write(r, 0, lab["total"], bold)
            for c, k in enumerate(keys, 1):
                sheet.write_number(r, c, sum(row[k] for g in data["groups"] for row in g["rows"]), num_bold)
        else:
            headers = [lab["date"], lab["entry"], lab["partner"], lab["label"], lab["debit"], lab["credit"], lab["balance"]]
            sheet.write_row(r, 0, headers, head)
            sheet.set_column(0, 1, 16)
            sheet.set_column(2, 3, 35)
            sheet.set_column(4, 6, 16)
            for entry in data["accounts"]:
                row = entry["row"]
                r += 1
                sheet.write(r, 0, f"{row['code']} {row['name']}".strip(), bold)
                sheet.write_number(r, 4, row["debit"], num_bold)
                sheet.write_number(r, 5, row["credit"], num_bold)
                sheet.write_number(r, 6, row["closing"], num_bold)
                r += 1
                sheet.write(r, 3, lab["opening"])
                sheet.write_number(r, 6, row["opening"], num)
                for line in entry["lines"]:
                    r += 1
                    sheet.write_row(r, 0, [line["date"], line["move"], line["partner"], line["label"]])
                    sheet.write_number(r, 4, line["debit"], num)
                    sheet.write_number(r, 5, line["credit"], num)
                    sheet.write_number(r, 6, line["balance"], num)
        book.close()
        return output.getvalue()
