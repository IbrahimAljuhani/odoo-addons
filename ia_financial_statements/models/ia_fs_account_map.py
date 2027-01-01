# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from . import statement_lines as sl


class IaFsAccountMap(models.Model):
    """The accountant's own choice of statement line for an account.

    Accounts without a record here follow the default map of the chart (template id and code must
    both match), then their account type; see ia.financial.statement._fs_account_lines.
    """
    _name = "ia.fs.account.map"
    _description = "Financial Statements Account Mapping"
    _order = "company_id, account_id"
    _check_company_auto = True

    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    account_id = fields.Many2one("account.account", string="Account", required=True, ondelete="cascade",
                                 check_company=True, domain="[('account_type', '!=', 'off_balance')]")
    account_type = fields.Selection(related="account_id.account_type")
    line = fields.Selection(selection="_selection_line", string="Statement Line", required=True)

    _account_unique = models.Constraint(
        "UNIQUE(company_id, account_id)",
        "An account can be mapped only once in each company.",
    )

    @api.model
    def _selection_line(self):
        return [(code, self.env._(label)) for code, label in sl.map_selection()]

    @api.constrains("account_id", "line")
    def _check_line_fits_account(self):
        for record in self:
            pl_account = record.account_id.internal_group in ("income", "expense")
            if pl_account and record.line not in sl.PL_TARGETS:
                raise ValidationError(_("The account %s is an income or expense account: map it to a line of the "
                                        "statement of profit or loss.", record.account_id.display_name))
            if not pl_account and record.line not in sl.BS_TARGETS:
                raise ValidationError(_("The account %s is a balance sheet account: map it to a line of the "
                                        "statement of financial position, other comprehensive income or "
                                        "dividends.", record.account_id.display_name))
