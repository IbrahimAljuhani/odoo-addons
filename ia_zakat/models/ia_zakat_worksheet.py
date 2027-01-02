# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The worksheet of a zakat return as one document (PDF and Excel): the lines in the order of the return, then
the computation step by step with its article, the ownership and the investments.

One dictionary feeds both files, so the PDF and the Excel always show the same figures. Labels are the field
labels and selection values of the models, already translated, in the language of the reader.
"""
from odoo import _, models
from odoo.tools import format_date, format_datetime

from .ia_zakat_return import SECTIONS

# the article next to each section and step of the computation (Implementing Regulation for Zakat Collection, 1445H)
SECTION_ARTICLES = {
    "equity": "23/1, 24, 30",
    "liability": "23/2, 25, 29",
    "deduction": "26",
    "kept": "25/2",
    "current": "25/3",
    "adjustment": "",
}
# (field, article, shown only when the field is not zero)
STEPS = [
    ("equity_total", "23/1", False),
    ("liability_total", "23/2", False),
    ("ncl_excluded", "25/2", True),
    ("cl_added", "25/3", True),
    ("liability_added", "25/4", False),
    ("deduction_total", "26", False),
    ("adjustment_total", "", False),
    ("base_calculated", "", False),
    ("book_profit", "", False),
    ("adjusted_profit", "", False),
    ("assets_not_deducted", "27", False),
    ("base_minimum", "27", False),
    ("base_maximum", "28", False),
    ("zakat_base", "", False),
    ("zakat_share", "13/4", False),
    ("zakat_base_share", "13/4", False),
    ("income_tax_share", "6/1", True),
    ("rate_percent", "15/2", False),
    ("investment_deducted", "43-47", True),
    ("zakat_base_amount", "", False),
    ("investment_zakat", "44/3, 47, 77", True),
    ("zakat_amount", "", False),
    ("zakat_charged", "", False),
    ("provision_difference", "", False),
]
BOLD_STEPS = {"base_calculated", "zakat_base", "zakat_amount"}
PERCENT_STEPS = {"zakat_share", "income_tax_share", "rate_percent"}


class IaZakatReturn(models.Model):
    _inherit = "ia.zakat.return"

    def action_print_worksheet(self):
        self.ensure_one()
        return self.env.ref("ia_zakat.action_report_ia_zakat_worksheet").report_action(self)

    def action_export_worksheet(self):
        self.ensure_one()
        return {"type": "ir.actions.act_url", "url": "/ia_zakat/worksheet/%s/xlsx" % self.id, "target": "download"}

    def _worksheet_data(self):
        """Everything the worksheet prints, with the figures as numbers and as text."""
        self.ensure_one()
        desc = self.fields_get(attributes=["string", "selection"])
        line_desc = self.env["ia.zakat.line"].fields_get(["section"], ["selection"])
        inv_desc = self.env["ia.zakat.investment"].fields_get(["name", "kind", "amount", "reason", "zakat_due"],
                                                              ["string", "selection"])
        owner_desc = self.env["ia.zakat.owner"].fields_get(["name", "category", "share"], ["string", "selection"])
        section_names = dict(line_desc["section"]["selection"])

        def money(value):
            return self._zakat_money(value)

        def percent(value):
            return "%.4f%%" % value

        sections = []
        for key, _label in SECTIONS:
            lines = self.line_ids.filtered(lambda line, key=key: line.section == key).sorted("sequence")
            if key == "current" and not lines:
                continue
            rows = [{"name": line.name, "reason": line.reason or "", "manual": line.is_manual,
                     "amount": line.amount, "fmt": money(line.amount)} for line in lines]
            total = sum(lines.mapped("amount"))
            sections.append({"key": key, "title": section_names[key], "article": SECTION_ARTICLES[key],
                             "rows": rows, "total": total, "total_fmt": money(total)})

        steps = []
        for name, article, only_if_set in STEPS:
            value = self[name]
            if only_if_set and not value:
                continue
            if name == "zakat_base_amount" and not self.investment_zakat:
                continue
            if name in ("zakat_share", "zakat_base_share") and self.zakat_share == 100:
                continue
            steps.append({"key": name, "label": desc[name]["string"], "article": article, "value": value,
                          "percent": name in PERCENT_STEPS, "bold": name in BOLD_STEPS,
                          "fmt": percent(value) if name in PERCENT_STEPS else money(value)})
            if name == "base_maximum":
                steps.append({"key": "base_rule", "label": desc["base_rule"]["string"], "article": "",
                              "value": None, "percent": False, "bold": False,
                              "fmt": dict(desc["base_rule"]["selection"]).get(self.base_rule, "")})

        kinds = dict(inv_desc["kind"]["selection"])
        reasons = dict(inv_desc["reason"]["selection"])
        investments = [{"name": inv.name, "kind": kinds.get(inv.kind, ""), "amount": inv.amount,
                        "amount_fmt": money(inv.amount), "reason": reasons.get(inv.reason, ""),
                        "zakat_due": inv.zakat_due, "zakat_due_fmt": money(inv.zakat_due) if inv.zakat_due else ""}
                       for inv in self.investment_ids.sorted("sequence")]
        categories = dict(owner_desc["category"]["selection"])
        owners = [{"name": owner.name, "category": categories.get(owner.category, ""), "share": owner.share,
                   "share_fmt": percent(owner.share)} for owner in self.owner_ids.sorted("sequence")]
        states = dict(desc["state"]["selection"])
        return {
            "title": _("Zakat worksheet"),
            "name": self.name,
            "company": self.company_id.name,
            "vat": self.company_id.vat or "",
            "currency": self.currency_id.name,
            "header": [
                (desc["date_from"]["string"], self._worksheet_date(self.date_from)),
                (desc["date_to"]["string"], self._worksheet_date(self.date_to)),
                (desc["date_due"]["string"], self._worksheet_date(self.date_due)),
                (desc["state"]["string"], states.get(self.state, "")),
                (desc["computed_at"]["string"], self._worksheet_datetime(self.computed_at)),
                (desc["computed_by_id"]["string"], self.computed_by_id.name or ""),
                (desc["reviewed_by_id"]["string"], self.reviewed_by_id.name or ""),
                (desc["zatca_reference"]["string"], self.zatca_reference or ""),
            ],
            "sections": sections,
            "steps": steps,
            "owners": owners,
            "investments": investments,
            "labels": {
                "reason": _("Reason"), "amount": _("Amount"),
                "article": _("Article"), "total": _("Total"), "computation": _("Computation"),
                "manual": _("Added by hand"),
                "ownership": desc["owner_ids"]["string"], "investments": desc["investment_ids"]["string"],
                "owner": owner_desc["name"]["string"], "category": owner_desc["category"]["string"],
                "share": owner_desc["share"]["string"],
                "investment": inv_desc["name"]["string"], "kind": inv_desc["kind"]["string"],
                "investment_reason": inv_desc["reason"]["string"], "zakat_due": inv_desc["zakat_due"]["string"],
                "currency": _("Amounts in %s", self.currency_id.name),
                "draft": _("Draft: not reviewed yet.") if self.state == "draft" else "",
                "portal": _("This worksheet is not a return: enter its figures in the ZATCA portal yourself. "
                            "Articles are those of the Implementing Regulation for Zakat Collection (1445H)."),
            },
        }

    def _worksheet_date(self, value):
        return format_date(self.env, value) if value else ""

    def _worksheet_datetime(self, value):
        return format_datetime(self.env, value, dt_format="short") if value else ""
