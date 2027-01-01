# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import api, models


class ReportIaFinancialStatements(models.AbstractModel):
    _name = "report.ia_financial_statements.report_ia_financial_statements"
    _description = "Financial Statements PDF"

    @api.model
    def _get_report_values(self, docids, data=None):
        Statement = self.env["ia.financial.statement"]
        options = Statement._fs_options((data or {}).get("options"))
        return {"report": Statement._fs_compute(options)}
