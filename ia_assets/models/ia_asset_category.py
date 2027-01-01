# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Income Tax Law, article 17 (b): the five depreciation groups and their yearly rates. Stored on the
# categories and assets now, used by the yearly tax depreciation table of a later version.
TAX_GROUPS = [
    ("1", "1. Fixed buildings (5%)"),
    ("2", "2. Movable industrial and agricultural buildings (10%)"),
    ("3", "3. Factories, machines, equipment, software and vehicles (25%)"),
    ("4", "4. Geological survey, drilling and field development (20%)"),
    ("5", "5. All other assets: furniture, aircraft, ships, goodwill (10%)"),
]
DURATION_MODES = [("months", "Useful Life"), ("rate", "Yearly Rate")]


class IaAssetCategory(models.Model):
    _name = "ia.asset.category"
    _description = "Asset Category"
    _inherit = ["mail.thread"]
    _order = "sequence, name, id"
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True)
    account_asset_id = fields.Many2one(
        "account.account", string="Asset Account", required=True, check_company=True, tracking=True,
        help="Where the cost of the assets is booked; vendor bill lines on this account can create the assets.")
    account_depreciation_id = fields.Many2one(
        "account.account", string="Accumulated Depreciation Account", required=True, check_company=True,
        tracking=True)
    account_expense_id = fields.Many2one(
        "account.account", string="Depreciation Expense Account", required=True, check_company=True,
        tracking=True)
    journal_id = fields.Many2one(
        "account.journal", string="Journal", required=True, check_company=True, tracking=True,
        domain="[('type', '=', 'general')]",
        default=lambda self: self.env["account.journal"].search(
            [("type", "=", "general"), *self.env["account.journal"]._check_company_domain(self.env.company)],
            limit=1))
    duration_mode = fields.Selection(
        DURATION_MODES, string="Depreciate By", required=True, default="months", tracking=True)
    method_number = fields.Integer(
        string="Useful Life (Months)", default=60, tracking=True,
        help="Number of months over which the assets are depreciated.")
    method_rate = fields.Float(
        string="Yearly Rate (%)", digits=(5, 2), tracking=True,
        help="Share of the cost depreciated each year: 25% depreciates over 4 years.")
    tax_group = fields.Selection(
        TAX_GROUPS, string="Income Tax Group", tracking=True,
        help="Depreciation group of the Income Tax Law (article 17). Only companies with a non-Saudi partner "
             "pay income tax; the yearly tax depreciation table comes in a later version.")
    create_from_bill = fields.Boolean(
        string="Create Assets from Vendor Bills", default=True,
        help="A posted vendor bill line booked on the asset account of this category creates an asset.")
    confirm_from_bill = fields.Boolean(
        string="Confirm Them at Once", default=True,
        help="Off: the assets created from bills stay in draft, to be checked and confirmed.")
    split_units = fields.Boolean(
        string="One Asset per Unit",
        help="A bill line of 3 units creates 3 assets instead of one.")
    asset_count = fields.Integer(compute="_compute_asset_count", string="Assets")

    @api.depends_context("company")
    def _compute_asset_count(self):
        counts = dict(self.env["ia.asset"]._read_group(
            [("category_id", "in", self.ids)], ["category_id"], ["__count"]))
        for category in self:
            category.asset_count = counts.get(category, 0)

    @api.constrains("duration_mode", "method_number", "method_rate")
    def _check_duration(self):
        for category in self:
            if category.duration_mode == "months" and category.method_number <= 0:
                raise ValidationError(_("The useful life of category '%s' must be at least one month.", category.name))
            if category.duration_mode == "rate" and not 0 < category.method_rate <= 100:
                raise ValidationError(_("The yearly rate of category '%s' must be above 0 and at most 100%%.",
                                        category.name))

    @api.constrains("account_asset_id", "create_from_bill", "company_id", "active")
    def _check_one_bill_category(self):
        """A bill line finds its category by its account: two would be a guess."""
        for category in self.filtered(lambda c: c.create_from_bill and c.active):
            if self.search_count([
                ("id", "!=", category.id), ("company_id", "=", category.company_id.id),
                ("account_asset_id", "=", category.account_asset_id.id), ("create_from_bill", "=", True),
            ]):
                raise ValidationError(_(
                    "Another category already creates assets from the bills booked on %s. "
                    "Only one category per account can do it.", category.account_asset_id.display_name))

    def _ia_months(self):
        self.ensure_one()
        return _months(self.duration_mode, self.method_number, self.method_rate)

    def action_open_assets(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("ia_assets.ia_asset_action")
        action["domain"] = [("category_id", "=", self.id)]
        action["context"] = {"default_category_id": self.id}
        return action


def _months(mode, number, rate):
    """Months of depreciation: a yearly rate of 25% is 48 months, 15% is 80 months."""
    if mode == "rate":
        return max(round(1200.0 / rate), 1) if rate else 0
    return number
