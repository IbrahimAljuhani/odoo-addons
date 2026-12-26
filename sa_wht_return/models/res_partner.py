# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models

from .wht_lines import PORTAL_SELECTION


class ResPartner(models.Model):
    _inherit = "res.partner"

    # A non-resident supplier the company withholds tax on. The return then warns about payments
    # to this supplier made without withholding.
    sa_wht_type = fields.Selection(
        PORTAL_SELECTION, string="Withholding tax type",
        help="Type of payment to this non-resident supplier on the ZATCA withholding tax form. Odoo has one "
             "withholding tax for several types (air or maritime freight...): this type puts the payment in "
             "its row of the form. The return also warns about payments to the supplier without withholding.")
