# -*- coding: utf-8 -*-
# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import models, fields


class PosOrder(models.Model):
    _inherit = 'pos.order'

    pager_number = fields.Char(
        string="Pager Number",
        copy=False,
        help="Guest pager device number given to the customer, printed on the receipt"
    )
