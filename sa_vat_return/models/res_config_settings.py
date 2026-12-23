# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models

from .res_company import SETTINGS_GROUP

GUIDE_URL = {"ar": "https://odoo.ia.sa/docs/sa-vat-return-settings/",
             "en": "https://odoo.ia.sa/en/docs/sa-vat-return-settings/"}


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    sa_vat_correction_limit = fields.Float(related="company_id.sa_vat_correction_limit", readonly=False)
    sa_vat_correction_basis = fields.Selection(related="company_id.sa_vat_correction_basis", readonly=False)
    sa_vat_carry_forward = fields.Selection(related="company_id.sa_vat_carry_forward", readonly=False)
    sa_vat_negative_style = fields.Selection(related="company_id.sa_vat_negative_style", readonly=False)
    sa_vat_can_manage = fields.Boolean(string="Can manage VAT return settings", compute="_compute_sa_vat_can_manage")

    # depends on company_id too: the first onchange of the settings form (how the web client opens
    # it) only recomputes fields whose dependencies got a value; a field depending on nothing but
    # the user would stay False there.
    @api.depends("company_id")
    @api.depends_context("uid")
    def _compute_sa_vat_can_manage(self):
        self.sa_vat_can_manage = self.env.user.has_group(SETTINGS_GROUP)

    def action_sa_vat_check_levels(self):
        self.company_id.sudo()._sa_vat_ensure_check_levels()
        can_manage = self.env.user.has_group(SETTINGS_GROUP)
        return {
            "type": "ir.actions.act_window",
            "name": _("Checks before filing"),
            "res_model": "sa.vat.return.check.level",
            "view_mode": "list",
            "domain": [("company_id", "=", self.company_id.id)],
            "context": {"create": False, "delete": False, "edit": can_manage},
        }

    def action_sa_vat_settings_log(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Changes to the VAT return settings"),
            "res_model": "sa.vat.return.settings.log",
            "view_mode": "list",
            "domain": [("company_id", "=", self.company_id.id)],
            "context": {"create": False, "delete": False, "edit": False},
        }

    def action_sa_vat_restore_defaults(self):
        self.company_id._sa_vat_restore_defaults()
        return {"type": "ir.actions.client", "tag": "reload"}

    def action_sa_vat_settings_guide(self):
        lang = "ar" if (self.env.lang or "").startswith("ar") else "en"
        return {"type": "ir.actions.act_url", "url": GUIDE_URL[lang], "target": "new"}

    def action_sa_vat_ai_export(self):
        export = self.env["sa.vat.return.ai.export"].create({"company_id": self.company_id.id})
        return {
            "type": "ir.actions.act_window",
            "name": _("Copy for an AI assistant"),
            "res_model": "sa.vat.return.ai.export",
            "res_id": export.id,
            "view_mode": "form",
            "target": "new",
        }
