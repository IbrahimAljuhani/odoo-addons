# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import http
from odoo.http import request
from odoo.http.stream import content_disposition  # 20.0: no longer re-exported by odoo.http


class SaVatReturnController(http.Controller):

    @http.route("/sa_vat_return/xlsx/<int:return_id>", type="http", auth="user")
    def export_xlsx(self, return_id, **kwargs):
        # search() applies the access rights and the multi-company rule of the user.
        vat_return = request.env["sa.vat.return"].search([("id", "=", return_id)])
        if not vat_return:
            raise request.not_found()
        # The session may carry another language (set at login, or by the website's frontend
        # language); the working paper follows the user's own language, as the form does.
        vat_return = vat_return.with_context(lang=request.env.user.lang)
        content = vat_return._xlsx_content()
        return request.make_response(content, headers=[
            ("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("Content-Disposition", content_disposition(vat_return._xlsx_filename())),
        ])
