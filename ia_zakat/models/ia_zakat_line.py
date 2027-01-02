# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .ia_zakat_return import SECTIONS

# a line of the books is made by the computation only, which writes it with sudo() (a context key is sent by any RPC
# caller, review of phase 3): a line created with a code by hand would look like a line of the books, and a
# duplicate code would survive the review, which reads the books again (review 2027-01-02)
COMPUTE_FIELDS = {"code", "return_id", "account_ids"}


class IaZakatLine(models.Model):
    """One line of the zakat worksheet: a line of the financial statements (read from the books) or a line
    the accountant adds, with the reason."""
    _name = "ia.zakat.line"
    _description = "Zakat Worksheet Line"
    _order = "section, sequence, id"

    return_id = fields.Many2one("ia.zakat.return", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="return_id.company_id", store=True)
    currency_id = fields.Many2one(related="return_id.currency_id")
    section = fields.Selection(SECTIONS, required=True)
    sequence = fields.Integer(default=100)
    code = fields.Char(readonly=True, help="The line of the financial statements this amount comes from.")
    name = fields.Char(string="Description", required=True, translate=True)
    amount = fields.Monetary(string="Amount")
    is_manual = fields.Boolean(compute="_compute_is_manual", store=True)
    reason = fields.Char(string="Reason", help="Why this amount is added: the article, the document, the account.")
    account_ids = fields.Many2many("account.account", string="Accounts", readonly=True)

    @api.depends("code")
    def _compute_is_manual(self):
        for line in self:
            line.is_manual = not line.code

    # "name" is required, so always written: a constraint runs on create only for the fields given (the
    # lab caught a manual line created without a reason, 2027-01-02)
    @api.constrains("code", "reason", "name", "amount")
    def _check_reason(self):
        for line in self:
            if not line.code and not (line.reason or "").strip():
                raise ValidationError(_("A line added by hand needs its reason (%s).", line.name))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._check_draft()
        if not self.env.su and lines.filtered(lambda l: l.code or l.account_ids):
            raise UserError(_("Only the computation adds lines read from the books; add a line by hand with the "
                              "reason."))
        return lines

    def write(self, vals):
        if not self.env.su:
            self._check_draft()
            if COMPUTE_FIELDS & set(vals):
                raise UserError(_("Only the computation adds lines read from the books; add a line by hand with the "
                                  "reason."))
            if self.filtered("code") and set(vals) - {"sequence"}:
                raise UserError(_("A line read from the books changes only when the return is computed again. "
                                  "Add a line by hand to correct it, with the reason."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft(self):
        if not self.env.su:
            self._check_draft()
            if self.filtered("code"):
                raise UserError(_("A line read from the books cannot be deleted."))

    def _check_draft(self):
        if any(line.return_id.state != "draft" for line in self):
            raise UserError(_("Reset the return to draft to change its worksheet."))

    def action_remove(self):
        """Delete a line added by hand (the lines read from the books stay: they change when computed again)."""
        self._check_draft()
        if self.filtered("code"):
            raise UserError(_("A line read from the books cannot be deleted."))
        self.unlink()

    def action_open_entries(self):
        """The journal items behind the line: balances at the end of the year, the profit or loss of the year."""
        self.ensure_one()
        ret = self.return_id
        domain = [("account_id", "in", self.account_ids.ids), ("parent_state", "=", "posted"),
                  ("company_id", "=", ret.company_id.id), ("date", "<=", ret.date_to)]
        if self.section == "adjustment":
            domain.append(("date", ">=", ret.date_from))
        return {
            "type": "ir.actions.act_window",
            "name": self.name,
            "res_model": "account.move.line",
            "view_mode": "list,form",
            "domain": domain,
            "context": {"search_default_group_by_account": 1},
        }
