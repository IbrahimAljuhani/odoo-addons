# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class ResUsersSettings(models.Model):
    _inherit = "res.users.settings"

    # The xmlids of the apps, in the order the user arranged them on the home menu.
    modern_ui_app_order = fields.Json(string="Home Menu App Order", readonly=True)

    # Light or dark interface. "device" follows the setting of the device in use.
    modern_ui_color_scheme = fields.Selection(
        [("device", "Same as the device"), ("light", "Light"), ("dark", "Dark")],
        string="Appearance",
        default="device",
        required=True,
    )
