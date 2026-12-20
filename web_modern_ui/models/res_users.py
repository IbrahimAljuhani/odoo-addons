# Copyright 2026 Ibrahim Aljuhani <info@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    # Shown in the user's own Preferences, so every user may read and change it.
    modern_ui_color_scheme = fields.Selection(
        related="res_users_settings_id.modern_ui_color_scheme",
        readonly=False,
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ["modern_ui_color_scheme"]

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + ["modern_ui_color_scheme"]
