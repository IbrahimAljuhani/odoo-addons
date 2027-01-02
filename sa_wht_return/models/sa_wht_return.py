# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from collections import defaultdict
from datetime import date

from dateutil.relativedelta import relativedelta
from markupsafe import Markup, escape

from odoo import SUPERUSER_ID, _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import date_utils, format_date
from odoo.tools.misc import formatLang

from .wht_lines import (
    KIND_SELECTION,
    LINE_SELECTION,
    LINE_DEFAULT_PORTAL,
    LINES,
    PORTAL_LINE,
    PORTAL_SELECTION,
    RATES,
    REMINDER_DAYS,
    parse_tag,
    tag_portal_type,
)


class SaWhtReturn(models.Model):
    _name = "sa.wht.return"
    _description = "Saudi Withholding Tax Return"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_from desc, id desc"
    _check_company_auto = True

    # Not stored: shown in the language of whoever reads it (English "WHT April 2026", Arabic in Arabic).
    name = fields.Char(string="Name", compute="_compute_name", search="_search_name")
    company_id = fields.Many2one(
        "res.company", string="Company", required=True, default=lambda self: self.env.company,
        readonly=True, index=True)
    currency_id = fields.Many2one(related="company_id.currency_id", string="Currency")
    date_from = fields.Date(string="Month", required=True)
    date_to = fields.Date(string="End Date", required=True)
    date_due = fields.Date(
        string="Due Date", compute="_compute_date_due", store=True,
        help="The 10th of the month following the month of the return: filing and payment.")
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed"), ("filed", "Filed")], string="Status",
        default="draft", required=True, readonly=True, tracking=True, copy=False)
    line_ids = fields.One2many("sa.wht.return.line", "return_id", string="Lines", copy=False)
    item_ids = fields.One2many("sa.wht.return.item", "return_id", string="Payments", copy=False)
    computed_at = fields.Datetime(string="Updated from the books on", readonly=True, copy=False)
    user_id = fields.Many2one(
        "res.users", string="Responsible", default=lambda self: self.env.user, tracking=True,
        domain="[('share', '=', False)]",
        help="Receives the reminder to file the return before its due date.")
    filed_date = fields.Date(string="Filing Date", copy=False, tracking=True)
    zatca_reference = fields.Char(string="ZATCA Reference", copy=False, tracking=True)

    total_base = fields.Monetary(string="9. Total amounts paid", compute="_compute_totals", store=True)
    total_tax = fields.Monetary(string="9. Total tax withheld", compute="_compute_totals", store=True)
    gross_tax = fields.Monetary(string="Tax borne by the company", compute="_compute_totals", store=True)
    deducted_tax = fields.Monetary(string="Tax deducted from suppliers", compute="_compute_totals", store=True)

    check_html = fields.Html(string="Checks", compute="_compute_checks", sanitize=False)

    _sql_constraints = [
        ("date_order", "CHECK (date_from <= date_to)", "The start date must be before the end date."),
    ]

    # ------------------------------------------------------------------ computes
    def _month_name(self, month):
        # One literal per month, so each is extracted for translation.
        return (_("January"), _("February"), _("March"), _("April"), _("May"), _("June"), _("July"),
                _("August"), _("September"), _("October"), _("November"), _("December"))[month - 1]

    def _search_name(self, operator, value):
        """The name is not stored: searching "2026" finds the returns of 2026."""
        text = value.strip() if isinstance(value, str) else ""
        if operator in ("ilike", "=ilike", "like", "=like", "=") and text.isdigit() and len(text) == 4:
            year = int(text)
            return [("date_from", ">=", date(year, 1, 1)), ("date_from", "<=", date(year, 12, 31))]
        return [("id", "!=", 0)] if operator not in ("not ilike", "not like", "!=") else [("id", "=", 0)]

    @api.depends("date_from")
    @api.depends_context("lang")
    def _compute_name(self):
        for rec in self:
            if not rec.date_from:
                rec.name = _("New Withholding Tax Return")
            else:
                rec.name = _("WHT %(month)s %(year)s", month=self._month_name(rec.date_from.month),
                             year=rec.date_from.year)

    @api.depends("date_to")
    def _compute_date_due(self):
        for rec in self:
            rec.date_due = rec.date_to and (rec.date_to + relativedelta(days=1)).replace(day=10)

    @api.depends("line_ids.gross_base", "line_ids.gross_tax", "line_ids.deducted_base", "line_ids.deducted_tax")
    def _compute_totals(self):
        for rec in self:
            rec.total_base = sum(rec.line_ids.mapped("base"))
            rec.total_tax = sum(rec.line_ids.mapped("tax"))
            rec.gross_tax = sum(rec.line_ids.mapped("gross_tax"))
            rec.deducted_tax = sum(rec.line_ids.mapped("deducted_tax"))

    # ------------------------------------------------------------------ create / period
    @api.onchange("date_from")
    def _onchange_date_from(self):
        if self.date_from:
            self.date_from = date_utils.start_of(self.date_from, "month")
            self.date_to = date_utils.end_of(self.date_from, "month")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("date_from"):
                start = date_utils.start_of(fields.Date.to_date(vals["date_from"]), "month")
                vals["date_from"] = start
                vals["date_to"] = date_utils.end_of(start, "month")
        records = super().create(vals_list)
        records._refresh_lines()
        return records

    @api.constrains("company_id", "date_from", "date_to")
    def _check_overlap(self):
        for rec in self:
            if self.search_count([
                ("id", "!=", rec.id), ("company_id", "=", rec.company_id.id),
                ("date_from", "<=", rec.date_to), ("date_to", ">=", rec.date_from),
            ]):
                raise ValidationError(_("This company already has a withholding tax return for this month."))

    # ------------------------------------------------------------------ ledger
    def _tags(self, codes=None):
        """The Saudi withholding tags of the given lines (all lines by default)."""
        tags = self.env["account.account.tag"].with_context(active_test=False, lang="en_US").search([
            ("country_id", "=", self.env.ref("base.sa").id), ("applicability", "=", "taxes"),
            ("name", "=like", "_Withholding Tax %"),
        ])
        return tags.filtered(lambda t: (parsed := parse_tag(t.name)) and (not codes or parsed[0] in codes))

    def _payments(self):
        """[(bill, payment entry, date, share)]: every payment of the month on a posted bill with
        withholding. 17.0 books the tax on the bill; ZATCA counts it in the month of payment, so a
        payment counts its share of the bill (as a cash-basis tax would). Offsetting a bill with a
        credit note is not a payment."""
        self.ensure_one()
        tags = self._tags()
        partials = self.env["account.partial.reconcile"].search([
            ("company_id", "=", self.company_id.id),
            ("max_date", ">=", self.date_from), ("max_date", "<=", self.date_to),
        ], order="max_date, id")
        result = []
        for partial in partials:
            for bill_line, other in ((partial.debit_move_id, partial.credit_move_id),
                                     (partial.credit_move_id, partial.debit_move_id)):
                bill = bill_line.move_id
                if (bill.state != "posted" or not bill.is_purchase_document(include_receipts=True)
                        or other.move_id.is_invoice(include_receipts=True)
                        or not bill.line_ids.tax_tag_ids & tags):
                    continue
                total = abs(bill.amount_total_signed)
                if total:
                    result.append((bill, other.move_id, partial.max_date, partial.amount / total))
        return result

    def _wht_items(self, posted=True):
        """Journal items with a withholding tag: of the bills paid this month, or (posted=False) of
        the draft bills dated this month."""
        self.ensure_one()
        AML = self.env["account.move.line"]
        tags = self._tags()
        if not tags:
            return AML
        if posted:
            bills = self.env["account.move"].browse(list({bill.id for bill, *_rest in self._payments()}))
            return bills.line_ids.filtered(lambda line: line.tax_tag_ids & tags)
        return AML.search([
            ("company_id", "=", self.company_id.id), ("parent_state", "=", "draft"),
            ("date", ">=", self.date_from), ("date", "<=", self.date_to), ("tax_tag_ids", "in", tags.ids),
        ])

    def _item_parts(self, line):
        """[(code, "B"/"T", kind, value)] of one journal item, at its full amount."""
        parts = []
        for tag in line.tax_tag_ids.with_context(lang="en_US"):
            parsed = parse_tag(tag.name)
            if parsed:
                code, part, kind = parsed
                parts.append((code, part, kind, line.balance))
        return parts

    @staticmethod
    def _portal_type(line, code):
        """The row of the ZATCA form for a bill item on Odoo line `code`: 17.0 has a tax for every
        type of the form, so its tag says it."""
        for tag in line.tax_tag_ids.with_context(lang="en_US"):
            ptype = tag_portal_type(tag.name)
            if ptype and PORTAL_LINE[ptype] == code:
                return ptype
        return LINE_DEFAULT_PORTAL[code]

    def _refresh_lines(self):
        """Read the lines and the payments annex from the books."""
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only a draft withholding tax return can be updated from the books."))
            tags = rec._tags()
            amounts = defaultdict(float)
            portal = defaultdict(float)
            annex = defaultdict(lambda: {"base": 0.0, "tax": 0.0, "bills": set(), "date": False})
            for bill, payment_move, pay_date, share in rec._payments():
                for line in bill.line_ids.filtered(lambda l: l.tax_tag_ids & tags):
                    for code, part, kind, value in rec._item_parts(line):
                        key = "base" if part == "B" else "tax"
                        ptype = rec._portal_type(line, code)
                        amounts[(code, kind, key)] += value * share
                        portal[(ptype, key)] += value * share
                        entry = annex[(payment_move.id, bill.partner_id.id, code, kind, ptype)]
                        entry[key] += value * share
                        entry["bills"].add(bill.name)
                        # The payment's own date: the month is the reconciliation's (pay_date),
                        # which is later when the bill is booked after it was paid.
                        entry["date"] = payment_move.date or pay_date
            round_ = rec.currency_id.round
            commands = [fields.Command.clear()]
            for seq, code in enumerate(LINES):
                commands.append(fields.Command.create({
                    "sequence": seq, "code": code,
                    "gross_base": round_(amounts[(code, "gross", "base")]),
                    "gross_tax": round_(amounts[(code, "gross", "tax")]),
                    "deducted_base": round_(amounts[(code, "deducted", "base")]),
                    "deducted_tax": round_(amounts[(code, "deducted", "tax")]),
                }))
            Partner = self.env["res.partner"]
            items = [fields.Command.clear()]
            for (move_id, partner_id, code, kind, ptype), vals in annex.items():
                partner = Partner.browse(partner_id)
                items.append(fields.Command.create({
                    "move_id": move_id, "date": vals["date"], "partner_id": partner_id or False,
                    "country_id": partner.country_id.id or False,
                    "documents": ", ".join(sorted(vals["bills"])),
                    "code": code, "kind": kind, "portal_type": ptype,
                    "base": round_(vals["base"]), "tax": round_(vals["tax"]),
                }))
            rec.write({"line_ids": commands, "item_ids": items, "portal_ids": rec._portal_commands(portal),
                       "computed_at": fields.Datetime.now()})

    def _previous_return(self):
        self.ensure_one()
        return self.search([
            ("company_id", "=", self.company_id.id), ("date_to", "<", self.date_from), ("id", "!=", self.id),
        ], order="date_to desc", limit=1)

    # ------------------------------------------------------------------ checks
    @staticmethod
    def _names(records, limit=5):
        names = records[:limit].mapped("display_name")
        return ", ".join(names) + (" ..." if len(records) > limit else "")

    def _wht_taxes(self):
        """The company's withholding taxes, found by the tags of their repartition lines."""
        self.ensure_one()
        tags = self._tags()
        return self.env["account.tax"].with_context(active_test=False).search([
            ("company_id", "=", self.company_id.id),
            ("repartition_line_ids.tag_ids", "in", tags.ids),
        ]) if tags else self.env["account.tax"]

    def _get_checks(self):
        """[message] to read before filing. None of them blocks: the accountant decides."""
        self.ensure_one()
        checks = []
        items = self.item_ids
        residents = items.filtered(lambda i: i.country_id.code == "SA").partner_id
        if residents:
            checks.append(_("Withholding on suppliers in Saudi Arabia: %s. Withholding tax is for payments "
                            "to non-residents.", self._names(residents)))
        no_country = items.filtered(lambda i: i.partner_id and not i.country_id).partner_id
        if no_country:
            checks.append(_("Suppliers without a country: %s. Set it to show they are non-residents.",
                            self._names(no_country)))
        no_partner = items.filtered(lambda i: not i.partner_id)
        if no_partner:
            checks.append(_("Withholding without a supplier on %s. ZATCA asks for the supplier of every payment.",
                            self._names(no_partner.move_id)))
        wrong_rate = self.env["account.move.line"]
        for line in self._wht_items():
            for code, part, _kind, _value in self._item_parts(line):
                if part == "T" and line.tax_line_id and abs(line.tax_line_id.amount) != RATES[code]:
                    wrong_rate |= line
        if wrong_rate:
            checks.append(_("Withholding at a rate other than the line's rate on %s.", self._names(wrong_rate.move_id)))
        drafts = self._wht_items(posted=False).move_id
        if drafts:
            checks.append(_("Draft entries with withholding dated in this month: %s. Post or delete them.",
                            self._names(drafts)))
        gross = self._wht_taxes()
        if gross:
            unpaid = self.env["account.move"].search([
                ("company_id", "=", self.company_id.id), ("move_type", "in", ("in_invoice", "in_refund")),
                ("state", "=", "posted"), ("invoice_date", "<=", self.date_to),
                ("payment_state", "in", ("not_paid", "partial")),
                ("invoice_line_ids.tax_ids", "in", gross.ids),
            ])
            if unpaid:
                checks.append(_("Bills with withholding not fully paid: %s. Their tax counts in the month they "
                                "are paid.", self._names(unpaid)))
        typed = self.env["account.payment"].search([
            ("company_id", "=", self.company_id.id), ("state", "=", "posted"),  # 17.0: a payment is a move
            ("payment_type", "=", "outbound"), ("date", ">=", self.date_from), ("date", "<=", self.date_to),
            ("partner_id.sa_wht_type", "!=", False),
        ])
        missing = typed.partner_id - items.partner_id
        if missing:
            checks.append(_("Payments to suppliers marked for withholding, with no withholding this month: %s.",
                            self._names(missing)))
        # Each side rounds its own rows (Odoo's lines per part, the form per type): up to a halala per row.
        rounding = 0.01 * (len(self.portal_ids.filtered("tax")) + len(self.line_ids.filtered("tax")))
        if abs(self.portal_tax - self.total_tax) > rounding + 0.001:
            checks.append(_("The ZATCA form's total tax (%(form)s) differs from the total of Odoo's withholding tax "
                            "report (%(odoo)s). Update the return, then compare the payments with the journal items.",
                            form=formatLang(self.env, self.portal_tax, currency_obj=self.currency_id),
                            odoo=formatLang(self.env, self.total_tax, currency_obj=self.currency_id)))
        previous = self._previous_return()
        if previous and previous.date_to + relativedelta(days=1) != self.date_from:
            checks.append(_("No return between %(previous)s and this one.", previous=previous.name))
        today = fields.Date.context_today(self)
        if self.state != "filed" and self.date_due and today > self.date_due:
            fine = self._late_fine_on(today)
            if self.currency_id.is_zero(fine):
                checks.append(_("The due date has passed: file the return with ZATCA."))
            else:
                checks.append(_("The due date has passed. ZATCA charges 1%% of the unpaid tax for every 30 days "
                                "of delay: about %s so far.", formatLang(self.env, fine, currency_obj=self.currency_id)))
        return checks

    def _compute_checks(self):
        for rec in self:
            checks = rec._get_checks() if rec.id and rec.state != "filed" else []
            rec.check_html = Markup("<ul class='mb-0'>%s</ul>") % Markup("").join(
                Markup('<li class="text-warning">%s</li>') % escape(msg) for msg in checks) if checks else False

    # ------------------------------------------------------------------ actions
    def action_refresh(self):
        self._refresh_lines()

    def action_review(self):
        for rec in self:
            rec._refresh_lines()
            rec.state = "reviewed"

    def action_draft(self):
        if any(rec.state == "filed" for rec in self):
            raise UserError(_("A filed withholding tax return cannot be reset to draft."))
        self.state = "draft"

    def action_file(self):
        for rec in self:
            if rec.state != "reviewed":
                raise UserError(_("Review the withholding tax return before marking it as filed."))
            rec.write({"state": "filed", "filed_date": rec.filed_date or fields.Date.context_today(rec)})
            rec.activity_feedback(["mail.mail_activity_data_todo"])
            report = self.env.ref("sa_wht_return.action_report_sa_wht_return")
            pdf, _type = self.env["ir.actions.report"]._render_qweb_pdf(report, rec.ids)
            self.env["ir.attachment"].create({
                "name": f"{rec.name}.pdf", "raw": pdf, "res_model": rec._name, "res_id": rec.id,
                "mimetype": "application/pdf",
            })

    def action_export_xlsx(self):
        self.ensure_one()
        return {"type": "ir.actions.act_url", "url": f"/sa_wht_return/xlsx/{self.id}", "target": "self"}

    @api.ondelete(at_uninstall=False)
    def _unlink_except_filed(self):
        if any(rec.state == "filed" for rec in self):
            raise UserError(_("A filed withholding tax return cannot be deleted."))

    def _fmt_amount(self, value):
        self.ensure_one()
        return formatLang(self.env, self.currency_id.round(value or 0.0) or 0.0, digits=2)

    # ------------------------------------------------------------------ reminders
    @api.model
    def _cron_reminders(self):
        """Daily. 1) When a month has ended, create its draft return after the company's last one
        (only companies that already have a return, and only while it can still be filed on
        time). 2) Remind the responsible person of every return not filed, from
        sa_wht_return.reminder_days (default 5) days before the 10th."""
        today = fields.Date.context_today(self)
        for company in self.env["res.company"].search([]):
            last = self.search([("company_id", "=", company.id)], order="date_to desc", limit=1)
            if last and last.date_to < today:
                start = last.date_to + relativedelta(days=1)
                end = date_utils.end_of(start, "month")
                due = (end + relativedelta(days=1)).replace(day=10)
                if end < today <= due:
                    self.with_company(company).create({
                        "company_id": company.id, "date_from": start, "user_id": last._responsible().id,
                    })
        days = int(self.env["ir.config_parameter"].sudo().get_param("sa_wht_return.reminder_days", REMINDER_DAYS))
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
        return _("File and pay %(name)s with ZATCA by %(date)s", name=self.name,
                 date=format_date(self.env, self.date_due))


