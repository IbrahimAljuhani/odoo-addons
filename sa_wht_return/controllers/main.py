# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import http
from odoo.http import request
from odoo.http.stream import content_disposition  # 20.0: no longer re-exported by odoo.http


class SaWhtReturnController(http.Controller):

    @http.route("/sa_wht_return/xlsx/<int:return_id>", type="http", auth="user")
    def export_xlsx(self, return_id, **kwargs):
        # search() applies the access rights and the multi-company rule of the user.
        wht_return = request.env["sa.wht.return"].search([("id", "=", return_id)])
        if not wht_return:
            raise request.not_found()
        wht_return = wht_return.with_context(lang=request.env.user.lang)
        content = wht_return._xlsx_content()
        return request.make_response(content, headers=[
            ("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("Content-Disposition", content_disposition(wht_return._xlsx_filename())),
        ])
