# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The form of the ZATCA e-service: the 13 types of payment, the monthly total, the late fine and
the total due, with the schedule of payments of each type (what the portal asks to attach).

Odoo's 8 lines stay in their own tab: they match Odoo's report and the journal entries, and both
give the same monthly total.
"""
import math
from collections import defaultdict

from odoo import _, api, fields, models

from .wht_lines import LATE_FINE_RATE, LINE_DEFAULT_PORTAL, PORTAL_SELECTION, PORTAL_TYPES, portal_rate


class SaWhtReturn(models.Model):
    _inherit = "sa.wht.return"

    portal_ids = fields.One2many("sa.wht.return.portal", "return_id", string="ZATCA Form", copy=False)
    portal_tax = fields.Monetary(
        string="Monthly total", compute="_compute_portal_tax", store=True,
        help="Total of the tax of the 13 types of payment, as on the ZATCA form.")
    late_fine = fields.Monetary(
        string="Late payment fine (estimate)", compute="_compute_late_fine",
        help="1% of the tax for every 30 days after the due date, up to the filing date (or today while "
             "the return is not filed). An estimate: ZATCA assesses the fine.")
    total_due = fields.Monetary(string="Total tax and fine due", compute="_compute_late_fine")
    sadad_number = fields.Char(
        string="SADAD Bill Number", copy=False, tracking=True,
        help="The SADAD bill ZATCA issues once the return is filed, to pay the tax.")

    @api.depends("portal_ids.tax")
    def _compute_portal_tax(self):
        for rec in self:
            rec.portal_tax = sum(rec.portal_ids.mapped("tax"))

    def _late_fine_on(self, day):
        """The fine on `day`: 1% of the tax for every 30 days (or part of them) after the due date."""
        self.ensure_one()
        if not self.date_due or not day or day <= self.date_due:
            return 0.0
        periods = math.ceil((day - self.date_due).days / 30)
        return self.currency_id.round(self.portal_tax * LATE_FINE_RATE * periods)

    @api.depends("portal_tax", "date_due", "state", "filed_date")
    def _compute_late_fine(self):
        today = fields.Date.context_today(self)
        for rec in self:
            day = rec.filed_date if rec.state == "filed" else today
            rec.late_fine = rec._late_fine_on(day)
            rec.total_due = rec.portal_tax + rec.late_fine

    def _portal_commands(self, amounts):
        """{(portal type, "base" or "tax"): amount} -> the commands writing the 13 rows."""
        self.ensure_one()
        round_ = self.currency_id.round
        commands = [fields.Command.clear()]
        for seq, ptype in enumerate(PORTAL_TYPES, start=1):
            commands.append(fields.Command.create({
                "sequence": seq, "portal_type": ptype,
                "base": round_(amounts.get((ptype, "base"), 0.0)),
                "tax": round_(amounts.get((ptype, "tax"), 0.0)),
            }))
        return commands

    def _portal_from_items(self):
        """Build the form from the payments annex: for returns made before 1.1.0, which have no
        form and must not be read again from the books (a filed return keeps its figures)."""
        for rec in self:
            amounts = defaultdict(float)
            for item in rec.item_ids:
                ptype = item.portal_type or LINE_DEFAULT_PORTAL.get(item.code)
                amounts[(ptype, "base")] += item.base
                amounts[(ptype, "tax")] += item.tax
            rec.portal_ids = rec._portal_commands(amounts)


class SaWhtReturnPortal(models.Model):
    _name = "sa.wht.return.portal"
    _description = "Saudi Withholding Tax Return Form Row"
    _order = "sequence, id"

    return_id = fields.Many2one("sa.wht.return", string="Withholding Tax Return", required=True,
                                ondelete="cascade", index=True)
    currency_id = fields.Many2one(related="return_id.currency_id", string="Currency")
    sequence = fields.Integer(string="Sequence")
    portal_type = fields.Selection(PORTAL_SELECTION, string="Type of payment", required=True, readonly=True)
    rate = fields.Float(string="Rate (%)", compute="_compute_rate", digits=(3, 0))
    applies = fields.Boolean(string="Applies", compute="_compute_applies",
                             help="Applies when the month has payments of this type.")
    base = fields.Monetary(string="Total payment", readonly=True)
    tax = fields.Monetary(string="Withholding amount", readonly=True)

    @api.depends("portal_type")
    def _compute_rate(self):
        for row in self:
            row.rate = portal_rate(row.portal_type) if row.portal_type else 0.0

    @api.depends("base", "tax")
    def _compute_applies(self):
        for row in self:
            row.applies = not (row.currency_id.is_zero(row.base) and row.currency_id.is_zero(row.tax))

    def action_open_items(self):
        """The schedule of this type: the payments behind the row."""
        self.ensure_one()
        label = dict(self._fields["portal_type"]._description_selection(self.env)).get(self.portal_type)
        return {
            "type": "ir.actions.act_window",
            "name": _("Schedule: %s", label),
            "res_model": "sa.wht.return.item",
            "view_mode": "list",
            "views": [(self.env.ref("sa_wht_return.sa_wht_return_item_view_list").id, "list")],
            "domain": [("return_id", "=", self.return_id.id), ("portal_type", "=", self.portal_type)],
            "context": {"create": False, "edit": False, "delete": False},
        }
