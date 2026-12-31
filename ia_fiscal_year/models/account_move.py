# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    ia_is_closing = fields.Boolean(
        string="Year-End Closing Entry", readonly=True, copy=False, index=True,
        help="Set on the year-end closing entry and on its reversal. Reports leave these entries out "
             "of the year's income and expenses, or the closed year would show a zero profit.")
