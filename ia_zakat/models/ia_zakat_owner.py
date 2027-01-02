# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

CATEGORIES = [
    ("zakat", "Subject to zakat"),
    ("income_tax", "Subject to income tax"),
]
CATEGORY_HELP = (
    "Subject to zakat: a Saudi partner or shareholder, or a citizen of a GCC country (treated as Saudi), a government "
    "body, and in a company listed on the Saudi market the traded shares of non-Saudi shareholders (art. 3). "
    "Subject to income tax: a non-Saudi partner, the non-Saudi founders of a listed company, and a person working in "
    "the production of oil and hydrocarbons outside a listed company (art. 6).")


class IaZakatOwner(models.Model):
    """A partner or shareholder and its share: the list of the company (no return), or the ownership at the end of
    the year kept on a return (art. 13/4: the shares at the end of the zakat year, whatever they were during it)."""
    _name = "ia.zakat.owner"
    _description = "Zakat Partner or Shareholder"
    _order = "sequence, id"
    _check_company_auto = True

    company_id = fields.Many2one("res.company", required=True, index=True, default=lambda self: self.env.company)
    return_id = fields.Many2one("ia.zakat.return", ondelete="cascade", index=True, check_company=True)
    sequence = fields.Integer(default=10)
    # copy=True: Odoo 20 adds "(copy)" to a copied `name` otherwise (a copied return keeps its owners' names)
    name = fields.Char(string="Partner or shareholder", required=True, copy=True)
    partner_id = fields.Many2one("res.partner", string="Contact", check_company=True)
    category = fields.Selection(CATEGORIES, string="Category", required=True, default="zakat", help=CATEGORY_HELP)
    share = fields.Float(string="Share (%)", digits=(16, 4), required=True)

    @api.constrains("share")
    def _check_share(self):
        for owner in self:
            if not 0 < owner.share <= 100:
                raise ValidationError(_("A share is a percentage above 0 and at most 100 (%s).", owner.name))

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        if self.partner_id and not self.name:
            self.name = self.partner_id.name

    @api.model_create_multi
    def create(self, vals_list):
        owners = super().create(vals_list)
        owners._check_draft()
        return owners

    def write(self, vals):
        # a line of the company list never becomes a line of a return, nor the reverse, nor moves to another company
        if {"return_id", "company_id"} & set(vals):
            raise UserError(_("A share stays in its list: add a new line instead."))
        self._check_draft()
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft(self):
        self._check_draft()

    def _check_draft(self):
        if any(owner.return_id and owner.return_id.state != "draft" for owner in self):
            raise UserError(_("Reset the return to draft to change its ownership."))
