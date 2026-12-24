# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models

from .wht_lines import LINE_SELECTION


class ResPartner(models.Model):
    _inherit = "res.partner"

    # A non-resident supplier the company withholds tax on. The return then warns about payments
    # to this supplier made without withholding.
    sa_wht_type = fields.Selection(
        LINE_SELECTION, string="Withholding tax type",
        help="Type of payment to this non-resident supplier on the Saudi withholding tax return. "
             "The return warns about payments to the supplier without withholding.")
