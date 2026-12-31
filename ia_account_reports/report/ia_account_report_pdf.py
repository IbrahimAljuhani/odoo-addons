# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import api, models


class ReportIaTrialBalance(models.AbstractModel):
    """One report name per print action: Odoo finds the action, and so the name of the downloaded
    file, by report_name."""
    _name = "report.ia_account_reports.report_ia_trial_balance"
    _description = "Trial Balance PDF"

    @api.model
    def _get_report_values(self, docids, data=None):
        Report = self.env["ia.account.report"]
        options = Report._ia_options((data or {}).get("options"))
        return {"report": Report._ia_compute(options, line_limit=None)}


class ReportIaGeneralLedger(models.AbstractModel):
    _name = "report.ia_account_reports.report_ia_general_ledger"
    _inherit = "report.ia_account_reports.report_ia_trial_balance"
    _description = "General Ledger PDF"
