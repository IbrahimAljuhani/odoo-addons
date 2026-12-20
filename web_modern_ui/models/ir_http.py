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
