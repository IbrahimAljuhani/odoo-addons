# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Set up the asset categories from the chart of accounts: one category for each asset account, with
its own accumulated depreciation and expense accounts (never one set of accounts for all of them).

The Saudi chart of Odoo 20 (l10n_sa) links eight asset accounts to depreciation models of 3, 5, 10 and
30 years, but it has accumulated depreciation accounts for three of them only (furniture, computer
hardware, vehicles). For the others the wizard proposes a new account next to the asset account; it is
created only for the lines the user keeps.
"""
from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError

from ..models.ia_asset_category import TAX_GROUPS

# (asset account, accumulated depreciation account or None, code of the account to create when None,
#  expense account, months, income tax group, category name) - template ids of l10n_sa 20.0
SA_CATEGORIES = [
    ("sa_account_100110", "sa_account_111300", None, "sa_account_401007", 60, "3", "Motor Vehicles"),
    ("sa_account_100111", None, "110501", "sa_account_401008", 36, "3", "Vehicle Accessories"),
    ("sa_account_100108", "sa_account_110900", None, "sa_account_401006", 60, "5", "Furniture and Equipment"),
    ("sa_account_111000", "sa_account_111100", None, "sa_account_401001", 36, "3", "Computer Hardware"),
    ("sa_account_100109", None, "100201", "sa_account_401001", 36, "3", "Computer Software"),
    ("sa_account_100107", None, "110401", "sa_account_401004", 60, "3", "Machines and Tools"),
    ("sa_account_100106", None, "110301", "sa_account_401003", 120, "5", "Installations"),
    ("sa_account_100105", None, "110201", "sa_account_401002", 360, "1", "Buildings"),
    ("sa_account_100113", "sa_account_100119", None, "sa_account_423900", 60, "5", "Leasehold Improvements"),
    ("sa_account_100112", None, "111601", "sa_account_401005", 60, "5", "Other Property"),
]
SA_GAIN = "sa_account_500013"  # 510600 Other Income
SA_LOSS = "sa_account_400052"  # 440700 Loss On Fixed Assets Disposal


def _category_names(env):
    # spelled out so that they are exported to the translation files and created in the user's language;
    # env._ because a plain _() outside a method finds no language and returns the English name
    return {
        "Motor Vehicles": env._("Motor Vehicles"), "Vehicle Accessories": env._("Vehicle Accessories"),
        "Furniture and Equipment": env._("Furniture and Equipment"), "Computer Hardware": env._("Computer Hardware"),
        "Computer Software": env._("Computer Software"), "Machines and Tools": env._("Machines and Tools"),
        "Installations": env._("Installations"), "Buildings": env._("Buildings"),
        "Leasehold Improvements": env._("Leasehold Improvements"), "Other Property": env._("Other Property"),
    }


class IaAssetSetup(models.TransientModel):
    _name = "ia.asset.setup"
    _description = "Fixed Assets Setup"
    _check_company_auto = True

    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    journal_id = fields.Many2one(
        "account.journal", string="Journal", required=True, check_company=True,
        domain="[('type', '=', 'general')]",
        default=lambda self: self._default_journal())
    gain_account_id = fields.Many2one(
        "account.account", string="Gain on Sale of Assets", required=True, check_company=True)
    loss_account_id = fields.Many2one(
        "account.account", string="Loss on Disposal of Assets", required=True, check_company=True)
    line_ids = fields.One2many("ia.asset.setup.line", "wizard_id", string="Categories")
    note = fields.Text(readonly=True)

    @api.model
    def _default_journal(self):
        # the chart's Miscellaneous Operations journal: the Saudi chart adds Tax Adjustments with a lower sequence,
        # which a plain search of the first general journal would pick
        company = self.env.company
        journal = self.env["account.chart.template"].with_company(company).ref("general", raise_if_not_found=False)
        return journal or self.env["account.journal"].search(
            [("type", "=", "general"), *self.env["account.journal"]._check_company_domain(company)], limit=1)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        company = self.env.company
        Chart = self.env["account.chart.template"].with_company(company)
        ref = lambda xmlid: Chart.ref(xmlid, raise_if_not_found=False) or self.env["account.account"]  # noqa: E731
        res["gain_account_id"] = company.ia_asset_gain_account_id.id or ref(SA_GAIN).id
        res["loss_account_id"] = company.ia_asset_loss_account_id.id or ref(SA_LOSS).id
        taken = self.env["ia.asset.category"].with_context(active_test=False).search(
            [("company_id", "=", company.id)]).account_asset_id
        names = _category_names(self.env)
        lines = []
        for asset_x, depreciation_x, new_code, expense_x, months, group, name in SA_CATEGORIES:
            asset_account = ref(asset_x)
            if not asset_account or asset_account in taken:
                continue
            depreciation = ref(depreciation_x) if depreciation_x else self.env["account.account"]
            if not depreciation and new_code:
                # an account the user made already with that code
                depreciation = self.env["account.account"].with_company(company).search(
                    [("code", "=", new_code), *self.env["account.account"]._check_company_domain(company)], limit=1)
            lines.append(Command.create({
                "selected": True,
                "name": names[name],
                "account_asset_id": asset_account.id,
                "account_depreciation_id": depreciation.id,
                "new_depreciation_code": False if depreciation else new_code,
                "account_expense_id": ref(expense_x).id,
                "method_number": months,
                "tax_group": group,
            }))
        res["line_ids"] = lines
        if not lines:
            res["note"] = _("No asset account of the Saudi chart is left without a category. Add the lines "
                            "yourself, or create the categories one by one.")
        return res

    def action_apply(self):
        self.ensure_one()
        company = self.company_id
        # sudo: an accounting administrator without the Settings right may not write on the company; only
        # these two accounts, checked to belong to it (check_company), as Odoo's document layout wizard does
        company.sudo().write({"ia_asset_gain_account_id": self.gain_account_id.id,
                       "ia_asset_loss_account_id": self.loss_account_id.id})
        Account = self.env["account.account"].with_company(company)
        categories = self.env["ia.asset.category"]
        for line in self.line_ids.filtered("selected"):
            depreciation = line.account_depreciation_id
            if not depreciation:
                if not line.new_depreciation_code:
                    raise UserError(_("Give the accumulated depreciation account of '%s', or a code to create it.",
                                      line.name))
                depreciation = Account.create({
                    "code": line.new_depreciation_code,
                    "name": _("Accumulated Depreciation - %s", line.name),
                    "account_type": "asset_fixed",
                    "company_ids": [Command.set(company.ids)],
                })
            if not line.account_expense_id:
                raise UserError(_("Give the depreciation expense account of '%s'.", line.name))
            categories |= categories.create({
                "name": line.name,
                "company_id": company.id,
                "account_asset_id": line.account_asset_id.id,
                "account_depreciation_id": depreciation.id,
                "account_expense_id": line.account_expense_id.id,
                "journal_id": self.journal_id.id,
                "duration_mode": "months",
                "method_number": line.method_number,
                "tax_group": line.tax_group,
            })
        action = self.env["ir.actions.act_window"]._for_xml_id("ia_assets.ia_asset_category_action")
        if categories:
            action["domain"] = [("id", "in", categories.ids)]
        return action


class IaAssetSetupLine(models.TransientModel):
    _name = "ia.asset.setup.line"
    _description = "Fixed Assets Setup Line"

    wizard_id = fields.Many2one("ia.asset.setup", required=True, ondelete="cascade")
    company_id = fields.Many2one(related="wizard_id.company_id")
    selected = fields.Boolean(string="Create", default=True)
    name = fields.Char(string="Category", required=True)
    account_asset_id = fields.Many2one(
        "account.account", string="Asset Account", required=True,
        domain="[('company_ids', 'in', company_id)]")
    account_depreciation_id = fields.Many2one(
        "account.account", string="Accumulated Depreciation Account",
        domain="[('company_ids', 'in', company_id)]")
    new_depreciation_code = fields.Char(
        string="Or Create Account",
        help="The chart has no accumulated depreciation account for this asset account: one is created with "
             "this code.")
    account_expense_id = fields.Many2one(
        "account.account", string="Depreciation Expense Account",
        domain="[('company_ids', 'in', company_id)]")
    method_number = fields.Integer(string="Useful Life (Months)", default=60)
    tax_group = fields.Selection(TAX_GROUPS, string="Income Tax Group")
