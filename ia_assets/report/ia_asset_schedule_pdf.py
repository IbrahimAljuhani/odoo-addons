# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import api, models


class ReportIaAssetSchedule(models.AbstractModel):
    _name = "report.ia_assets.report_ia_asset_schedule"
    _description = "Depreciation Schedule PDF"

    @api.model
    def _get_report_values(self, docids, data=None):
        wizard = self.env["ia.asset.schedule"].browse(docids)
        return {"report": wizard[:1]._ia_data()}
