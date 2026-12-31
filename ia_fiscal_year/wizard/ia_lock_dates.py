# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models
from odoo.exceptions import UserError

LOCK_FIELDS = ("fiscalyear_lock_date", "tax_lock_date", "sale_lock_date", "purchase_lock_date", "hard_lock_date")


class IaLockDates(models.TransientModel):
    """A screen for the lock dates Odoo Community keeps on the company but does not show."""

    _name = "ia.lock.dates"
    _description = "Lock Dates"

    company_id = fields.Many2one("res.company", required=True, readonly=True,
                                 default=lambda self: self.env.company)
    fiscalyear_lock_date = fields.Date(
        string="Global Lock Date",
        help="No entry on or before this date, except by users given an exception.")
    tax_lock_date = fields.Date(
        string="Tax Return Lock Date",
        help="No entry with taxes on or before this date: set it once the VAT return of the period is filed.")
    sale_lock_date = fields.Date(string="Sales Lock Date")
    purchase_lock_date = fields.Date(string="Purchase Lock Date")
    hard_lock_date = fields.Date(
        string="Hard Lock Date",
        help="Final and irreversible: no entry on or before this date, no exception, and the date can never go back.")
    current_hard_lock_date = fields.Date(related="company_id.hard_lock_date", string="Current Hard Lock Date")
    confirm_hard_lock = fields.Boolean(
        string="I understand that the hard lock date can never be removed or moved back")

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        company = self.env["res.company"].browse(values.get("company_id")) or self.env.company
        for name in LOCK_FIELDS:
            values.setdefault(name, company[name])
        return values

    def action_save(self):
        self.ensure_one()
        company = self.company_id
        changes = {name: self[name] for name in LOCK_FIELDS if self[name] != company[name]}
        if not changes:
            return {"type": "ir.actions.act_window_close"}
        if "hard_lock_date" in changes and not self.confirm_hard_lock:
            raise UserError(_(
                "The hard lock date is final: tick 'I understand that the hard lock date can never be "
                "removed or moved back' to save it."))
        self.env["ia.fiscal.year"]._write_lock_dates(company, changes)
        return {"type": "ir.actions.act_window_close"}
