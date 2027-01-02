# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from collections import defaultdict
from datetime import date

from dateutil.relativedelta import relativedelta
from markupsafe import Markup, escape

from odoo import SUPERUSER_ID, _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import date_utils, format_date
from odoo.tools.misc import formatLang

from .boxes import (
    BOX_SELECTION,
    INPUT_BOXES,
    MANUAL_TAGS,
    OVERPAID_YEARS,
    UNUSED_TAGS,
    VAT_BOXES,
    VAT_TAG,
    WITHHOLDING_MARK,
    form_vat,
    tag_formula,
)


class SaVatReturn(models.Model):
    _name = "sa.vat.return"
    _description = "Saudi VAT Return"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_from desc, id desc"
    _check_company_auto = True

    # Not stored: shown in the language of whoever reads it ("VAT April 2026" / «إقرار أبريل 2026»).
    name = fields.Char(string="Name", compute="_compute_name", search="_search_name")
    company_id = fields.Many2one(
        "res.company", string="Company", required=True, default=lambda self: self.env.company,
        readonly=True, index=True)
    currency_id = fields.Many2one(related="company_id.currency_id", string="Currency")
    periodicity = fields.Selection(
        [("monthly", "Monthly"), ("quarterly", "Quarterly")], string="Periodicity", required=True, default="quarterly",
        help="Monthly when the annual taxable supplies exceed SAR 40 million, otherwise quarterly.")
    date_from = fields.Date(string="Start Date", required=True)
    date_to = fields.Date(string="End Date", required=True)
    date_due = fields.Date(
        string="Due Date", compute="_compute_date_due", store=True,
        help="The last day of the month following the period.")
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed"), ("filed", "Filed")], string="Status",
        default="draft", required=True, readonly=True, tracking=True, copy=False)
    line_ids = fields.One2many("sa.vat.return.line", "return_id", string="Boxes", copy=False)
    sale_line_ids = fields.One2many(
        "sa.vat.return.line", "return_id", string="Sales Boxes", domain=[("section", "=", "sale")])
    purchase_line_ids = fields.One2many(
        "sa.vat.return.line", "return_id", string="Purchase Boxes", domain=[("section", "=", "purchase")])
    correction_ids = fields.One2many("sa.vat.return.correction", "return_id", string="Corrections", copy=False)
    carried_forward = fields.Monetary(
        string="VAT credit carried forward",
        help="Box 15: VAT credit carried forward from previous periods. It reduces the VAT due.")
    computed_at = fields.Datetime(string="Updated from the books on", readonly=True, copy=False)
    user_id = fields.Many2one(
        "res.users", string="Responsible", default=lambda self: self.env.user, tracking=True,
        domain="[('share', '=', False)]",
        help="Receives the reminder to file the return before its due date.")
    filed_date = fields.Date(string="Filing Date", copy=False, tracking=True)
    zatca_reference = fields.Char(string="ZATCA Reference", copy=False, tracking=True)

    # Totals, as the form computes them.
    box6_amount = fields.Monetary(string="6. Total sales", compute="_compute_totals", store=True)
    box6_adjustment = fields.Monetary(string="Total sales adjustment", compute="_compute_totals", store=True)
    box6_vat = fields.Monetary(string="Total sales VAT", compute="_compute_totals", store=True)
    box12_amount = fields.Monetary(string="12. Total purchases", compute="_compute_totals", store=True)
    box12_adjustment = fields.Monetary(string="Total purchases adjustment", compute="_compute_totals", store=True)
    box12_vat = fields.Monetary(string="Total purchases VAT", compute="_compute_totals", store=True)
    box13_vat = fields.Monetary(
        string="13. Total VAT due for current period", compute="_compute_totals", store=True)
    box14_vat = fields.Monetary(
        string="14. Corrections from previous period", compute="_compute_totals", store=True)
    box15_vat = fields.Monetary(
        string="15. VAT credit carried forward from previous period(s)",
        compute="_compute_totals", store=True)
    box16_vat = fields.Monetary(string="16. Net VAT due (or claimed)", compute="_compute_totals", store=True)

    # Shown above the corrections (Settings > Saudi VAT Return).
    sa_vat_correction_limit = fields.Float(related="company_id.sa_vat_correction_limit")
    sa_vat_correction_basis = fields.Selection(related="company_id.sa_vat_correction_basis")

    check_html = fields.Html(string="Checks", compute="_compute_checks", sanitize=False)
    has_blocking_check = fields.Boolean(string="Has Blocking Check", compute="_compute_checks")

    _sql_constraints = [
        ("date_order", "CHECK (date_from <= date_to)", "The start date must be before the end date."),
    ]

    # ------------------------------------------------------------------ computes
    def _month_name(self, month):
        # One literal per month, so each is extracted for translation.
        return (_("January"), _("February"), _("March"), _("April"), _("May"), _("June"), _("July"),
                _("August"), _("September"), _("October"), _("November"), _("December"))[month - 1]

    def _search_name(self, operator, value):
        """The name is not stored and follows the reader's language: match the names as this user
        reads them ("2026", "April" or the Arabic month). A company has 4 or 12 returns a year,
        so reading them all is cheap."""
        negative = operator.startswith("not ") or operator == "!="
        exact = operator in ("=", "!=", "in", "not in")
        # 19.0+ pass the values of "in" as a set
        values = [value] if isinstance(value, str) or not hasattr(value, "__iter__") else list(value)
        texts = [str(v).replace("%", "").strip().lower() for v in values if v not in (False, None)]
        texts = [t for t in texts if t]
        ids = [rec.id for rec in self.search([])
               if (rec.name or "").lower() in texts
               or (not exact and any(t in (rec.name or "").lower() for t in texts))]
        return [("id", "not in" if negative else "in", ids)]

    @api.depends("date_from", "date_to")
    @api.depends_context("lang")
    def _compute_name(self):
        for rec in self:
            start, end = rec.date_from, rec.date_to
            if not start or not end:
                rec.name = _("New VAT Return")
            elif (start.year, start.month) == (end.year, end.month):
                rec.name = _("VAT %(month)s %(year)s", month=self._month_name(start.month), year=start.year)
            elif start.year == end.year:
                rec.name = _("VAT %(first)s - %(last)s %(year)s", first=self._month_name(start.month),
                             last=self._month_name(end.month), year=start.year)
            else:
                rec.name = _("VAT %(first)s %(first_year)s - %(last)s %(last_year)s",
                             first=self._month_name(start.month), first_year=start.year,
                             last=self._month_name(end.month), last_year=end.year)

    @api.depends("date_to")
    def _compute_date_due(self):
        for rec in self:
            rec.date_due = rec.date_to and date_utils.end_of(rec.date_to + relativedelta(months=1), "month")

    @api.depends("line_ids.amount", "line_ids.adjustment", "line_ids.vat",
                 "correction_ids.signed_amount", "carried_forward")
    def _compute_totals(self):
        for rec in self:
            sales = rec.line_ids.filtered(lambda line: line.section == "sale")
            purchases = rec.line_ids.filtered(lambda line: line.section == "purchase")
            rec.box6_amount = sum(sales.mapped("amount"))
            rec.box6_adjustment = sum(sales.mapped("adjustment"))
            rec.box6_vat = sum(sales.mapped("vat"))
            rec.box12_amount = sum(purchases.mapped("amount"))
            rec.box12_adjustment = sum(purchases.mapped("adjustment"))
            rec.box12_vat = sum(purchases.mapped("vat"))
            rec.box13_vat = rec.box6_vat - rec.box12_vat
            rec.box14_vat = sum(rec.correction_ids.mapped("signed_amount"))
            rec.box15_vat = rec.carried_forward
            rec.box16_vat = rec.box13_vat + rec.box14_vat - rec.box15_vat

    # ------------------------------------------------------------------ onchange / defaults
    @api.onchange("date_from", "periodicity")
    def _onchange_period(self):
        if self.date_from:
            months = 1 if self.periodicity == "monthly" else 3
            self.date_from = date_utils.start_of(self.date_from, "month")
            self.date_to = date_utils.end_of(self.date_from + relativedelta(months=months - 1), "month")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("date_from") and not vals.get("date_to"):
                start = date_utils.start_of(fields.Date.to_date(vals["date_from"]), "month")
                months = 1 if vals.get("periodicity") == "monthly" else 3
                vals["date_from"] = start
                vals["date_to"] = date_utils.end_of(start + relativedelta(months=months - 1), "month")
        records = super().create(vals_list)
        for rec in records:
            previous = rec._previous_return()
            if (rec.company_id.sa_vat_carry_forward == "auto" and previous and previous.box16_vat < 0
                    and not rec.carried_forward):
                rec.carried_forward = -previous.box16_vat
            rec._refresh_lines()
        return records

    # ------------------------------------------------------------------ constraints
    @api.constrains("line_ids", "sale_line_ids", "purchase_line_ids")
    def _check_adjustment_notes(self):
        for rec in self:
            missing = rec.line_ids.filtered(lambda line: line.adjustment and not line.adjustment_note)
            if missing:
                raise ValidationError(_("Give the reason of the adjustment in box(es): %s.",
                                        ", ".join(missing.sorted("sequence").mapped("box"))))

    def write(self, vals):
        if {"line_ids", "sale_line_ids", "purchase_line_ids"} & set(vals):
            self = self.with_context(sa_vat_return_lines_checked_by_return=True)
        return super().write(vals)

    @api.constrains("company_id", "date_from", "date_to")
    def _check_overlap(self):
        for rec in self:
            overlap = self.search_count([
                ("id", "!=", rec.id), ("company_id", "=", rec.company_id.id),
                ("date_from", "<=", rec.date_to), ("date_to", ">=", rec.date_from),
            ])
            if overlap:
                raise ValidationError(_("Another VAT return of this company already covers part of this period."))

    # ------------------------------------------------------------------ ledger
    def _tags(self, name):
        country = self.env.ref("base.sa")
        return self.env["account.account.tag"]._get_tax_tags(name, country.id)

    def _period_domain(self):
        self.ensure_one()
        return [
            ("company_id", "=", self.company_id.id),
            ("parent_state", "=", "posted"),
            ("date", ">=", self.date_from),
            ("date", "<=", self.date_to),
        ]

    def _tag_balances(self, tag_names):
        """{tag name: signed sum of the period's posted items carrying it}.

        As Odoo's tax report does in 17.0 / 18.0: balance x (-1 for the "-" tag)
        x (-1 when the item has tax_tag_invert).
        """
        self.ensure_one()
        tags = self.env["account.account.tag"]
        by_id = {}
        for name in tag_names:
            found = self._tags(name)
            tags |= found
            for tag in found:
                by_id[tag.id] = name
        result = dict.fromkeys(tag_names, 0.0)
        if not tags:
            return result
        groups = self.env["account.move.line"]._read_group(
            self._period_domain() + [("tax_tag_ids", "in", tags.ids)],
            groupby=["tax_tag_ids", "tax_tag_invert"], aggregates=["balance:sum"])
        for tag, invert, balance in groups:
            if tag.id in by_id:
                result[by_id[tag.id]] += balance * (-1 if tag.tax_negate else 1) * (-1 if invert else 1)
        return result

    def _read_boxes(self):
        """{box: {"amount": base, "ledger_vat": VAT in the books}} of the period, from the tags."""
        self.ensure_one()
        names = [n for base, tax, _sign, _sec in INPUT_BOXES.values() for n in (base, tax) if n]
        balances = self._tag_balances(names)
        return {
            box: {
                "amount": self.currency_id.round(sign * balances[base]),
                "ledger_vat": self.currency_id.round(sign * balances[tax]) if tax else 0.0,
            }
            for box, (base, tax, sign, _section) in INPUT_BOXES.items()
        }

    def _item_value(self, line, tags, sign):
        """A journal item's contribution to its box, as _tag_balances counts it (17.0 / 18.0):
        the box's sign x balance x (-1 for the "-" tag) x (-1 when tax_tag_invert)."""
        tag = (line.tax_tag_ids & tags)[:1]
        return sign * line.balance * (-1 if tag.tax_negate else 1) * (-1 if line.tax_tag_invert else 1)

    def _box_items(self):
        """[(box, section, "base"/"tax", journal item, value)] behind the boxes, in box order."""
        self.ensure_one()
        AML = self.env["account.move.line"]
        rows = []
        for box, (base, tax, sign, section) in INPUT_BOXES.items():
            for kind, name in (("base", base), ("tax", tax)):
                tags = self._tags(name) if name else None
                if not tags:
                    continue
                for line in AML.search(self._period_domain() + [("tax_tag_ids", "in", tags.ids)],
                                       order="date, move_id, id"):
                    rows.append((box, section, kind, line, self._item_value(line, tags, sign)))
        return rows

    def _refresh_lines(self):
        """Read the boxes from the books. Keeps the adjustments already entered."""
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only a draft VAT return can be updated from the books."))
            figures = rec._read_boxes()
            existing = {line.box: line for line in rec.line_ids}
            commands = []
            for seq, (box, (_base, _tax, _sign, section)) in enumerate(INPUT_BOXES.items()):
                vals = figures[box]
                if box in existing:
                    commands.append(fields.Command.update(existing[box].id, vals))
                else:
                    commands.append(fields.Command.create(
                        dict(vals, box=box, section=section, sequence=seq)))
            rec.write({"line_ids": commands, "computed_at": fields.Datetime.now()})

    def _previous_return(self):
        self.ensure_one()
        return self.search([
            ("company_id", "=", self.company_id.id), ("date_to", "<", self.date_from), ("id", "!=", self.id),
        ], order="date_to desc", limit=1)

    # ------------------------------------------------------------------ checks
    def _get_checks(self):
        """[(level, message)] with level "block" or "warning", at the levels the company set
        (Settings > Saudi VAT Return > Check levels); checks set to "off" are left out."""
        self.ensure_one()
        levels = self.company_id._sa_vat_check_levels()
        return [(code if code == "block" else levels.get(code, "warning"), msg)
                for code, msg in self._raw_checks()
                if code == "block" or levels.get(code, "warning") != "off"]

    def _raw_checks(self):
        """[(check code, message)]. The code "block" is a check that always blocks."""
        self.ensure_one()
        checks = []
        if not self.date_from or not self.date_to:
            return checks
        AML = self.env["account.move.line"]
        period = self._period_domain()

        # 1. Draft entries in the period.
        drafts = self.env["account.move"].search_count([
            ("company_id", "=", self.company_id.id), ("state", "=", "draft"),
            ("date", ">=", self.date_from), ("date", "<=", self.date_to)])
        if drafts:
            checks.append(("drafts", _("%s draft journal entries are dated in this period and are not in the return.", drafts)))

        # 2. VAT tags this module does not know (Odoo added or renamed a box): figures would be incomplete.
        known = ({n for base, tax, _s, _sec in INPUT_BOXES.values() for n in (base, tax) if n}
                 | set(MANUAL_TAGS) | set(UNUSED_TAGS))
        used = AML.search(period + [("tax_tag_ids", "!=", False)]).tax_tag_ids
        unknown = sorted({tag_formula(t) for t in used.with_context(lang="en_US")
                          if t.country_id.code == "SA" and VAT_TAG.match(tag_formula(t)) and tag_formula(t) not in known})
        if unknown:
            checks.append(("block", _("Journal items carry VAT tags this module does not know: %s. "
                                       "Update the module before filing.", ", ".join(unknown))))

        # 3. Customs import with only one of its two taxes.
        imports = defaultdict(lambda: [0.0, 0.0])
        base8, tax8 = self._tags(INPUT_BOXES["8"][0]), self._tags(INPUT_BOXES["8"][1])
        for line in AML.search(period + [("tax_tag_ids", "in", (base8 | tax8).ids)]):
            imports[line.move_id][0 if line.tax_tag_ids & base8 else 1] += line.balance
        lonely = [m.name for m, (b, t) in imports.items() if bool(b) != bool(t)]
        if lonely:
            checks.append(("import_pair", _("Imports with a customs base but no customs VAT (or the reverse): %s.",
                                        ", ".join(lonely))))

        # 4. Sales to citizens without a national ID on the customer (needs l10n_sa_edi).
        Partner = self.env["res.partner"]
        if "l10n_sa_edi_additional_identification_number" in Partner._fields:
            citizens = AML.search(period + [("tax_tag_ids", "in", self._tags(INPUT_BOXES["2"][0]).ids)]).move_id.partner_id
            missing = citizens.filtered(lambda p: not p.l10n_sa_edi_additional_identification_number)
            if missing:
                checks.append(("citizen_id", _("Sales to citizens need the customer's national ID on the invoice. "
                                            "Missing for: %s.", ", ".join(missing.mapped("display_name")))))

        # 5. VAT tax lines that are in no box (e.g. the 15% tax for citizens, which must not be charged).
        untagged = AML.search(period + [("tax_line_id", "!=", False), ("tax_tag_ids", "=", False),
                                        ("tax_line_id.country_id.code", "=", "SA"),
                                        ("tax_line_id.amount_type", "!=", "group")])
        untagged = untagged.filtered(lambda line: WITHHOLDING_MARK not in " ".join(
            line.tax_line_id.invoice_repartition_line_ids.tag_ids.with_context(lang="en_US").mapped("name")))
        if untagged:
            checks.append(("untagged_tax", _("Tax lines in no box of the return (total %(amount)s), taxes: %(taxes)s. "
                                        "Citizens' healthcare and education must be invoiced without VAT.",
                                        amount=self.currency_id.format(sum(untagged.mapped("balance"))),
                                        taxes=", ".join(sorted(set(untagged.tax_line_id.mapped("name")))))))

        # 6. Ledger VAT differs from the form's 15%. Compared before the adjustment column: the
        #    adjustments (proportional deduction, prior-period fixes) are not in the books.
        for line in self.line_ids.filtered(lambda line: line.box in VAT_BOXES):
            expected = line.vat_form_unadjusted
            if abs(line.ledger_vat - expected) > 1:
                checks.append(("ledger_vat", _("Box %(box)s: the books hold %(ledger)s of VAT, the form computes %(form)s.",
                                            box=line.box, ledger=self.currency_id.format(line.ledger_vat),
                                            form=self.currency_id.format(expected))))

        # 7. Box 14 rules (article 63): the limit and how it is applied are company settings.
        company = self.company_id
        limit = company.sa_vat_correction_limit
        under = sum(self.correction_ids.filtered(lambda c: c.direction == "under").mapped("amount"))
        over = sum(self.correction_ids.filtered(lambda c: c.direction == "over").mapped("amount"))
        if company.sa_vat_correction_basis == "net":
            under, over = max(under - over, 0.0), max(over - under, 0.0)
        if limit > 0 and under >= limit:
            checks.append(("correction_limit", _(
                "Corrections of underpaid VAT total %(total)s: from %(limit)s ZATCA must be notified "
                "within 20 days and the original return amended.",
                total=self.currency_id.format(under), limit=self.currency_id.format(limit))))
        if limit > 0 and over >= limit:
            checks.append(("correction_limit", _(
                "Corrections of overpaid VAT total %(total)s: from %(limit)s they go in the "
                "adjustment column of the boxes concerned, not in box 14.",
                total=self.currency_id.format(over), limit=self.currency_id.format(limit))))
        for corr in self.correction_ids.filtered(lambda c: c.direction == "over" and c.period_date):
            limit = date(corr.period_date.year + OVERPAID_YEARS, 12, 31)
            if self.date_to > limit:
                checks.append(("overpaid_age", _("Correction %(name)s: overpaid VAT of %(year)s can no longer be corrected "
                                          "(5 years after the end of that year).",
                                          name=corr.name or "", year=corr.period_date.year)))

        # 8. Manual entries tagged for boxes 14/15 (Odoo's way, ambiguous sign). No such tag in 17.0 / 18.0.
        manual_tags = self.env["account.account.tag"].union(*(self._tags(name) for name in MANUAL_TAGS))
        manual = manual_tags and AML.search_count(period + [("tax_tag_ids", "in", manual_tags.ids)])
        if manual:
            checks.append(("manual_14_15", _("%s journal items are tagged 14(T) or 15(T). They are not added to the return: "
                                        "enter corrections in the Corrections tab.", manual)))

        # 9. Gap with the previous return.
        previous = self._previous_return()
        if previous and previous.date_to + relativedelta(days=1) != self.date_from:
            checks.append(("gap", _("There is a gap between the previous return (%s) and this one.", previous.name)))

        # 10. Customer invoices of a period already filed, booked in this one (the tax lock moves
        #     their accounting date forward). For ZATCA they are an error of the filed return.
        #     Vendor bills are left out: input VAT may be deducted in a later period, up to 5 years
        #     after the year of the supply (ZATCA input tax deduction guide, 9.2).
        filed = self.search([("company_id", "=", self.company_id.id), ("state", "=", "filed"),
                             ("date_to", "<", self.date_from)])
        for old in filed:
            late = self.env["account.move"].search([
                ("company_id", "=", self.company_id.id), ("state", "=", "posted"),
                ("move_type", "in", ("out_invoice", "out_refund")),
                ("date", ">=", self.date_from), ("date", "<=", self.date_to),
                ("invoice_date", ">=", old.date_from), ("invoice_date", "<=", old.date_to)])
            if not late:
                continue
            limit = self.company_id.sa_vat_correction_limit
            if limit > 0:
                msg = _("%(count)s customer invoice(s) dated in the filed return %(name)s are booked in this "
                        "period: %(moves)s. For ZATCA they are an error of that return: a correction in box 14 "
                        "(below %(limit)s) or an amendment of the original return.",
                        count=len(late), name=old.name, moves=", ".join(late[:5].mapped("name")),
                        limit=self.currency_id.format(limit))
            else:
                msg = _("%(count)s customer invoice(s) dated in the filed return %(name)s are booked in this "
                        "period: %(moves)s. For ZATCA they are an error of that return: a correction in box 14 "
                        "or an amendment of the original return.",
                        count=len(late), name=old.name, moves=", ".join(late[:5].mapped("name")))
            checks.append(("late_invoices", msg))

        # 11. The books changed after the figures were read (a reviewed return would be filed stale).
        if self.line_ids:
            fresh = self._read_boxes()
            changed = [line.box for line in self.line_ids.sorted("sequence")
                       if abs(fresh[line.box]["amount"] - line.amount) >= 0.01
                       or abs(fresh[line.box]["ledger_vat"] - line.ledger_vat) >= 0.01]
            if changed:
                checks.append(("stale", _(
                    "The books changed after the figures were read, in box(es) %s. "
                    "Update from the books (reset to draft first if the return is reviewed).", ", ".join(changed))))

        checks += self._document_checks()
        return checks

    def _moves_of_box(self, box):
        """Posted documents of the period with an item in the box (base tag)."""
        return self.env["account.move.line"].search(
            self._period_domain() + [("tax_tag_ids", "in", self._tags(INPUT_BOXES[box][0]).ids)]).move_id

    @staticmethod
    def _names(moves, limit=5):
        names = ", ".join(moves[:limit].mapped("name"))
        return names + (" …" if len(moves) > limit else "")

    def _document_checks(self):
        """Checks on the documents behind the boxes (warnings: the return itself is right)."""
        checks = []
        sa = self.env.ref("base.sa")

        # 12. Business customers in box 1 without a VAT number on the tax invoice.
        moves = self._moves_of_box("1").filtered(
            lambda m: m.is_sale_document() and m.commercial_partner_id.is_company
            and not m.commercial_partner_id.vat and m.commercial_partner_id.country_id in (sa, self.env["res.country"]))
        if moves:
            checks.append(("b2b_vat", _("Business customers without a VAT number in box 1: %s. "
                                        "A registered customer's VAT number must be on the tax invoice.",
                                        self._names(moves))))

        # 13. Credit and debit notes without the original invoice.
        notes = self.env["account.move.line"].search(
            self._period_domain() + [("tax_tag_ids", "!=", False),
                                     ("move_id.move_type", "in", ("out_refund", "in_refund"))]).move_id
        notes = notes.filtered(lambda m: not m.reversed_entry_id)
        if notes:
            checks.append(("credit_note_origin", _("Credit notes without their original invoice: %s. "
                                        "A credit note must refer to the invoice it corrects.", self._names(notes))))

        # 14. Exports to a customer in Saudi Arabia (or without a country).
        moves = self._moves_of_box("4").filtered(lambda m: m.commercial_partner_id.country_id in (sa, self.env["res.country"]))
        if moves:
            checks.append(("export_sa", _("Exports (box 4) to a customer in Saudi Arabia or without a country: %s. "
                                        "Zero rate for exports needs proof the goods left the GCC.", self._names(moves))))

        # 15. Reverse charge from a Saudi vendor.
        moves = self._moves_of_box("9").filtered(lambda m: m.commercial_partner_id.country_id == sa)
        if moves:
            checks.append(("rcm_saudi", _("Reverse charge (box 9) on bills of a vendor in Saudi Arabia: %s. "
                                        "The reverse charge is for services from abroad.", self._names(moves))))

        # 16. Government entities (ZATCA guideline on the VAT due date for government contracts,
        #     from 1 November 2021): own field of the form, due on the payment order or payment.
        government = self.env.ref("sa_vat_return.partner_category_government", raise_if_not_found=False)
        if government:
            moves = self._moves_of_box("1").filtered(
                lambda m: government in m.commercial_partner_id.category_id)
            if moves:
                checks.append(("government", _(
                    "Standard rated invoices to government entities in box 1: %s. Under a government procurement "
                    "contract they have their own field in the ZATCA form, and their VAT is due on the payment "
                    "order or the payment, whichever comes first.", self._names(moves))))

        # 17. Invoices not yet cleared or reported to ZATCA (e-invoicing module installed).
        pending = self._einvoices_pending()
        if pending:
            checks.append(("einvoice", _("Invoices not yet cleared or reported to ZATCA (e-invoicing): %s.",
                                        self._names(pending))))
        return checks

    def _einvoices_pending(self):
        """Posted customer invoices of the period that l10n_sa_edi has not sent yet (19: account_edi)."""
        zatca = self.env.ref("l10n_sa_edi.edi_sa_zatca", raise_if_not_found=False)
        if not zatca:
            return self.env["account.move"]
        moves = self.env["account.move"].search([
            ("company_id", "=", self.company_id.id), ("state", "=", "posted"),
            ("move_type", "in", ("out_invoice", "out_refund")),
            ("date", ">=", self.date_from), ("date", "<=", self.date_to)])
        return moves.filtered(lambda m: m.edi_document_ids.filtered(
            lambda d: d.edi_format_id == zatca and d.state == "to_send"))


    @api.depends("line_ids.amount", "line_ids.adjustment", "correction_ids.amount",
                 "correction_ids.direction", "correction_ids.period_date", "date_from", "date_to")
    def _compute_checks(self):
        for rec in self:
            checks = rec._get_checks() if rec.id and rec.state != "filed" else []
            rec.has_blocking_check = any(level == "block" for level, _msg in checks)
            if not checks:
                rec.check_html = False
                continue
            items = Markup("").join(
                Markup('<li class="%s">%s %s</li>') % (
                    "text-danger" if level == "block" else "text-warning",
                    _("Blocking:") if level == "block" else _("Warning:"), escape(msg))
                for level, msg in checks)
            rec.check_html = Markup("<ul class='mb-0'>%s</ul>") % items

    # ------------------------------------------------------------------ actions
    def action_refresh(self):
        self._refresh_lines()

    def action_review(self):
        for rec in self:
            rec._refresh_lines()
            blocking = [msg for level, msg in rec._get_checks() if level == "block"]
            if blocking:
                raise UserError("\n".join(blocking))
            rec.state = "reviewed"

    def action_draft(self):
        if any(rec.state == "filed" for rec in self):
            raise UserError(_("A filed VAT return cannot be reset to draft."))
        self.state = "draft"

    def action_file(self):
        for rec in self:
            if rec.state != "reviewed":
                raise UserError(_("Review the VAT return before marking it as filed."))
            rec.write({"state": "filed", "filed_date": rec.filed_date or fields.Date.context_today(rec)})
            rec.activity_feedback(["mail.mail_activity_data_todo"])
            report = self.env.ref("sa_vat_return.action_report_sa_vat_return")
            pdf, _type = self.env["ir.actions.report"]._render_qweb_pdf(report, rec.ids)
            self.env["ir.attachment"].create({
                "name": f"{rec.name}.pdf", "raw": pdf, "res_model": rec._name, "res_id": rec.id,
                "mimetype": "application/pdf",
            })

    def action_lock_period(self):
        """Set the tax lock date to the end of the period (never moves it backwards)."""
        self.ensure_one()
        if self.state != "filed":
            raise UserError(_("Only the period of a filed VAT return can be locked."))
        # Locking is an accounting manager's decision, but only Settings administrators may write
        # the company: check the group, then write with sudo, as Odoo's own lock date wizard does.
        if not self.env.user.has_group("account.group_account_manager"):
            raise AccessError(_("Only accounting managers can lock the taxes of a period."))
        company = self.company_id
        if company.tax_lock_date and company.tax_lock_date >= self.date_to:
            raise UserError(_("Taxes are already locked up to %s.", company.tax_lock_date))
        company.sudo().write({"tax_lock_date": self.date_to})
        # A log note: it sends no email, so it also works for a user without an email address.
        self._message_log(body=_("Tax lock date set to %s.", self.date_to))

    def _fmt_amount(self, value):
        """An amount of the PDF, negative as the company chose: -1,200.00 or (1,200.00)."""
        self.ensure_one()
        value = self.currency_id.round(value or 0.0) or 0.0  # never "-0.00"
        if value < 0 and self.company_id.sa_vat_negative_style == "parentheses":
            return "(%s)" % formatLang(self.env, -value, digits=2)
        return formatLang(self.env, value, digits=2)

    def _box14_label(self):
        """Label of box 14 in the PDF: the form's text with the company's correction limit."""
        self.ensure_one()
        limit = self.company_id.sa_vat_correction_limit
        if limit <= 0:
            return _("14. Corrections from previous period")
        amount = formatLang(self.env, limit, digits=0 if limit == int(limit) else 2)
        return _("14. Corrections from previous period (between SAR ±%s)", amount)

    def action_export_xlsx(self):
        self.ensure_one()
        return {"type": "ir.actions.act_url", "url": f"/sa_vat_return/xlsx/{self.id}", "target": "self"}

    @api.ondelete(at_uninstall=False)
    def _unlink_except_filed(self):
        if any(rec.state == "filed" for rec in self):
            raise UserError(_("A filed VAT return cannot be deleted."))

    # ------------------------------------------------------------------ reminders
    @api.model
    def _cron_reminders(self):
        """Daily. 1) When a period has ended, create the next draft return after the company's
        last one (only companies that already have a return, and only while that return can still
        be filed on time: no back-dated returns after a gap). 2) Remind the responsible person
        of every return not filed, REMINDER_DAYS before its due date (system parameter
        sa_vat_return.reminder_days, default 10)."""
        today = fields.Date.context_today(self)
        for company in self.env["res.company"].search([]):
            last = self.search([("company_id", "=", company.id)], order="date_to desc", limit=1)
            if last and last.date_to < today:
                start = last.date_to + relativedelta(days=1)
                months = 1 if last.periodicity == "monthly" else 3
                end = date_utils.end_of(start + relativedelta(months=months - 1), "month")
                due = date_utils.end_of(end + relativedelta(months=1), "month")
                if end < today <= due:
                    self.with_company(company).create({
                        "company_id": company.id, "periodicity": last.periodicity, "date_from": start,
                        "date_to": end, "user_id": last._responsible().id,
                    })
        days = int(self.env["ir.config_parameter"].sudo().get_param("sa_vat_return.reminder_days", 10))
        todo = self.env.ref("mail.mail_activity_data_todo")
        for rec in self.search([("state", "!=", "filed"), ("date_due", "<=", today + relativedelta(days=days))]):
            user = rec._responsible() if rec._responsible().active else self.env["res.users"]
            if not user or rec.activity_ids.filtered(lambda a: a.activity_type_id == todo):
                continue
            rec.activity_schedule(
                "mail.mail_activity_data_todo", date_deadline=rec.date_due, user_id=user.id,
                summary=rec.with_context(lang=user.lang)._reminder_summary())

    def _responsible(self):
        """The person to remind: the responsible, else whoever created the return (never OdooBot)."""
        self.ensure_one()
        user = self.user_id or self.create_uid
        return user if user and user.id != SUPERUSER_ID and not user.share else self.env["res.users"]

    def _reminder_summary(self):
        return _("File %(name)s with ZATCA by %(date)s", name=self.name, date=format_date(self.env, self.date_due))


