# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    ia_asset_gain_account_id = fields.Many2one(
        "account.account", string="Gain on Sale of Assets", check_company=True,
        help="Where the gain is booked when an asset is sold above its book value.")
    ia_asset_loss_account_id = fields.Many2one(
        "account.account", string="Loss on Disposal of Assets", check_company=True,
        help="Where the loss is booked when an asset is sold below its book value or scrapped.")
