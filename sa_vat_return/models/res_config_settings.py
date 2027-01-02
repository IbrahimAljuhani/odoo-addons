# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import api, fields, models

from .res_company import SETTINGS_GROUP


class ResConfigSettings(models.TransientModel):
    # _name is required with two parents: Odoo 17/18 would take the class name as a new model
    _name = "res.config.settings"
    _inherit = ["res.config.settings", "sa.vat.return.settings.mixin"]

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