class SaVatReturnLine(models.Model):
    _name = "sa.vat.return.line"
    _description = "Saudi VAT Return Box"
    _order = "sequence, id"

    return_id = fields.Many2one("sa.vat.return", string="VAT Return", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="return_id.company_id", string="Company")
    currency_id = fields.Many2one(related="return_id.currency_id", string="Currency")
    state = fields.Selection(related="return_id.state", string="Status")
    sequence = fields.Integer(string="Sequence")
    box = fields.Selection(BOX_SELECTION, string="Box", required=True, readonly=True)
    section = fields.Selection([("sale", "Sales"), ("purchase", "Purchases")], string="Section", required=True, readonly=True)
    amount = fields.Monetary(string="Amount", readonly=True)
    adjustment = fields.Monetary(string="Adjustment")
    adjustment_note = fields.Char(string="Adjustment Reason")
    vat = fields.Monetary(string="VAT Amount", compute="_compute_vat", store=True)
    vat_form_unadjusted = fields.Monetary(string="VAT before adjustment", compute="_compute_vat", store=True)
    ledger_vat = fields.Monetary(string="VAT in the books", readonly=True)
    has_vat = fields.Boolean(string="Has VAT Column", compute="_compute_vat", store=True)

    @api.depends("box", "amount", "adjustment")
    def _compute_vat(self):
        for line in self:
            line.has_vat = line.box in VAT_BOXES
            line.vat = line.currency_id.round(form_vat(line.box, line.amount, line.adjustment))
            line.vat_form_unadjusted = line.currency_id.round(form_vat(line.box, line.amount, 0.0))

    @api.constrains("adjustment", "adjustment_note")
    def _check_adjustment(self):
        # Saving the form writes the lines through the return; the return then names every
        # box at once (_check_adjustment_notes). This catches a line written on its own.
        if not self.env.context.get("sa_vat_return_lines_checked_by_return"):
            self.return_id._check_adjustment_notes()

    def write(self, vals):
        if "adjustment" in vals or "adjustment_note" in vals:
            if any(line.state != "draft" for line in self):
                raise UserError(_("Adjustments can only be changed on a draft VAT return."))
        return super().write(vals)

    def action_open_items(self):
        """The journal items behind this box."""
        self.ensure_one()
        base, tax, _sign, _section = INPUT_BOXES[self.box]
        tags = self.return_id._tags(base)
        if tax:
            tags |= self.return_id._tags(tax)
        return {
            "type": "ir.actions.act_window",
            "name": _("Box %s", self.box),
            "res_model": "account.move.line",
            "view_mode": "tree,form",
            "domain": self.return_id._period_domain() + [("tax_tag_ids", "in", tags.ids)],
            "context": {"search_default_group_by_move": 0, "create": False},
        }


