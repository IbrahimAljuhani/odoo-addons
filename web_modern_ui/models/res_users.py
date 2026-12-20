# Copyright 2026 Ibrahim Aljuhani <info@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    # Shown in My Preferences; every user may change their own choice.
    modern_ui_color_scheme = fields.Selection(
        related="res_users_settings_id.modern_ui_color_scheme",
        readonly=False,
        user_writeable=True,
    )
