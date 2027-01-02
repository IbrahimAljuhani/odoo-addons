# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""An investment of the company on its zakat return, with the answers the Regulation asks before deducting it
(arts. 26, 42-47, 55-56, 77; ZATCA guide to the treatment of investments in the zakat base, 1445H)."""
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .zakat_compute import PAY_KINDS, investment_decision, investment_zakat, round_halala, zakat_rate

KINDS = [
    ("saudi", "Entity in the Kingdom"),
    ("financing_fund", "Financing fund"),
    ("foreign", "Entity outside the Kingdom"),
    ("fund", "Investment fund"),
    ("not_subject", "Entity not subject to zakat"),
    ("sukuk", "Sukuk and bonds, not government"),
    ("gov_sukuk", "Government sukuk and bonds"),
    ("deposit", "Deposits and murabahas"),
    ("statutory_deposit", "Statutory deposit"),
    ("other", "Other (derivatives, currencies)"),
]
KIND_HELP = (
    "Entity in the Kingdom: a company or entity registered with ZATCA that pays its own zakat (art. 43). "
    "Financing fund: a direct or indirect financing fund licensed by the Capital Market Authority (art. 45/2). "
    "Entity outside the Kingdom: a company resident abroad, GCC countries included (art. 44). "
    "Investment fund: any other investment fund (art. 77). "
    "Entity not subject to zakat: an entity in the Kingdom that is not registered or not subject (art. 47).")
REASONS = [
    ("deducted", "Deducted"),
    ("current", "Current asset: never deducted (art. 42/3)"),
    ("trading", "Held for trading: not deducted (art. 42)"),
    ("never", "Never deducted (deposits, derivatives, currencies)"),
    ("gov_sukuk", "Not deducted: the state bears their zakat by refund (decision 2218)"),
    ("not_registered", "Not deducted: the investee is not registered with ZATCA (art. 43)"),
    ("not_capital", "Not deducted: the issuer does not treat them as capital (art. 55)"),
    ("statutory_no", "Not deducted: not required by law, or earns a return (art. 56)"),
    ("not_paid", "Not deducted: its zakat is not paid in this return (art. 44, 47, 77)"),
]
# the answers, each asked only for the kinds it concerns
# computed by the ORM; refused to write(), computed again after create (see STORED_COMPUTED of the return)
STORED_COMPUTED = {"deducted", "reason", "zakat_computed", "zakat_due"}
QUESTION_FIELDS = ("is_current", "trading", "registered", "capital_treatment", "statutory_ok", "pay_zakat",
                   "ownership", "investee_base", "certificate_zakat")


class IaZakatInvestment(models.Model):
    _name = "ia.zakat.investment"
    _description = "Zakat Return Investment"
    _order = "sequence, id"
    _check_company_auto = True

    return_id = fields.Many2one("ia.zakat.return", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="return_id.company_id", store=True)
    currency_id = fields.Many2one(related="return_id.currency_id")
    sequence = fields.Integer(default=10)
    # copy=True: Odoo 20 adds "(copy)" to a copied `name` otherwise, and the line of the next year keeps its name
    name = fields.Char(string="Investment", required=True, copy=True)
    partner_id = fields.Many2one("res.partner", string="Investee", check_company=True)
    kind = fields.Selection(KINDS, string="Kind", required=True, default="saudi", help=KIND_HELP)
    account_ids = fields.Many2many(
        "account.account", string="Accounts", check_company=True,
        help="The amount is the balance of these accounts at the end of the year, read again at each computation.")
    amount = fields.Monetary(string="Amount", help="The balance at the end of the year (art. 43/b).")
    is_current = fields.Boolean(string="Current asset")
    trading = fields.Boolean(
        string="Held for trading",
        help="Held for trading when the company trades in investments, a manager buys and sells for it, it is "
             "classified as current, listed shares were sold and bought within the year in the same portfolio, "
             "the company decided to sell it within a year, or the statements do not show it held more than a year "
             "(art. 42/3).")
    registered = fields.Boolean(string="Registered with ZATCA and subject to zakat",
                                help="Its distinct number or registration certificate is the evidence (art. 43/c).")
    capital_treatment = fields.Boolean(string="The issuer treats them as capital", help="Art. 55.")
    statutory_ok = fields.Boolean(string="Required by law, no return earned", help="Art. 56.")
    pay_zakat = fields.Boolean(
        string="Pay its zakat in this return",
        help="The company deducts the investment and pays its share of the zakat of the investee, computed by the "
             "Regulation and certified by a licensed accountant in the Kingdom (art. 44/3, 47, 77).")
    ownership = fields.Float(string="Ownership (%)", digits=(16, 4))
    investee_base = fields.Monetary(string="Zakat base of the investee", copy=False,
                                    help="From the certificate of the licensed accountant, both limits applied.")
    certificate_zakat = fields.Monetary(
        string="Zakat in the certificate", copy=False,
        help="The zakat of this investment as the certificate states it: the amount filed. When empty, the base of "
             "the investee x the ownership x the rate of the return.")
    deducted = fields.Boolean(string="Deducted", compute="_compute_decision", store=True)
    reason = fields.Selection(REASONS, string="Reason", compute="_compute_decision", store=True)
    zakat_computed = fields.Monetary(string="Zakat computed", compute="_compute_zakat_due", store=True)
    zakat_due = fields.Monetary(string="Zakat of the investment", compute="_compute_zakat_due", store=True)
    other_choice_total = fields.Monetary(
        string="Total zakat with the other choice", compute="_compute_other_choice_total",
        help="The zakat of the return if this investment were treated the other way: compare before choosing.")
    is_pay_kind = fields.Boolean(compute="_compute_is_pay_kind")

    @api.depends("kind")
    def _compute_is_pay_kind(self):
        for inv in self:
            inv.is_pay_kind = inv.kind in PAY_KINDS

    @api.depends("kind", "is_current", "trading", "registered", "capital_treatment", "statutory_ok", "pay_zakat")
    def _compute_decision(self):
        for inv in self:
            inv.deducted, inv.reason = investment_decision(
                inv.kind, current=inv.is_current, trading=inv.trading, registered=inv.registered,
                capital=inv.capital_treatment, statutory=inv.statutory_ok, pay=inv.pay_zakat)

    @api.depends("deducted", "kind", "investee_base", "ownership", "certificate_zakat", "return_id.date_from",
                 "return_id.date_to", "return_id.hijri_year")
    def _compute_zakat_due(self):
        for inv in self:
            ret = inv.return_id
            computed = 0.0
            if inv.kind in PAY_KINDS and ret.date_from and ret.date_to and ret.date_from <= ret.date_to:
                rate = zakat_rate(ret.date_from, ret.date_to, ret.hijri_year)
                computed = round_halala(investment_zakat(inv.investee_base, inv.ownership / 100, rate))
            inv.zakat_computed = computed
            paid = inv.deducted and inv.kind in PAY_KINDS
            inv.zakat_due = (inv.certificate_zakat or computed) if paid else 0.0

    @api.depends("pay_zakat", "zakat_due", "return_id.zakat_amount")
    def _compute_other_choice_total(self):
        for inv in self:
            ret = inv.return_id
            total = 0.0
            if inv.kind in PAY_KINDS and not inv.is_current and not inv.trading and ret.date_from and ret.date_to:
                other = inv.pay_zakat and {"deducted": False, "zakat": 0.0} or {
                    "deducted": True, "zakat": inv.certificate_zakat or inv.zakat_computed}
                total = ret._zakat_result(replace={inv.id: other})["zakat"]
            inv.other_choice_total = total

    @api.onchange("account_ids")
    def _onchange_account_ids(self):
        """Show the balance of the accounts at once; the computation reads it again (manual check on zk20: the
        amount stayed 0.00 until the next computation, 2027-01-02)."""
        ret = self.return_id
        if self.account_ids and ret.date_to:
            [(balance,)] = self.env["account.move.line"]._read_group(
                [("account_id", "in", self.account_ids.ids), ("parent_state", "=", "posted"),
                 ("company_id", "=", ret.company_id.id), ("date", "<=", ret.date_to)], [], ["balance:sum"])
            self.amount = max(ret.currency_id.round(balance or 0.0), 0.0)

    @api.constrains("ownership", "amount", "investee_base", "certificate_zakat")
    def _check_values(self):
        for inv in self:
            if not 0 <= inv.ownership <= 100:
                raise ValidationError(_("The ownership is a percentage from 0 to 100 (%s).", inv.name))
            if inv.amount < 0 or inv.certificate_zakat < 0:
                raise ValidationError(_("The amount of an investment and the zakat of its certificate cannot be "
                                        "negative (%s).", inv.name))

    @api.model_create_multi
    def create(self, vals_list):
        investments = super().create(vals_list)
        investments._check_draft()
        for name in STORED_COMPUTED:
            self.env.add_to_compute(self._fields[name], investments)
        return investments

    def write(self, vals):
        if STORED_COMPUTED & set(vals):
            raise AccessError(_("Whether an investment is deducted and its zakat follow from its answers: change "
                                "the answers."))
        if "return_id" in vals:
            raise UserError(_("An investment stays on its return: add a new line instead."))
        self._check_draft()
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft(self):
        self._check_draft()

    def _check_draft(self):
        if any(inv.return_id.state != "draft" for inv in self):
            raise UserError(_("Reset the return to draft to change its investments."))

    def _zakat_item(self):
        """The input of compute_zakat: a non-current investment only (a current one is never deducted and already
        sits with the current assets)."""
        self.ensure_one()
        return {"amount": self.amount, "deducted": self.deducted, "zakat": self.zakat_due}
