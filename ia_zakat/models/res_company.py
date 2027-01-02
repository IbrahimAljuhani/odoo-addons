# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    ia_zakat_separate_review = fields.Boolean(
        string="Zakat return reviewed by another person", default=True,
        help="The accounting manager who reviews a zakat return must not be the one who computed it.")
