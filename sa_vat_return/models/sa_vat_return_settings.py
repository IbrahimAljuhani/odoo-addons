# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models

from .res_company import (
    BASIS_HELP, BASIS_SELECTION, CARRY_HELP, CARRY_SELECTION, COMPANY_DEFAULTS, LIMIT_HELP, NEGATIVE_HELP,
    NEGATIVE_SELECTION, SETTINGS_GROUP, _check_settings_right,
)

GUIDE_URL = {"ar": "https://odoo.ia.sa/docs/sa-vat-return-settings/",
             "en": "https://odoo.ia.sa/en/docs/sa-vat-return-settings/"}


class SaVatReturnSettingsMixin(models.AbstractModel):
    """The buttons of the VAT return settings, on Odoo's Settings page and in the settings window
    of accounting managers. Both have a company_id."""
    _name = "sa.vat.return.settings.mixin"
    _description = "Saudi VAT Return settings buttons"

    def action_sa_vat_check_levels(self):
        self.company_id.sudo()._sa_vat_ensure_check_levels()
        can_manage = self.env.user.has_group(SETTINGS_GROUP)
        return {
            "type": "ir.actions.act_window",
            "name": _("Checks before filing"),
            "res_model": "sa.vat.return.check.level",
            "view_mode": "tree",
            "domain": [("company_id", "=", self.company_id.id)],
            "context": {"create": False, "delete": False, "edit": can_manage},
        }

    def action_sa_vat_settings_log(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Changes to the VAT return settings"),
            "res_model": "sa.vat.return.settings.log",
            "view_mode": "tree",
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


class SaVatReturnSettings(models.TransientModel):
    """The VAT return settings of the current company, for accounting managers (Accounting >
    Configuration): Odoo's Settings page opens only for Settings administrators. Members of the
    settings group change them; the others see them read-only. Saved on the company and logged,
    as from the Settings page."""
    _name = "sa.vat.return.settings"
    _inherit = ["sa.vat.return.settings.mixin"]
    _description = "Saudi VAT Return Settings"

    company_id = fields.Many2one(
        "res.company", string="Company", required=True, readonly=True, default=lambda self: self.env.company)
    sa_vat_correction_limit = fields.Float(string="Correction limit", help=LIMIT_HELP)
    sa_vat_correction_basis = fields.Selection(BASIS_SELECTION, string="Limit applies to", help=BASIS_HELP)
    sa_vat_carry_forward = fields.Selection(
        CARRY_SELECTION, string="VAT credit carried forward (box 15)", help=CARRY_HELP)
    sa_vat_negative_style = fields.Selection(NEGATIVE_SELECTION, string="Negative amounts", help=NEGATIVE_HELP)
    sa_vat_can_manage = fields.Boolean(string="Can manage VAT return settings", compute="_compute_sa_vat_can_manage")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        company = self.env.company
        res.update({name: company[name] for name in COMPANY_DEFAULTS if name in fields_list})
        return res

    @api.depends("company_id")
    @api.depends_context("uid")
    def _compute_sa_vat_can_manage(self):
        self.sa_vat_can_manage = self.env.user.has_group(SETTINGS_GROUP)

    def action_save(self):
        self.ensure_one()
        _check_settings_right(self.env)
        # sudo: only Settings administrators may write a company; the right to change these
        # settings was checked above, and the log still names the user. The record rule keeps
        # company_id among the user's companies.
        self.company_id.sudo().write({name: self[name] for name in COMPANY_DEFAULTS})
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"type": "success", "message": _("The VAT return settings are saved."),
                       "next": {"type": "ir.actions.act_window_close"}},
        }
