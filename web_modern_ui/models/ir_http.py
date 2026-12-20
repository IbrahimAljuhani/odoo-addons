# Copyright 2026 Ibrahim Aljuhani <info@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _post_logout(cls):
        """Forget the dark mode choice on logout.

        The choice lives in a browser cookie, so without this the next person
        to sign in on the same browser would get it too.
        """
        super()._post_logout()
        request.future_response.set_cookie("color_scheme", max_age=0)

    def color_scheme(self):
        """Light or dark page, decided on the server in Odoo 19.

        Odoo Community always answers "light". Use the user's Appearance
        setting when it is Light or Dark; with "Same as the device", use the
        cookie the browser set from the device setting.
        """
        user = request.env.user if request else None
        if user and not user._is_public():
            setting = user.sudo().res_users_settings_id.modern_ui_color_scheme
            if setting in ("light", "dark"):
                return setting
        if request:
            scheme = request.httprequest.cookies.get("color_scheme")
            if scheme in ("light", "dark"):
                return scheme
        return super().color_scheme()