class SaVatReturnCorrection(models.Model):
    _name = "sa.vat.return.correction"
    _description = "Saudi VAT Return Correction (box 14)"

    return_id = fields.Many2one("sa.vat.return", string="VAT Return", required=True, ondelete="cascade", index=True)
    currency_id = fields.Many2one(related="return_id.currency_id", string="Currency")
    name = fields.Char(string="Reason", required=True)
    period_date = fields.Date(
        string="Period of the error", required=True,
        help="Any date in the tax period where the error was made.")
    direction = fields.Selection(
        [("under", "VAT underpaid (adds to the VAT due)"), ("over", "VAT overpaid (reduces the VAT due)")],
        string="Direction", required=True)
    amount = fields.Monetary(string="VAT difference", required=True)
    signed_amount = fields.Monetary(string="In box 14", compute="_compute_signed_amount", store=True)

    _sql_constraints = [
        ("amount_positive", "CHECK (amount > 0)", "The VAT difference must be positive; choose the direction."),
    ]

    @api.depends("direction", "amount")
    def _compute_signed_amount(self):
        for corr in self:
            corr.signed_amount = corr.amount if corr.direction == "under" else -corr.amount

    @api.constrains("period_date")
    def _check_period(self):
        for corr in self:
            if corr.period_date and corr.period_date >= corr.return_id.date_from:
                raise ValidationError(_("A correction concerns an earlier period than the return."))

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if any(rec.return_id.state != "draft" for rec in records):
            raise UserError(_("Corrections can only be changed on a draft VAT return."))
        return records

    def write(self, vals):
        if any(rec.return_id.state != "draft" for rec in self):
            raise UserError(_("Corrections can only be changed on a draft VAT return."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_not_draft(self):
        if any(rec.return_id.state != "draft" for rec in self):
            raise UserError(_("Corrections can only be changed on a draft VAT return."))
