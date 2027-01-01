# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The depreciation schedule of a period: for each category, the cost at the start, the additions, the
disposals and the cost at the end; the same for the accumulated depreciation; then the book value.
It is the property, plant and equipment note of the financial statements. Then the register: each
asset with its cost, accumulated depreciation and book value at the end of the period (on the disposal
day for an asset sold or scrapped in the period).

Figures come from the assets and their posted entries only, in company currency."""
import base64
import io

import xlsxwriter

from odoo import _, api, fields, models
from odoo.exceptions import UserError

ROWS = ("cost_opening", "cost_additions", "cost_disposals", "cost_closing",
        "dep_opening", "dep_before_odoo", "dep_charge", "dep_disposals", "dep_closing",
        "nbv_opening", "nbv_closing")


class IaAssetSchedule(models.TransientModel):
    _name = "ia.asset.schedule"
    _description = "Depreciation Schedule"
    _check_company_auto = True

    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    date_from = fields.Date(string="Start Date", required=True, default=lambda self: self._default_dates()[0])
    date_to = fields.Date(string="End Date", required=True, default=lambda self: self._default_dates()[1])
    category_ids = fields.Many2many(
        "ia.asset.category", string="Categories", check_company=True,
        help="Leave empty for all the categories.")
    xlsx_file = fields.Binary(readonly=True, attachment=False)
    xlsx_name = fields.Char(readonly=True)

    @api.model
    def _default_dates(self):
        return self.env["ia.account.report"]._ia_fiscal_year(self.env.company, fields.Date.context_today(self))

    # ------------------------------------------------------------------ data
    def _ia_asset_movements(self, asset):
        """Movements of one asset in the period, or None when it is outside it."""
        start, end = self.date_from, self.date_to
        if asset.acquisition_date > end or (asset.disposal_date and asset.disposal_date < start):
            return None
        posted = asset.depreciation_move_ids.filtered(lambda m: m.state == "posted")
        before = sum(posted.filtered(lambda m: m.date < start).mapped("ia_asset_depreciation"))
        charge = sum(posted.filtered(lambda m: start <= m.date <= end).mapped("ia_asset_depreciation"))
        opening_in_period = bool(asset.opening_date and asset.opening_date >= start)
        m = dict.fromkeys(ROWS, 0.0)
        acquired_before = asset.acquisition_date < start
        m["cost_opening" if acquired_before else "cost_additions"] = asset.original_value
        m["dep_opening"] = before + (0.0 if opening_in_period else asset.opening_depreciation)
        m["dep_before_odoo"] = asset.opening_depreciation if opening_in_period else 0.0
        m["dep_charge"] = charge
        if asset.disposal_date and asset.disposal_date <= end:
            m["cost_disposals"] = asset.original_value
            m["dep_disposals"] = m["dep_opening"] + m["dep_before_odoo"] + charge
        m["cost_closing"] = m["cost_opening"] + m["cost_additions"] - m["cost_disposals"]
        m["dep_closing"] = m["dep_opening"] + m["dep_before_odoo"] + m["dep_charge"] - m["dep_disposals"]
        m["nbv_opening"] = m["cost_opening"] - m["dep_opening"]
        m["nbv_closing"] = m["cost_closing"] - m["dep_closing"]
        return m

    def _ia_data(self):
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError(_("The start date must be on or before the end date."))
        domain = [("company_id", "=", self.company_id.id), ("state", "!=", "draft")]
        if self.category_ids:
            domain.append(("category_id", "in", self.category_ids.ids))
        assets = self.env["ia.asset"].search(domain, order="category_id, acquisition_date, id")
        currency = self.company_id.currency_id
        Report = self.env["ia.account.report"]
        fmt = lambda value: Report._ia_fmt(value, currency)  # noqa: E731
        columns, register = {}, []
        purposes = dict(self.env["ia.asset"]._fields["purpose"]._description_selection(self.env))
        docs = dict(self.env["ia.asset"]._fields["ownership_doc_type"]._description_selection(self.env))
        for asset in assets:
            m = self._ia_asset_movements(asset)
            if m is None:
                continue
            column = columns.setdefault(asset.category_id, dict.fromkeys(ROWS, 0.0))
            for key in ROWS:
                column[key] += m[key]
            # an asset disposed of in the period shows its values on the disposal day, not zeros
            disposed = bool(m["cost_disposals"])
            cost = m["cost_disposals"] if disposed else m["cost_closing"]
            depreciation = m["dep_disposals"] if disposed else m["dep_closing"]
            register.append({
                "name": asset.name, "reference": asset.reference or "", "category": asset.category_id.name,
                "date": Report._ia_date(asset.acquisition_date),
                "cost": cost, "depreciation": depreciation, "book_value": cost - depreciation,
                "disposal": Report._ia_date(asset.disposal_date) if asset.disposal_date and asset.disposal_date <= self.date_to else "",
                "purpose": purposes.get(asset.purpose, ""),
                "document": " ".join(filter(None, [docs.get(asset.ownership_doc_type, ""), asset.ownership_doc_ref or ""])),
            })
        total = {key: sum(c[key] for c in columns.values()) for key in ROWS}
        cols = [{"name": category.name, "values": values} for category, values in columns.items()]
        cols.append({"name": _("Total"), "values": total, "total": True})
        for col in cols:
            col["fmt"] = {key: fmt(value) for key, value in col["values"].items()}
        for row in register:
            row["fmt"] = {key: fmt(row[key]) for key in ("cost", "depreciation", "book_value")}
        show_before = not currency.is_zero(total["dep_before_odoo"])
        start, end = Report._ia_date(self.date_from), Report._ia_date(self.date_to)
        rows = [
            ("title", _("Cost")),
            ("cost_opening", _("At %s", start)), ("cost_additions", _("Additions")),
            ("cost_disposals", _("Disposals")), ("cost_closing", _("At %s", end)),
            ("title", _("Accumulated Depreciation")),
            ("dep_opening", _("At %s", start)),
        ]
        if show_before:
            rows.append(("dep_before_odoo", _("Depreciation before Odoo")))
        rows += [
            ("dep_charge", _("Charge for the period")), ("dep_disposals", _("Disposals")),
            ("dep_closing", _("At %s", end)),
            ("title", _("Book Value")),
            ("nbv_opening", _("At %s", start)), ("nbv_closing", _("At %s", end)),
        ]
        return {
            "title": _("Depreciation Schedule"),
            "company": self.company_id.name,
            "currency": currency.name,
            "period": _("From %(from)s to %(to)s", **{"from": start, "to": end}),
            "columns": cols,
            "rows": [{"key": key, "label": label, "title": key == "title",
                      "total": key in ("cost_closing", "dep_closing", "nbv_closing")} for key, label in rows],
            "register": register,
            "labels": {
                "movement": _("Movement by Category"), "register": _("Asset Register"), "asset": _("Asset"),
                "reference": _("Reference"), "category": _("Category"), "date": _("Acquisition Date"),
                "cost": _("Cost"), "depreciation": _("Accumulated Depreciation"), "book_value": _("Book Value"),
                "disposal": _("Disposed Of"), "purpose": _("Purpose"), "document": _("Ownership Document"),
                "currency": _("Currency"), "no_data": _("No asset in this period."),
            },
        }

    # ------------------------------------------------------------------ outputs
    def action_print_pdf(self):
        self.ensure_one()
        self._ia_data()  # refuse wrong dates here, not in the PDF
        return self.env.ref("ia_assets.action_report_ia_asset_schedule").report_action(self, config=False)

    def action_export_xlsx(self):
        self.ensure_one()
        data = self._ia_data()
        lang = self.env.user.lang
        rtl = bool(lang) and self.env["res.lang"]._lang_get(lang).direction == "rtl"
        output = io.BytesIO()
        # strings_to_formulas off: asset names are user text, never formulas
        book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False})
        bold = book.add_format({"bold": True})
        head = book.add_format({"bold": True, "bg_color": "#EEEEEE", "border": 1})
        num = book.add_format({"num_format": "#,##0.00;(#,##0.00);-"})
        num_bold = book.add_format({"num_format": "#,##0.00;(#,##0.00);-", "bold": True, "top": 1})
        lab = data["labels"]

        sheet = book.add_worksheet(lab["movement"][:31])
        if rtl:
            sheet.right_to_left()
        sheet.write(0, 0, f"{data['title']} - {data['company']}", bold)
        sheet.write(1, 0, f"{data['period']} - {lab['currency']}: {data['currency']}")
        sheet.set_column(0, 0, 40)
        sheet.set_column(1, len(data["columns"]), 18)
        sheet.write_row(3, 1, [c["name"] for c in data["columns"]], head)
        r = 3
        for row in data["rows"]:
            r += 1
            sheet.write(r, 0, row["label"], bold if row["title"] or row["total"] else None)
            if row["title"]:
                continue
            for c, col in enumerate(data["columns"], 1):
                sheet.write_number(r, c, col["values"][row["key"]], num_bold if row["total"] else num)

        sheet = book.add_worksheet(lab["register"][:31])
        if rtl:
            sheet.right_to_left()
        keys = ("name", "reference", "category", "date", "cost", "depreciation", "book_value", "disposal",
                "purpose", "document")
        titles = (lab["asset"], lab["reference"], lab["category"], lab["date"], lab["cost"], lab["depreciation"],
                  lab["book_value"], lab["disposal"], lab["purpose"], lab["document"])
        sheet.set_column(0, len(keys) - 1, 18)
        sheet.set_column(0, 0, 35)
        sheet.write_row(0, 0, titles, head)
        for r, row in enumerate(data["register"], 1):
            for c, key in enumerate(keys):
                if key in ("cost", "depreciation", "book_value"):
                    sheet.write_number(r, c, row[key], num)
                else:
                    sheet.write(r, c, row[key])
        book.close()
        self.write({
            # a base64 str: Odoo 20 refuses bytes on a Binary field (they could be raw or encoded); 17-19 accept it too
            "xlsx_file": base64.b64encode(output.getvalue()).decode(),
            "xlsx_name": f"{data['title']} {self.date_from} {self.date_to}.xlsx",
        })
        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/ia.asset.schedule/{self.id}/xlsx_file?download=true&filename_field=xlsx_name",
            "target": "self",
        }