class SaWhtReturnLine(models.Model):
    _name = "sa.wht.return.line"
    _description = "Saudi Withholding Tax Return Line"
    _order = "sequence, id"

    return_id = fields.Many2one("sa.wht.return", string="Withholding Tax Return", required=True,
                                ondelete="cascade", index=True)
    currency_id = fields.Many2one(related="return_id.currency_id", string="Currency")
    sequence = fields.Integer(string="Sequence")
    code = fields.Selection(LINE_SELECTION, string="Type of payment", required=True, readonly=True)
    rate = fields.Float(string="Rate (%)", compute="_compute_rate", digits=(3, 0))
    gross_base = fields.Monetary(string="Gross: amount paid", readonly=True)
    gross_tax = fields.Monetary(string="Gross: tax", readonly=True)
    deducted_base = fields.Monetary(string="Deducted: amount paid", readonly=True)
    deducted_tax = fields.Monetary(string="Deducted: tax", readonly=True)
    base = fields.Monetary(string="Amount paid", compute="_compute_total", store=True)
    tax = fields.Monetary(string="Tax withheld", compute="_compute_total", store=True)

    @api.depends("code")
    def _compute_rate(self):
        for line in self:
            line.rate = RATES[line.code] if line.code else 0.0

    @api.depends("gross_base", "gross_tax", "deducted_base", "deducted_tax")
    def _compute_total(self):
        for line in self:
            line.base = line.gross_base + line.deducted_base
            line.tax = line.gross_tax + line.deducted_tax

    def action_open_items(self):
        """The bill items behind this line (at their full amount: a partly paid bill counts its share)."""
        self.ensure_one()
        tags = self.return_id._tags([self.code])
        lines = self.return_id._wht_items().filtered(lambda line: line.tax_tag_ids & tags)
        return {
            "type": "ir.actions.act_window",
            "name": _("Line %s", self.code),
            "res_model": "account.move.line",
            "view_mode": "tree,form",
            "domain": [("id", "in", lines.ids)],
            "context": {"create": False},
        }


