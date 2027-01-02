# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The zakat return of a taxpayer keeping accounts (Implementing Regulation for Zakat Collection, 1445H).

The books give the amounts through the financial statements of ia_financial_statements (their account
mapping decides which account is equity, a non-current liability, a fixed asset...), the accountant adds
what the books cannot show (a partners' loan, spare parts not for sale, a disallowed cost) as manual lines
with a reason, and `zakat_compute` turns the totals into the base and the zakat, step by step.
"""
from dateutil.relativedelta import relativedelta
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import format_amount

from .zakat_compute import HIJRI_DAYS, compute_zakat

DUE_DAYS = 120  # art. 102: the return and the payment within 120 days after the end of the year

SECTIONS = [
    ("equity", "Equity and its equivalents"),
    ("liability", "Non-current liabilities"),
    ("deduction", "Non-current assets deducted"),
    ("kept", "Non-current assets not deducted"),
    ("current", "Current assets deducted"),
    ("adjustment", "Adjustments to the net profit"),
]
# the statement lines read for each section (ia_financial_statements codes)
BOOK_LINES = {
    "equity": ("Capital", "RetainedEarningsAccumulatedLosses", "StatutoryReserve", "OtherComponentsOfEquity",
               "NonControllingInterests"),
    "liability": ("DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueNonCurrent",
                  "ProvisionsForEmployeeBenefitsNonCurrent", "DeferredTaxLiabilities", "OtherNonCurrentLiabilities"),
    "deduction": ("PropertyPlantAndEquipment", "IntangibleAssetsOtherThanGoodwill"),
    "kept": ("InvestmentAccountedForUsingEquityMethod", "NonCurrentReceivables", "OtherNonCurrentAssets"),
}
PL_LINES = {"adjustment": ("ZakatExpenses", "IncomeTaxExpenses")}
INVESTMENT_PROPERTY = "InvestmentProperties"
EQUITY_INVESTMENTS = "InvestmentAccountedForUsingEquityMethod"

COMPUTED_FIELDS = (
    "equity_total", "liability_total", "ncl_excluded", "cl_added", "liability_added", "deduction_total",
    "adjustment_total", "adjusted_profit", "base_calculated", "assets_not_deducted", "base_minimum",
    "base_maximum", "zakat_base", "rate_percent", "zakat_share", "income_tax_share", "zakat_base_share",
    "zakat_amount", "provision_difference", "investment_deducted", "zakat_base_amount", "investment_zakat",
)

# set only by the buttons of the return, which write them with sudo(): the state, who computed and reviewed, and
# the totals read from the books, which the review reads again. Not a context key: an RPC caller sends any context
# (the security review of phase 3 moved a return to reviewed with {"ia_zakat_action": True}, 2027-01-02)
ACTION_FIELDS = {
    "state", "computed_at", "computed_by_id", "reviewed_by_id", "book_profit", "current_assets",
    "current_liabilities", "total_assets", "zakat_charged", "check_account_ids", "provision_move_id",
}
# computed by the ORM, which does not go through write(): a value written by RPC would stay until a dependency
# changes (odoo/orm/models.py write: a readonly compute without inverse is written like any field)
# ("name" is not here: update_field_translations assigns it, which is a write; a name carries no figure)
STORED_COMPUTED = set(COMPUTED_FIELDS) | {"base_rule", "date_due"}
# change the zakat of the return: only while it is a draft
DRAFT_FIELDS = {"company_id", "date_from", "date_to", "hijri_year", "deduct_investment_property"}
# the filing data: after the review, by an accounting manager
FILING_FIELDS = {"zatca_reference", "filed_date"}

RULES = [
    ("calculated", "Calculated base"),
    ("minimum", "Minimum limit (art. 27)"),
    ("maximum", "Maximum limit (art. 28)"),
    ("none", "No base (art. 27/3)"),
]


class IaZakatReturn(models.Model):
    _name = "ia.zakat.return"
    _description = "Zakat Return"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_to desc, id desc"
    _check_company_auto = True

    # translated: the name is stored in every installed language, not in the language of whoever created the
    # return (manual check on zk20, 2027-01-02: "Zakat 2026" in the Arabic screen)
    name = fields.Char(compute="_compute_name", store=True, translate=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company, index=True)
    currency_id = fields.Many2one(related="company_id.currency_id")
    date_from = fields.Date(string="Start of the zakat year", required=True, tracking=True,
                            default=lambda self: self._default_dates()[0])
    date_to = fields.Date(string="End of the zakat year", required=True, tracking=True,
                          default=lambda self: self._default_dates()[1])
    hijri_year = fields.Boolean(
        string="Hijri year", tracking=True,
        help="The books follow a Hijri year: the rate is 2.5%. Otherwise the rate is 2.5% of the actual days "
             "of the year divided by 354 (art. 15/2).")
    date_due = fields.Date(string="Due Date", compute="_compute_date_due", store=True,
                           help="120 days after the end of the zakat year (art. 102).")
    state = fields.Selection([("draft", "Draft"), ("reviewed", "Reviewed"), ("filed", "Filed")],
                             default="draft", required=True, tracking=True, copy=False)
    deduct_investment_property = fields.Boolean(
        string="Deduct investment properties", default=True,
        help="Investment properties held to earn rent, not for sale, are deducted like fixed assets. Untick when "
             "they are held for sale: they then stay in the base.")
    line_ids = fields.One2many("ia.zakat.line", "return_id", string="Worksheet", copy=False)
    investment_ids = fields.One2many("ia.zakat.investment", "return_id", string="Investments", copy=True)
    owner_ids = fields.One2many("ia.zakat.owner", "return_id", string="Ownership at the end of the year", copy=True,
                                help="The partners and shareholders at the end of the zakat year, whatever the shares "
                                     "were during it (art. 13/4). Empty: the company is wholly Saudi.")
    equity_line_ids = fields.One2many("ia.zakat.line", "return_id", domain=[("section", "=", "equity")])
    liability_line_ids = fields.One2many("ia.zakat.line", "return_id", domain=[("section", "=", "liability")])
    deduction_line_ids = fields.One2many("ia.zakat.line", "return_id", domain=[("section", "=", "deduction")])
    kept_line_ids = fields.One2many("ia.zakat.line", "return_id", domain=[("section", "=", "kept")])
    current_line_ids = fields.One2many("ia.zakat.line", "return_id", domain=[("section", "=", "current")])
    adjustment_line_ids = fields.One2many("ia.zakat.line", "return_id", domain=[("section", "=", "adjustment")])

    # totals read from the books (not lines of the worksheet)
    book_profit = fields.Monetary(string="Net profit per the books", readonly=True, copy=False)
    current_assets = fields.Monetary(string="Total current assets", readonly=True, copy=False)
    current_liabilities = fields.Monetary(string="Total current liabilities", readonly=True, copy=False)
    total_assets = fields.Monetary(string="Total assets", readonly=True, copy=False)
    zakat_charged = fields.Monetary(string="Zakat charged in the books", readonly=True, copy=False,
                                    help="Zakat expense of the year already posted.")
    check_account_ids = fields.Many2many("account.account", string="Accounts to confirm", readonly=True, copy=False)
    computed_at = fields.Datetime(string="Computed on", readonly=True, copy=False)
    computed_by_id = fields.Many2one("res.users", string="Computed by", readonly=True, copy=False)
    reviewed_by_id = fields.Many2one("res.users", string="Reviewed by", readonly=True, copy=False)
    filed_date = fields.Date(string="Filing date", tracking=True, copy=False)
    zatca_reference = fields.Char(string="Return number", tracking=True, copy=False,
                                  help="The number the ZATCA portal gave the filed return.")

    # the computation (zakat_compute)
    equity_total = fields.Monetary(string="Equity and its equivalents", compute="_compute_zakat", store=True)
    liability_total = fields.Monetary(string="Non-current liabilities", compute="_compute_zakat", store=True)
    ncl_excluded = fields.Monetary(string="Excluded for assets not deducted", compute="_compute_zakat", store=True,
                                   help="Share of the non-current liabilities financing non-current assets that "
                                        "stay in the base (art. 25/2).")
    cl_added = fields.Monetary(string="Current liabilities added", compute="_compute_zakat", store=True,
                               help="Share of the current liabilities financing current assets deducted "
                                    "(art. 25/3).")
    liability_added = fields.Monetary(string="Liabilities added", compute="_compute_zakat", store=True,
                                      help="At most the assets deducted (art. 25/4).")
    deduction_total = fields.Monetary(string="Total deductions", compute="_compute_zakat", store=True)
    adjustment_total = fields.Monetary(string="Adjustments", compute="_compute_zakat", store=True)
    adjusted_profit = fields.Monetary(string="Adjusted net profit", compute="_compute_zakat", store=True)
    base_calculated = fields.Monetary(string="Calculated base", compute="_compute_zakat", store=True)
    assets_not_deducted = fields.Monetary(string="Assets not deducted", compute="_compute_zakat", store=True)
    base_minimum = fields.Monetary(string="Minimum limit", compute="_compute_zakat", store=True,
                                   help="When the base is below the adjusted net profit: the lower of the assets "
                                        "not deducted plus the adjustments, and the adjusted net profit (art. 27).")
    base_maximum = fields.Monetary(string="Maximum limit", compute="_compute_zakat", store=True,
                                   help="Equity and its equivalents plus the adjustments (art. 28).")
    base_rule = fields.Selection(RULES, string="Base taken", compute="_compute_zakat", store=True)
    zakat_base = fields.Monetary(string="Zakat base", compute="_compute_zakat", store=True)
    rate_percent = fields.Float(string="Zakat rate (%)", digits=(16, 4), compute="_compute_zakat", store=True,
                                help="Shown to four decimals; the zakat uses the exact rate.")
    zakat_share = fields.Float(string="Share subject to zakat (%)", digits=(16, 4), compute="_compute_zakat",
                               store=True, help="Saudi and GCC partners and shareholders at the end of the year; 100 "
                                                "when the ownership is empty.")
    income_tax_share = fields.Float(string="Share subject to income tax (%)", digits=(16, 4),
                                    compute="_compute_zakat", store=True,
                                    help="This share pays income tax in its own return, not zakat (art. 6/1).")
    zakat_base_share = fields.Monetary(string="Base of the share", compute="_compute_zakat", store=True,
                                       help="The zakat base times the share subject to zakat: the share applies "
                                            "after both limits.")
    investment_deducted = fields.Monetary(string="Investments deducted", compute="_compute_zakat", store=True,
                                          help="Moved from the assets not deducted to the deducted ones (art. 43-47).")
    zakat_base_amount = fields.Monetary(string="Zakat of the base", compute="_compute_zakat", store=True)
    investment_zakat = fields.Monetary(
        string="Zakat of the investments", compute="_compute_zakat", store=True,
        help="The zakat the company pays for the investments it deducts, added after the limits of the base "
             "(art. 44/3, 47, 77). With mixed ownership it follows the share subject to zakat, like the base.")
    zakat_amount = fields.Monetary(string="Zakat due", compute="_compute_zakat", store=True, tracking=True)
    provision_difference = fields.Monetary(string="Provision to record", compute="_compute_zakat", store=True,
                                           help="Zakat due less the zakat already charged in the books.")

    journal_id = fields.Many2one("account.journal", string="Journal", check_company=True,
                                 domain="[('type', '=', 'general')]", default=lambda self: self._default_journal())
    expense_account_id = fields.Many2one("account.account", string="Zakat expense account", check_company=True)
    payable_account_id = fields.Many2one("account.account", string="Zakat provision account", check_company=True)
    provision_move_id = fields.Many2one("account.move", string="Provision entry", readonly=True, copy=False,
                                        check_company=True)
    warning_html = fields.Html(compute="_compute_warning_html", sanitize=False)

    # ------------------------------------------------------------------ defaults and names
    @api.model
    def _default_dates(self):
        """The last complete fiscal year of the company."""
        company = self.env.company
        today = fields.Date.context_today(self)
        report = self.env["ia.financial.statement"].with_company(company)
        current = report._ia_fiscal_year(company, today)
        return report._ia_fiscal_year(company, current[0] - relativedelta(days=1))

    @api.model
    def _default_journal(self):
        company = self.env.company
        journal = self.env["account.chart.template"].with_company(company).ref("zakat", raise_if_not_found=False)
        if journal and journal._name == "account.journal":
            return journal
        return self.env["account.journal"].search([
            *self.env["account.journal"]._check_company_domain(company), ("type", "=", "general")], limit=1)

    @api.depends("date_from", "date_to")
    def _compute_name(self):
        for rec in self:
            rec.name = rec._zakat_name()

    def _zakat_name(self):
        """The name of the return in the language of the environment."""
        if not self.date_to:
            return self.env._("Zakat return")
        if self.date_from and self.date_from.year == self.date_to.year:
            return self.env._("Zakat %(year)s", year=self.date_to.year)
        return self.env._("Zakat %(start)s - %(end)s", start=self.date_from, end=self.date_to)

    def _zakat_langs(self):
        return [code for code, _name in self.env["res.lang"].get_installed()]

    def _translate_names(self):
        """Store the return name in every installed language."""
        langs = self._zakat_langs()
        for rec in self:
            rec.update_field_translations("name", {lang: rec.with_context(lang=lang)._zakat_name() for lang in langs})

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        # checked on the records, after the defaults of the context and ir.default (odoo-security: access control)
        if not self.env.su and any(
                rec.state != "draft" or any(rec[name] for name in ACTION_FIELDS - {"state"}) for rec in records):
            raise AccessError(_("A zakat return starts as a draft; its buttons compute, review and file it."))
        # a figure given in the values or the context stays out: the ORM computes it again
        for name in STORED_COMPUTED:
            self.env.add_to_compute(self._fields[name], records)
        records._translate_names()
        return records

    def write(self, vals):
        if STORED_COMPUTED & set(vals):
            raise AccessError(_("The figures of a zakat return are computed: change its lines, its answers or the "
                                "books."))
        if not self.env.su:
            if ACTION_FIELDS & set(vals):
                raise AccessError(_("The state, the authors and the book totals of a zakat return are set by its "
                                    "buttons."))
            if DRAFT_FIELDS & set(vals) and any(rec.state != "draft" for rec in self):
                raise UserError(_("Reset the return to draft to change it."))
            if FILING_FIELDS & set(vals) and any(rec.state != "draft" for rec in self):
                self._check_manager()
        res = super().write(vals)
        if {"date_from", "date_to"} & set(vals):
            self._translate_names()
        return res

    @api.depends("date_to")
    def _compute_date_due(self):
        for rec in self:
            rec.date_due = rec.date_to and rec.date_to + relativedelta(days=DUE_DAYS)

    @api.constrains("date_from", "date_to", "company_id")
    def _check_dates(self):
        for rec in self:
            if rec.date_from > rec.date_to:
                raise ValidationError(_("The zakat year ends before it starts."))
            if (rec.date_to - rec.date_from).days > 500:
                raise ValidationError(_("A zakat year is at most one fiscal year; a first year may be longer, "
                                        "but not this long."))
            overlap = self.search_count([
                ("id", "!=", rec.id), ("company_id", "=", rec.company_id.id),
                ("date_from", "<=", rec.date_to), ("date_to", ">=", rec.date_from)], limit=1)
            if overlap:
                raise ValidationError(_("Another zakat return of %s covers part of these dates.",
                                        rec.company_id.name))

    # ------------------------------------------------------------------ computation
    def _zakat_values(self):
        """The inputs of zakat_compute from the worksheet and the book totals."""
        self.ensure_one()
        totals = {key: 0.0 for key, _label in SECTIONS}
        for line in self.line_ids:
            totals[line.section] += line.amount
        return {
            "equity": totals["equity"],
            "noncurrent_liabilities": totals["liability"],
            "noncurrent_assets": totals["deduction"] + totals["kept"],
            "noncurrent_deducted": totals["deduction"],
            "noncurrent_not_deducted": totals["kept"],
            "current_assets": self.current_assets,
            "current_deducted": totals["current"],
            "current_liabilities": self.current_liabilities,
            "total_assets": self.total_assets,
            "book_profit": self.book_profit,
            "adjustments": totals["adjustment"],
        }

    @api.depends("line_ids.amount", "line_ids.section", "book_profit", "current_assets", "current_liabilities",
                 "total_assets", "zakat_charged", "date_from", "date_to", "hijri_year", "owner_ids.share",
                 "owner_ids.category", "investment_ids.amount", "investment_ids.deducted", "investment_ids.zakat_due",
                 "investment_ids.is_current")
    def _compute_zakat(self):
        for rec in self:
            if not (rec.date_from and rec.date_to) or rec.date_from > rec.date_to:
                rec.update(dict(dict.fromkeys(COMPUTED_FIELDS, 0.0), base_rule=False))
                continue
            v = rec._zakat_values()
            shares = rec._owner_shares()
            r = rec._zakat_result()
            rec.update({
                "equity_total": v["equity"],
                "liability_total": v["noncurrent_liabilities"],
                "ncl_excluded": r["ncl_excluded"],
                "cl_added": r["cl_added"],
                "liability_added": r["liabilities_added"],
                "deduction_total": r["deducted_total"],
                "adjustment_total": r["adjustments"],
                "adjusted_profit": r["adjusted_profit"],
                "base_calculated": r["base_calculated"],
                "assets_not_deducted": r["assets_not_deducted"],
                "base_minimum": r["base_minimum"],
                "base_maximum": r["base_maximum"],
                "base_rule": r["rule"],
                "zakat_base": r["base"],
                "rate_percent": r["rate"] * 100,
                "zakat_share": shares["zakat"],
                "income_tax_share": shares["income_tax"],
                "zakat_base_share": r["base_share"],
                "investment_deducted": r["investment_deducted"],
                "zakat_base_amount": r["zakat_base_amount"],
                "investment_zakat": r["investment_zakat"],
                "zakat_amount": r["zakat"],
                "provision_difference": rec.currency_id.round(r["zakat"] - rec.zakat_charged),
            })

    def _zakat_result(self, replace=None):
        """compute_zakat on the return as it is. `replace`: {investment id: {"deducted", "zakat"}} to see the
        zakat with another choice for an investment (the line shows it before the accountant chooses)."""
        self.ensure_one()
        items = []
        for inv in self.investment_ids.filtered(lambda i: not i.is_current):
            item = inv._zakat_item()
            if replace and inv.id in replace:
                item.update(replace[inv.id])
            items.append(item)
        return compute_zakat(self._zakat_values(), self.date_from, self.date_to, hijri=self.hijri_year,
                             share=self._owner_shares()["zakat"] / 100, investments=items)

    def _owner_shares(self):
        """{category: total %} of the ownership; wholly subject to zakat when it is empty."""
        self.ensure_one()
        if not self.owner_ids:
            return {"zakat": 100.0, "income_tax": 0.0}
        shares = {"zakat": 0.0, "income_tax": 0.0}
        for owner in self.owner_ids:
            shares[owner.category] += owner.share
        return shares

    def _copy_company_owners(self):
        """The ownership of the return = the list of the company, as it is now."""
        Owner = self.env["ia.zakat.owner"]
        for rec in self:
            rec.owner_ids.unlink()
            company_owners = Owner.search([("company_id", "=", rec.company_id.id), ("return_id", "=", False)])
            Owner.create([{
                "company_id": rec.company_id.id, "return_id": rec.id, "sequence": owner.sequence,
                "name": owner.name, "partner_id": owner.partner_id.id, "category": owner.category,
                "share": owner.share,
            } for owner in company_owners])

    def _refresh_from_books(self, keep_author=False):
        """Read the statements again. Book lines take the new amounts; manual lines keep theirs.
        `keep_author`: the review reads the books again without becoming the author of the computation (the
        manual check on zk20 found every review refused as "computed by the reviewer", 2027-01-02)."""
        # sudo(): the lines read from the books and the totals are refused to a plain write (see ACTION_FIELDS)
        Line = self.env["ia.zakat.line"].sudo()
        langs = self._zakat_langs()
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Reset the return to draft to compute it again."))
            report = self.env["ia.financial.statement"].with_company(rec.company_id)
            book = report._zakat_book(rec.date_from, rec.date_to)
            bs, pl = book["bs"], book["pl"]
            wanted = []  # (section, code, amount, account ids)
            for section, codes in BOOK_LINES.items():
                for code in codes:
                    wanted.append((section, code, bs.get(code, 0.0), book["bs_accounts"].get(code, [])))
            wanted.append(("deduction" if rec.deduct_investment_property else "kept", INVESTMENT_PROPERTY,
                           bs.get(INVESTMENT_PROPERTY, 0.0), book["bs_accounts"].get(INVESTMENT_PROPERTY, [])))
            for section, codes in PL_LINES.items():
                for code in codes:
                    wanted.append((section, code, pl.get(code, 0.0), book["pl_accounts"].get(code, [])))
            existing = {line.code: line for line in rec.line_ids if line.code}
            for sequence, (section, code, amount, account_ids) in enumerate(wanted, start=1):
                vals = {"section": section, "amount": rec.currency_id.round(amount), "sequence": sequence,
                        "name": report._zakat_label(code), "account_ids": [fields.Command.set(account_ids)]}
                line = existing.pop(code, None)
                if line:
                    line.sudo().write(vals)
                else:
                    line = Line.create(dict(vals, return_id=rec.id, code=code))
                # the label of a book line in every installed language, not only the one of who computed
                line.sudo().update_field_translations("name", {
                    lang: report.with_context(lang=lang)._zakat_label(code) for lang in langs})
            Line.concat(*existing.values()).sudo().unlink()
            # an investment read from its accounts takes their balance at the end of the year (art. 43/b)
            for inv in rec.investment_ids.filtered("account_ids"):
                amount = rec.currency_id.round(sum(book["balances"].get(a.id, 0.0) for a in inv.account_ids))
                if inv.amount != amount:
                    inv.amount = max(amount, 0.0)
            # the ownership is taken once; later changes of the company list stay out of this year (art. 13/4)
            if not rec.owner_ids:
                rec._copy_company_owners()
            accounts = self.env["account.account"]
            author = {} if keep_author and rec.computed_by_id else {
                "computed_at": fields.Datetime.now(), "computed_by_id": self.env.user.id}
            rec.sudo().write({
                **author,
                "book_profit": rec.currency_id.round(pl.get("ProfitLoss", 0.0)),
                "current_assets": rec.currency_id.round(bs.get("CurrentAssets", 0.0)),
                "current_liabilities": rec.currency_id.round(bs.get("CurrentLiabilities", 0.0)),
                "total_assets": rec.currency_id.round(bs.get("Assets", 0.0)),
                "zakat_charged": rec.currency_id.round(pl.get("ZakatExpenses", 0.0)),
                "check_account_ids": [fields.Command.set(book["check"])],
                "expense_account_id": rec.expense_account_id.id or (
                    accounts.browse(book["pl_accounts"].get("ZakatExpenses", [])[:1]).id),
                "payable_account_id": rec.payable_account_id.id or (
                    accounts.browse(book["bs_accounts"].get("ZakatPayable", [])[:1]).id),
            })

    @api.depends("check_account_ids", "kept_line_ids.amount", "date_from", "date_to", "hijri_year",
                 "computed_at", "line_ids.is_manual", "owner_ids.share", "zakat_share", "investment_ids.kind",
                 "investment_ids.deducted", "investment_ids.certificate_zakat", "investment_ids.amount",
                 "investment_deducted")
    def _compute_warning_html(self):
        for rec in self:
            items = []
            if rec.date_from and rec.date_to and not rec.hijri_year \
                    and (rec.date_to - rec.date_from).days + 1 < HIJRI_DAYS:
                items.append(_("The year is shorter than 354 days: zakat is due on a first year of activity, not on "
                               "the last period before the activity stops (art. 15/3-4). The rate follows the days."))
            total = sum(rec.owner_ids.mapped("share"))
            if rec.owner_ids and abs(total - 100) > 0.0001:
                items.append(_("The shares of the ownership add up to %(total)s%%, not 100%%.", total=round(total, 4)))
            elif rec.owner_ids and not rec.zakat_share:
                items.append(_("The whole company is subject to income tax: no zakat is due (art. 6/1)."))
            items += rec._investment_warnings()
            if rec.check_account_ids:
                items.append(_("These accounts were placed by their type only; confirm their line in the "
                               "financial statements mapping: %s",
                               ", ".join(rec.check_account_ids.mapped("display_name"))))
            if rec.computed_at and not rec.line_ids.filtered("is_manual"):
                items.append(_("No manual line: partners' loans, spare parts not for sale, advances for fixed "
                               "assets or disallowed costs are not in the books as such; add them when they exist."))
            rec.warning_html = items and Markup("<ul class='mb-0'>%s</ul>") % Markup().join(
                Markup("<li>%s</li>") % item for item in items) or False

    def _investment_warnings(self):
        self.ensure_one()
        items = []
        kept_total = sum(self.kept_line_ids.mapped("amount"))
        if self.investment_deducted > kept_total + 0.005:
            items.append(_("The investments deducted (%(deducted)s) exceed the non-current assets not deducted in the "
                           "books (%(kept)s): an investment is counted twice, or its account sits in a line already "
                           "deducted. Correct it before the review.",
                           deducted=self._zakat_money(self.investment_deducted), kept=self._zakat_money(kept_total)))
        invested = self.kept_line_ids.filtered(lambda l: l.code in (EQUITY_INVESTMENTS, "OtherNonCurrentAssets")
                                               and l.amount)
        if invested and not self.investment_ids:
            items.append(_("The books hold non-current investments or other non-current assets, and no investment "
                           "is listed: they stay in the base (the safe side). List each investment in the tab "
                           "Investments to deduct the ones the Regulation allows (art. 43-47)."))
        paid = self.investment_ids.filtered(lambda i: i.deducted and i.is_pay_kind)
        if paid.filtered(lambda i: not i.certificate_zakat):
            items.append(_("Deducting %(names)s needs the certificate of a licensed accountant in the Kingdom with "
                           "its zakat (art. 44/3): enter the zakat of the certificate.",
                           names=", ".join(paid.filtered(lambda i: not i.certificate_zakat).mapped("name"))))
        if paid and self.owner_ids and self.zakat_share < 100:
            items.append(_("The zakat of the investments is multiplied by the share subject to zakat, like the base. "
                           "The guides do not state this case: confirm it with your zakat accountant."))
        if self.investment_ids.filtered(lambda i: i.kind == "gov_sukuk"):
            items.append(_("Government sukuk are not deducted: the state bears their zakat, which the company claims "
                           "back by refund (ministerial decision 2218)."))
        return items

    def _zakat_money(self, amount):
        return format_amount(self.env, amount, self.currency_id)

    # ------------------------------------------------------------------ actions
    def action_take_previous_investments(self):
        """Copy the investments of the last earlier return of the company, with their answers. The figures of the
        certificate belong to one year and are not copied; the amounts read from accounts are read again when the
        return is computed."""
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Reset the return to draft to change its investments."))
            previous = self.search([("company_id", "=", rec.company_id.id), ("date_to", "<", rec.date_from)],
                                   order="date_to desc", limit=1)
            if not previous.investment_ids:
                raise UserError(_("No earlier return of this company has investments."))
            rec.investment_ids.unlink()
            for inv in previous.investment_ids:
                inv.copy({"return_id": rec.id})
        return True

    def action_compute(self):
        self._refresh_from_books()
        return True

    def action_take_company_owners(self):
        """Replace the ownership of the return by the company list as it is now."""
        if any(rec.state != "draft" for rec in self):
            raise UserError(_("Reset the return to draft to change its ownership."))
        self._copy_company_owners()
        return True

    def _check_owner_total(self):
        for rec in self:
            total = sum(rec.owner_ids.mapped("share"))
            if rec.owner_ids and abs(total - 100) > 0.0001:
                raise UserError(_("The shares of the ownership add up to %(total)s%%, not 100%%.",
                                  total=round(total, 4)))

    def _check_manager(self):
        if not self.env.user.has_group("account.group_account_manager"):
            raise AccessError(_("Only accounting managers can review, file or reset a zakat return."))

    def action_review(self):
        self._check_manager()
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only a draft return can be reviewed."))
            rec._refresh_from_books(keep_author=True)
            rec._check_owner_total()
            if rec.investment_deducted > sum(rec.kept_line_ids.mapped("amount")) + 0.005:
                raise UserError(_("The investments deducted exceed the non-current assets not deducted in the books: "
                                  "correct the amounts of the tab Investments."))
            if rec.company_id.ia_zakat_separate_review and rec.computed_by_id == self.env.user:
                raise UserError(_("The return must be reviewed by another person than the one who computed it. "
                                  "A company with one accountant can turn this off in the settings."))
            rec.sudo().write({"state": "reviewed", "reviewed_by_id": self.env.user.id})

    def action_file(self):
        self._check_manager()
        for rec in self:
            if rec.state != "reviewed":
                raise UserError(_("Review the return before marking it as filed."))
            if not rec.zatca_reference:
                raise UserError(_("Enter the number the ZATCA portal gave the return."))
            rec.sudo().write({
                "state": "filed", "filed_date": rec.filed_date or fields.Date.context_today(rec)})

    def action_draft(self):
        self._check_manager()
        for rec in self:
            if rec.state == "filed":
                # an amended return (art. 103), for example after the audited statements
                rec._message_log(body=_("Filed return reset to draft to prepare an amendment."))
        # the amended return gets its own filing date; the first one stays in the chatter (tracking)
        self.sudo().write({"state": "draft", "reviewed_by_id": False, "filed_date": False})

    def action_create_provision(self):
        """A draft entry for the difference between the zakat due and the zakat already charged."""
        self.ensure_one()
        if not self.computed_at:
            raise UserError(_("Compute the return first."))
        if self.provision_move_id and self.provision_move_id.state != "cancel":
            raise UserError(_("A provision entry already exists for this return: %s.",
                              self.provision_move_id.display_name))
        if not (self.journal_id and self.expense_account_id and self.payable_account_id):
            raise UserError(_("Choose the journal, the zakat expense account and the zakat provision account."))
        amount = self.provision_difference
        if self.currency_id.is_zero(amount):
            raise UserError(_("The books already hold the zakat due: no entry is needed."))
        label = _("Zakat provision %(name)s", name=self.name)
        debit, credit = (self.expense_account_id, self.payable_account_id) if amount > 0 else \
            (self.payable_account_id, self.expense_account_id)
        move = self.env["account.move"].create({
            "move_type": "entry",
            "company_id": self.company_id.id,
            "journal_id": self.journal_id.id,
            "date": self.date_to,
            "ref": label,
            "line_ids": [
                fields.Command.create({"name": label, "account_id": debit.id, "debit": abs(amount)}),
                fields.Command.create({"name": label, "account_id": credit.id, "credit": abs(amount)}),
            ],
        })
        self.sudo().provision_move_id = move
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "res_id": move.id,
            "view_mode": "form",
        }

    def action_open_provision(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "account.move", "res_id": self.provision_move_id.id,
                "view_mode": "form"}

    @api.ondelete(at_uninstall=False)
    def _unlink_except_filed(self):
        if any(rec.state == "filed" for rec in self):
            raise UserError(_("A filed zakat return cannot be deleted."))
