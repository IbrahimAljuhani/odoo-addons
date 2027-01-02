# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    ia_zakat_separate_review = fields.Boolean(related="company_id.ia_zakat_separate_review", readonly=False)

    def action_ia_zakat_owners(self):
        """The partners and shareholders of the company in the settings."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Partners and shareholders"),
            "res_model": "ia.zakat.owner",
            "view_mode": "list",
            "views": [(self.env.ref("ia_zakat.ia_zakat_owner_view_list").id, "list")],
            "domain": [("company_id", "=", self.company_id.id), ("return_id", "=", False)],
            "context": {"default_company_id": self.company_id.id},
        }