class SaWhtReturnItem(models.Model):
    _name = "sa.wht.return.item"
    _description = "Saudi Withholding Tax Return Payment"
    _order = "date, id"

    return_id = fields.Many2one("sa.wht.return", string="Withholding Tax Return", required=True,
                                ondelete="cascade", index=True)
    currency_id = fields.Many2one(related="return_id.currency_id", string="Currency")
    date = fields.Date(string="Payment Date", readonly=True)
    move_id = fields.Many2one("account.move", string="Journal Entry", readonly=True)
    documents = fields.Char(string="Bills", readonly=True)
    partner_id = fields.Many2one("res.partner", string="Supplier", readonly=True)
    country_id = fields.Many2one("res.country", string="Country", readonly=True)
    code = fields.Selection(LINE_SELECTION, string="Odoo line", readonly=True)
    portal_type = fields.Selection(PORTAL_SELECTION, string="Type of payment", readonly=True,
                                   help="The row of the ZATCA form this payment is in.")
    kind = fields.Selection(KIND_SELECTION, string="Withholding", readonly=True)
    rate = fields.Float(string="Rate (%)", compute="_compute_rate", digits=(3, 0))
    base = fields.Monetary(string="Amount paid", readonly=True)
    tax = fields.Monetary(string="Tax withheld", readonly=True)

    @api.depends("code")
    def _compute_rate(self):
        for item in self:
            item.rate = RATES[item.code] if item.code else 0.0

    def _guess_portal_type(self):
        """The row of a payment recorded before 1.1.0: the tax of its bills (named in `documents`),
        when they say one type of the line; else the line's first type."""
        self.ensure_one()
        names = [name.strip() for name in (self.documents or "").split(",") if name.strip()]
        bills = self.env["account.move"].search([
            ("company_id", "=", self.return_id.company_id.id), ("name", "in", names),
            ("partner_id", "=", self.partner_id.id),
        ]) if names else self.env["account.move"]
        types = {ptype for tag in bills.line_ids.tax_tag_ids.with_context(lang="en_US")
                 if (ptype := tag_portal_type(tag.name)) and PORTAL_LINE[ptype] == self.code}
        return types.pop() if len(types) == 1 else LINE_DEFAULT_PORTAL.get(self.code)

    def action_open_move(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "account.move", "res_id": self.move_id.id,
                "view_mode": "form"}
