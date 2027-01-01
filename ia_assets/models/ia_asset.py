# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Fixed assets and their straight-line depreciation.

The depreciation schedule is a set of journal entries, one at each month end: those up to today are
posted, the later ones stay in draft with "post at date", and Odoo's own scheduled action posts them
on their date (the same design as Odoo Enterprise and Odoo Mates).

Every amount comes from one rule, `_ia_cumulative(day)`: the depreciation the asset has reached at the
end of that day. The first month counts its days from the start date (bought on 15 January: 17/31 of
a month). An entry is the cumulative at its date minus what is already depreciated, so an asset that
comes with depreciation done before Odoo simply starts where it is.
"""
import calendar
from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.misc import format_amount, format_date

from .ia_asset_category import DURATION_MODES, TAX_GROUPS, _months

PURPOSES = [("use", "Used in the business"), ("resale", "Held for resale")]
OWNERSHIP_DOCS = [("deed", "Title deed"), ("contract", "Contract"), ("invoice", "Purchase invoice"),
                  ("other", "Other document")]


def _month_end(day):
    return day.replace(day=calendar.monthrange(day.year, day.month)[1])


class IaAsset(models.Model):
    _name = "ia.asset"
    _description = "Fixed Asset"
    _inherit = ["mail.thread", "analytic.mixin"]
    _order = "acquisition_date desc, id desc"
    _check_company_auto = True

    name = fields.Char(string="Asset Name", required=True, tracking=True)
    reference = fields.Char(help="Serial number, plate number, tag...")
    category_id = fields.Many2one(
        "ia.asset.category", string="Category", required=True, check_company=True, tracking=True, index=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True)
    currency_id = fields.Many2one(related="company_id.currency_id")
    state = fields.Selection(
        [("draft", "Draft"), ("open", "Running"), ("close", "Closed")], string="Status",
        default="draft", required=True, readonly=True, copy=False, tracking=True, index=True)

    # ------------------------------------------------------------------ value and dates
    acquisition_date = fields.Date(
        string="Acquisition Date", required=True, default=fields.Date.context_today, tracking=True)
    start_date = fields.Date(
        string="Depreciation Start", compute="_compute_start_date", store=True, readonly=False,
        precompute=True, required=True, tracking=True,
        help="The first month is depreciated from this day: 17/31 of a month for an asset started on 15 January.")
    original_value = fields.Monetary(string="Cost", required=True, tracking=True)
    salvage_value = fields.Monetary(
        string="Salvage Value", tracking=True,
        help="Part of the cost that is not depreciated: what the asset is expected to be worth at the end.")
    opening_depreciation = fields.Monetary(
        string="Depreciated Before Odoo", tracking=True,
        help="For an asset already in use when the books start in Odoo: its accumulated depreciation on the "
             "cut-off date. Odoo then creates entries only after that date.")
    opening_date = fields.Date(
        string="Cut-off Date", tracking=True,
        help="Date of the accumulated depreciation above, usually the last day before the opening balances.")

    # ------------------------------------------------------------------ method (from the category)
    duration_mode = fields.Selection(
        DURATION_MODES, string="Depreciate By", compute="_compute_duration_mode", store=True,
        readonly=False, precompute=True, required=True)
    method_number = fields.Integer(
        string="Useful Life (Months)", compute="_compute_method_number", store=True, readonly=False,
        precompute=True)
    method_rate = fields.Float(
        string="Yearly Rate (%)", digits=(5, 2), compute="_compute_method_rate", store=True, readonly=False,
        precompute=True)
    account_asset_id = fields.Many2one(
        "account.account", string="Asset Account", compute="_compute_account_asset_id", store=True,
        readonly=False, precompute=True, check_company=True)
    account_depreciation_id = fields.Many2one(
        "account.account", string="Accumulated Depreciation Account", compute="_compute_account_depreciation_id",
        store=True, readonly=False, precompute=True, check_company=True)
    account_expense_id = fields.Many2one(
        "account.account", string="Depreciation Expense Account", compute="_compute_account_expense_id",
        store=True, readonly=False, precompute=True, check_company=True)
    journal_id = fields.Many2one(
        "account.journal", string="Journal", compute="_compute_journal_id", store=True, readonly=False,
        precompute=True, check_company=True, domain="[('type', '=', 'general')]")

    # ------------------------------------------------------------------ Saudi zakat and income tax
    purpose = fields.Selection(
        PURPOSES, string="Purpose", default="use", required=True, tracking=True,
        help="Zakat: a fixed asset is deducted from the zakat base only when it is held for use, not for resale "
             "(Zakat Regulations, article 48).")
    ownership_doc_type = fields.Selection(
        OWNERSHIP_DOCS, string="Ownership Document", tracking=True,
        help="Zakat and income tax accept the asset when it is registered in the name of the company: title deed "
             "for buildings, contract or purchase invoice for the others.")
    ownership_doc_ref = fields.Char(string="Document Number", tracking=True)
    tax_group = fields.Selection(
        TAX_GROUPS, string="Income Tax Group", compute="_compute_tax_group", store=True, readonly=False,
        precompute=True)
    taxable_use_percent = fields.Float(
        string="Use in Taxable Income (%)", digits=(5, 2), default=100.0,
        help="Income Tax Law, article 17 (k): only the part of an asset used to earn taxable income is "
             "depreciated for income tax.")

    # ------------------------------------------------------------------ links
    bill_line_id = fields.Many2one(
        "account.move.line", string="Vendor Bill Line", readonly=True, copy=False, index="btree_not_null",
        check_company=True)
    bill_id = fields.Many2one(related="bill_line_id.move_id", string="Vendor Bill")
    move_ids = fields.One2many("account.move", "ia_asset_id", string="Entries", readonly=True)
    depreciation_move_ids = fields.One2many(
        "account.move", "ia_asset_id", string="Depreciation Schedule", readonly=True,
        domain=[("ia_asset_move_type", "=", "depreciation")])
    disposal_move_id = fields.Many2one(
        "account.move", string="Disposal Entry", readonly=True, copy=False, check_company=True)
    disposal_date = fields.Date(readonly=True, copy=False)
    sale_line_ids = fields.Many2many(
        "account.move.line", "ia_asset_sale_line_rel", "asset_id", "line_id", string="Sale Lines",
        readonly=True, copy=False)
    disposal_note = fields.Text(string="Disposal Reason", readonly=True, copy=False)

    # ------------------------------------------------------------------ computed values
    depreciable_value = fields.Monetary(compute="_compute_values", string="Depreciable Value")
    depreciated_value = fields.Monetary(
        compute="_compute_values", string="Accumulated Depreciation",
        help="Depreciation before Odoo plus the posted depreciation entries.")
    book_value = fields.Monetary(compute="_compute_values", string="Book Value")
    disposal_gain = fields.Monetary(compute="_compute_values", string="Gain or Loss on Disposal")
    entry_count = fields.Integer(compute="_compute_values", string="Posted Entries")

    # ------------------------------------------------------------------ computes
    @api.depends("acquisition_date")
    def _compute_start_date(self):
        for asset in self:
            if asset.state == "draft" or not asset.start_date:
                asset.start_date = asset.acquisition_date

    # One compute per field: Odoo skips a shared compute for every field of the group as soon as one of them
    # is given at create (an import that sets the useful life would leave the accounts empty).
    def _ia_from_category(self, field):
        for asset in self:
            if asset.category_id and asset.state == "draft":
                asset[field] = asset.category_id[field]

    @api.depends("category_id")
    def _compute_duration_mode(self):
        self._ia_from_category("duration_mode")

    @api.depends("category_id")
    def _compute_method_number(self):
        self._ia_from_category("method_number")

    @api.depends("category_id")
    def _compute_method_rate(self):
        self._ia_from_category("method_rate")

    @api.depends("category_id")
    def _compute_account_asset_id(self):
        self._ia_from_category("account_asset_id")

    @api.depends("category_id")
    def _compute_account_depreciation_id(self):
        self._ia_from_category("account_depreciation_id")

    @api.depends("category_id")
    def _compute_account_expense_id(self):
        self._ia_from_category("account_expense_id")

    @api.depends("category_id")
    def _compute_journal_id(self):
        self._ia_from_category("journal_id")

    @api.depends("category_id")
    def _compute_tax_group(self):
        self._ia_from_category("tax_group")

    @api.depends("original_value", "salvage_value", "opening_depreciation", "state",
                 "move_ids.state", "move_ids.ia_asset_depreciation", "disposal_move_id")
    def _compute_values(self):
        for asset in self:
            posted = asset.move_ids.filtered(
                lambda m: m.state == "posted" and m.ia_asset_move_type == "depreciation")
            asset.depreciable_value = asset.original_value - asset.salvage_value
            asset.depreciated_value = asset.opening_depreciation + sum(posted.mapped("ia_asset_depreciation"))
            asset.book_value = 0.0 if asset.state == "close" else asset.original_value - asset.depreciated_value
            asset.entry_count = len(asset.move_ids.filtered(lambda m: m.state == "posted"))
            gain = 0.0
            if asset.disposal_move_id:
                gain_accounts = asset.company_id.ia_asset_gain_account_id | asset.company_id.ia_asset_loss_account_id
                gain = -sum(asset.disposal_move_id.line_ids.filtered(
                    lambda line: line.account_id in gain_accounts).mapped("balance"))
            asset.disposal_gain = gain

    # ------------------------------------------------------------------ checks
    @api.constrains("original_value", "salvage_value", "opening_depreciation", "opening_date", "start_date",
                    "duration_mode", "method_number", "method_rate", "taxable_use_percent")
    def _check_values(self):
        for asset in self:
            if asset.original_value < 0 or asset.salvage_value < 0 or asset.opening_depreciation < 0:
                raise ValidationError(_("The cost, salvage value and depreciation of '%s' cannot be negative.",
                                        asset.name))
            if asset.salvage_value > asset.original_value:
                raise ValidationError(_("The salvage value of '%s' cannot be above its cost.", asset.name))
            if asset.opening_depreciation > asset.original_value - asset.salvage_value:
                raise ValidationError(_("The depreciation before Odoo of '%s' cannot be above its depreciable value.",
                                        asset.name))
            if asset.opening_depreciation and not asset.opening_date:
                raise ValidationError(_("Give the cut-off date of the depreciation before Odoo of '%s'.", asset.name))
            if asset.opening_date and asset.opening_date < asset.start_date:
                raise ValidationError(_("The cut-off date of '%s' cannot be before its depreciation start.",
                                        asset.name))
            if asset.duration_mode == "rate" and not 0 < asset.method_rate <= 100:
                raise ValidationError(_("The yearly rate of '%s' must be above 0 and at most 100%%.", asset.name))
            if asset.duration_mode == "months" and asset.method_number <= 0:
                raise ValidationError(_("The useful life of '%s' must be at least one month.", asset.name))
            if not 0 <= asset.taxable_use_percent <= 100:
                raise ValidationError(_("The use in taxable income of '%s' must be between 0 and 100%%.", asset.name))

    def write(self, vals):
        locked = {"original_value", "salvage_value", "opening_depreciation", "opening_date", "start_date",
                  "duration_mode", "method_number", "method_rate", "account_asset_id", "account_depreciation_id",
                  "account_expense_id", "journal_id", "company_id", "category_id"}
        if locked & set(vals) and self.filtered(lambda a: a.state != "draft"):
            raise UserError(_("Set the asset back to draft before changing its value, dates, method or accounts."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_without_posted_entries(self):
        for asset in self:
            if asset.move_ids.filtered(lambda m: m.state == "posted"):
                raise UserError(_("Asset '%s' has posted entries: it cannot be deleted. Sell or dispose of it instead.",
                                  asset.name))

    def unlink(self):
        self.move_ids.filtered(lambda m: m.state == "draft").with_context(force_delete=True).unlink()
        return super().unlink()

    # ------------------------------------------------------------------ the schedule
    def _ia_months(self):
        self.ensure_one()
        return _months(self.duration_mode, self.method_number, self.method_rate)

    def _ia_cumulative(self, day):
        """Straight-line depreciation reached at the end of `day`, from the start date, rounded."""
        self.ensure_one()
        start, months = self.start_date, self._ia_months()
        depreciable = self.original_value - self.salvage_value
        if not months or day < start:
            return 0.0
        start_days = calendar.monthrange(start.year, start.month)[1]
        month_index = (day.year - start.year) * 12 + day.month - start.month
        if month_index == 0:
            elapsed = (day.day - start.day + 1) / start_days
        else:
            day_days = calendar.monthrange(day.year, day.month)[1]
            elapsed = (start_days - start.day + 1) / start_days + (month_index - 1) + day.day / day_days
        return self.currency_id.round(min(depreciable, depreciable * elapsed / months))

    def _ia_board(self):
        """[(date, amount)] of the entries still to create: one per month end after the cut-off date,
        each the cumulative at its date minus what is already depreciated."""
        self.ensure_one()
        depreciable = self.original_value - self.salvage_value
        done = self.depreciated_value
        posted_dates = self.depreciation_move_ids.filtered(lambda m: m.state == "posted").mapped("date")
        after = max([d for d in [self.opening_date] + posted_dates if d] or [date.min])
        board = []
        day = _month_end(self.start_date)
        while self.currency_id.compare_amounts(done, depreciable) < 0:
            if day > after:
                amount = self.currency_id.round(self._ia_cumulative(day) - done)
                if self.currency_id.compare_amounts(amount, 0.0) > 0:
                    board.append((day, amount))
                    done += amount
            day = _month_end(day + relativedelta(days=1))
        return board

    def _ia_move_vals(self, day, amount, move_type="depreciation", lines=None):
        self.ensure_one()
        label = _("%(asset)s: depreciation", asset=self.name) if move_type == "depreciation" \
            else _("%(asset)s: disposal", asset=self.name)
        if lines is None:
            lines = [
                Command.create({"account_id": self.account_expense_id.id, "balance": amount, "name": label,
                                "analytic_distribution": self.analytic_distribution}),
                Command.create({"account_id": self.account_depreciation_id.id, "balance": -amount, "name": label}),
            ]
        return {
            "move_type": "entry",
            "date": day,
            "journal_id": self.journal_id.id,
            "company_id": self.company_id.id,
            "ref": label,
            "ia_asset_id": self.id,
            "ia_asset_move_type": move_type,
            "ia_asset_depreciation": amount if move_type == "depreciation" else 0.0,
            "line_ids": lines,
        }

    def _ia_post(self, moves):
        """Post entries, saying which asset and which date when Odoo refuses (a lock date...)."""
        for move in moves.sorted("date"):
            try:
                move._post()
            except UserError as error:
                raise UserError(_("The entry of %(date)s of asset '%(asset)s' cannot be posted: %(error)s",
                                  date=fields.Date.to_string(move.date), asset=self.name, error=error)) from error

    def _ia_create_board(self):
        self.ensure_one()
        self.depreciation_move_ids.filtered(lambda m: m.state == "draft").with_context(force_delete=True).unlink()
        today = fields.Date.context_today(self)
        vals = [self._ia_move_vals(day, amount) for day, amount in self._ia_board()]
        for val in vals:
            val["auto_post"] = "at_date" if val["date"] > today else "no"
        moves = self.env["account.move"].create(vals)
        self._ia_post(moves.filtered(lambda m: m.date <= today))
        return moves

    # ------------------------------------------------------------------ actions
    def action_confirm(self):
        for asset in self:
            if asset.state != "draft":
                raise UserError(_("Only a draft asset can be confirmed."))
            missing = [field.string for field in (
                asset._fields["account_asset_id"], asset._fields["account_depreciation_id"],
                asset._fields["account_expense_id"], asset._fields["journal_id"]) if not asset[field.name]]
            if missing:
                raise UserError(_("Asset '%(asset)s' needs: %(fields)s.", asset=asset.name, fields=", ".join(missing)))
            if not asset.currency_id.compare_amounts(asset.original_value, 0.0) > 0:
                raise UserError(_("Asset '%s' needs a cost above zero.", asset.name))
            asset.state = "open"
            asset._ia_create_board()
        return True

    def action_set_to_draft(self):
        for asset in self:
            if asset.state != "open":
                raise UserError(_("Only a running asset can be set back to draft."))
            asset._ia_remove_depreciation()
            asset.state = "draft"
        return True

    def _ia_remove_depreciation(self):
        """Take back the whole depreciation schedule, posted entries included: a bill entered with a wrong
        account or amount must be correctable in one click (posting a past bill posts months at once).
        Odoo's own button_draft refuses an entry of a locked period or a hashed one, and then nothing
        changes. A company that keeps an audit trail (Odoo 18: check_account_audit_trail) may not delete an entry once posted:
        there the entries are cancelled and kept, detached from the asset."""
        moves = self.depreciation_move_ids
        posted = moves.filtered(lambda m: m.state == "posted")
        posted.button_draft()
        kept = posted.filtered(lambda m: m.company_id.check_account_audit_trail)
        if kept:
            kept.button_cancel()
            kept.write({"ia_asset_id": False, "ia_asset_move_type": False})
        # force_delete: these entries belong to the asset only; the gap in the journal sequence is accepted
        (moves - kept).with_context(force_delete=True).unlink()

    def action_dispose(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Sell or Dispose"),
            "res_model": "ia.asset.dispose",
            "view_mode": "form",
            "target": "new",
            "context": {"default_asset_id": self.id},
        }

    def action_open_entries(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Entries of %s", self.name),
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [("ia_asset_id", "=", self.id)],
            "context": {"create": False},
        }

    def _ia_dispose(self, day, sale_lines=None, note=False, gain_account=None, loss_account=None):
        """Close the asset on `day`: depreciate up to that day, then one posted entry that takes the cost
        and the accumulated depreciation out, and books the sale price and the gain or the loss."""
        self.ensure_one()
        sale_lines = sale_lines or self.env["account.move.line"]
        if self.state != "open":
            raise UserError(_("Only a running asset can be sold or disposed of."))
        if day < self.start_date:
            raise UserError(_("Asset '%s' cannot be disposed of before its depreciation start.", self.name))
        posted_after = self.depreciation_move_ids.filtered(lambda m: m.state == "posted" and m.date > day)
        if posted_after:
            raise UserError(_(
                "Asset '%(asset)s' has depreciation posted after %(date)s. Reset those entries to draft first.",
                asset=self.name, date=format_date(self.env, day)))
        company = self.company_id
        currency = self.currency_id
        drafts = self.depreciation_move_ids.filtered(lambda m: m.state == "draft")
        self._ia_post(drafts.filtered(lambda m: m.date <= day))
        drafts.filtered(lambda m: m.date > day).with_context(force_delete=True).unlink()
        # the part of the last month up to the disposal day
        amount = currency.round(self._ia_cumulative(day) - self.depreciated_value)
        if currency.compare_amounts(amount, 0.0) > 0:
            self._ia_post(self.env["account.move"].create(self._ia_move_vals(day, amount)))

        sale_amount = -sum(sale_lines.mapped("balance"))
        accumulated = self.depreciated_value
        result = sale_amount + accumulated - self.original_value
        label = _("%(asset)s: disposal", asset=self.name)
        lines = [
            Command.create({"account_id": self.account_asset_id.id, "balance": -self.original_value, "name": label}),
            Command.create({"account_id": self.account_depreciation_id.id, "balance": accumulated, "name": label}),
        ]
        for line in sale_lines:
            lines.append(Command.create({"account_id": line.account_id.id, "balance": -line.balance, "name": label}))
        if not currency.is_zero(result):
            gain_account = gain_account or company.ia_asset_gain_account_id
            loss_account = loss_account or company.ia_asset_loss_account_id
            account = gain_account if result > 0 else loss_account
            if not account:
                raise UserError(_(
                    "Set the gain and loss accounts of the assets first: Accounting > Configuration > "
                    "Fixed Assets Setup."))
            lines.append(Command.create({"account_id": account.id, "balance": -result, "name": label}))
        move = self.env["account.move"].create(self._ia_move_vals(day, 0.0, "disposal", lines))
        self._ia_post(move)
        self.write({"state": "close", "disposal_date": day, "disposal_move_id": move.id,
                    "sale_line_ids": [Command.set(sale_lines.ids)], "disposal_note": note})
        # the amount in a left-to-right isolate: inside an Arabic sentence "13,096.77 SR" would read "SR 13,096.77"
        values = {"date": format_date(self.env, day),
                  "amount": "\u2066%s\u2069" % format_amount(self.env, abs(result), currency)}
        if not sale_lines:
            body = _("Scrapped on %(date)s with a loss of %(amount)s.", **values)
        elif currency.is_zero(result):
            body = _("Sold on %(date)s at its book value.", **values)
        elif result > 0:
            body = _("Sold on %(date)s with a gain of %(amount)s.", **values)
        else:
            body = _("Sold on %(date)s with a loss of %(amount)s.", **values)
        # _message_log: a note of the system, not a message of the user; Odoo 18's message_post refuses a user
        # without an email address (UserError "configure the sender's email address")
        self._message_log(body=body)
        return move
