# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
import io

import xlsxwriter

from odoo import http
from odoo.http import request
from odoo.http.stream import content_disposition


class IaZakatController(http.Controller):

    # GET: it only reads (the button opens it as a download); nothing is written
    @http.route("/ia_zakat/worksheet/<int:return_id>/xlsx", type="http", auth="user", methods=["GET"])
    def ia_zakat_worksheet_xlsx(self, return_id, **kwargs):
        """The worksheet of one return in Excel, with the user's own rights (no sudo): search() applies the access
        rights and the company rules, so a return the user cannot read is not found."""
        ret = request.env["ia.zakat.return"].search([("id", "=", return_id)])
        if not ret:
            raise request.not_found()
        data = ret._worksheet_data()
        lang = request.env.user.lang
        rtl = bool(lang) and request.env["res.lang"]._lang_get(lang).direction == "rtl"
        content = self._ia_zakat_xlsx(data, rtl=rtl)
        return request.make_response(content, headers=[
            ("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("Content-Disposition", content_disposition(f"{data['name']} - {data['company']}.xlsx")),
        ])

    def _ia_zakat_xlsx(self, data, rtl=False):
        output = io.BytesIO()
        # strings_to_formulas off: line names and reasons are user text, never formulas
        book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False})
        sheet = book.add_worksheet(data["title"][:31])
        if rtl:
            sheet.right_to_left()
        lab = data["labels"]
        title = book.add_format({"bold": True, "font_size": 14})
        bold = book.add_format({"bold": True})
        head = book.add_format({"bold": True, "bg_color": "#EEEEEE", "border": 1})
        muted = book.add_format({"font_color": "#666666"})
        # articles such as "23/1, 24, 30" read left to right, or a right-to-left sheet reorders the numbers
        article = book.add_format({"reading_order": 1, "align": "center"})
        head_article = book.add_format({"bold": True, "bg_color": "#EEEEEE", "border": 1, "reading_order": 1,
                                        "align": "center"})
        num = book.add_format({"num_format": "#,##0.00;(#,##0.00);0.00"})
        num_bold = book.add_format({"num_format": "#,##0.00;(#,##0.00);0.00", "bold": True})
        pct = book.add_format({"num_format": "0.0000\\%"})
        sheet.set_column(0, 0, 48)
        sheet.set_column(1, 1, 40)
        sheet.set_column(2, 2, 14)
        sheet.set_column(3, 3, 18)

        sheet.write(0, 0, f"{data['title']}: {data['name']}", title)
        sheet.write(1, 0, f"{data['company']} {data['vat']}".strip())
        sheet.write(2, 0, lab["currency"], muted)
        r = 3
        for label, value in data["header"]:
            if value:
                r += 1
                sheet.write(r, 0, label)
                sheet.write(r, 1, value)
        if lab["draft"]:
            r += 1
            sheet.write(r, 0, lab["draft"], bold)

        for section in data["sections"]:
            r += 2
            sheet.write_row(r, 0, [section["title"], lab["reason"], lab["article"], lab["amount"]], head)
            sheet.write(r, 2, section["article"], head_article)
            for row in section["rows"]:
                r += 1
                sheet.write(r, 0, row["name"])
                sheet.write(r, 1, row["reason"])
                sheet.write(r, 2, lab["manual"] if row["manual"] else "", muted)
                sheet.write_number(r, 3, row["amount"], num)
            r += 1
            sheet.write(r, 0, lab["total"], bold)
            sheet.write_number(r, 3, section["total"], num_bold)

        r += 2
        sheet.write_row(r, 0, [lab["computation"], "", lab["article"], lab["amount"]], head)
        for step in data["steps"]:
            r += 1
            sheet.write(r, 0, step["label"], bold if step["bold"] else None)
            sheet.write(r, 2, step["article"], article)
            if step["value"] is None:
                sheet.write(r, 3, step["fmt"])
            elif step["percent"]:
                sheet.write_number(r, 3, step["value"], pct)
            else:
                sheet.write_number(r, 3, step["value"], num_bold if step["bold"] else num)

        if data["owners"]:
            r += 2
            sheet.write(r, 0, lab["ownership"], bold)
            r += 1
            sheet.write_row(r, 0, [lab["owner"], lab["category"], "", lab["share"]], head)
            for owner in data["owners"]:
                r += 1
                sheet.write(r, 0, owner["name"])
                sheet.write(r, 1, owner["category"])
                sheet.write_number(r, 3, owner["share"], pct)

        if data["investments"]:
            r += 2
            sheet.write(r, 0, lab["investments"], bold)
            r += 1
            sheet.write_row(r, 0, [lab["investment"], lab["investment_reason"], lab["kind"], lab["amount"],
                                   lab["zakat_due"]], head)
            sheet.set_column(4, 4, 18)
            for inv in data["investments"]:
                r += 1
                sheet.write(r, 0, inv["name"])
                sheet.write(r, 1, inv["reason"])
                sheet.write(r, 2, inv["kind"])
                sheet.write_number(r, 3, inv["amount"], num)
                if inv["zakat_due"]:
                    sheet.write_number(r, 4, inv["zakat_due"], num)

        r += 2
        sheet.write(r, 0, lab["portal"], muted)
        book.close()
        return output.getvalue()
