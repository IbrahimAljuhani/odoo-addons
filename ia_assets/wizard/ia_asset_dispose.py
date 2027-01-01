# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class IaAssetDispose(models.TransientModel):
    _name = "ia.asset.dispose"
    _description = "Sell or Dispose of an Asset"
    _check_company_auto = True

    asset_id = fields.Many2one("ia.asset", string="Asset", required=True, ondelete="cascade", check_company=True)
    company_id = fields.Many2one(related="asset_id.company_id")
    currency_id = fields.Many2one(related="asset_id.currency_id")
    action = fields.Selection(
        [("sell", "Sell"), ("scrap", "Dispose of without a price")], string="Action", required=True,
        default="sell",
        help="Dispose of without a price: the asset is scrapped, lost or destroyed; its book value is a loss.")
    date = fields.Date(required=True, default=fields.Date.context_today)
    invoice_ids = fields.Many2many(
        "account.move", string="Customer Invoices", check_company=True,
        domain="[('move_type', '=', 'out_invoice'), ('state', '=', 'posted'), ('company_id', '=', company_id)]")
    sale_line_ids = fields.Many2many(
        "account.move.line", string="Sale Lines", compute="_compute_sale_line_ids", store=True, readonly=False,
        domain="[('move_id', 'in', invoice_ids), ('display_type', '=', 'product')]",
        help="The invoice lines that record the sale of this asset.")
    sale_amount = fields.Monetary(string="Sale Price", compute="_compute_sale_amount")
    book_value = fields.Monetary(related="asset_id.book_value", string="Book Value Today")
    # not related to the company: the web client sends every value of a new record, and an accountant
    # without the Settings right may not write on the company
    gain_account_id = fields.Many2one(
        "account.account", string="Gain on Sale of Assets", compute="_compute_accounts", store=True,
        readonly=False, check_company=True)
    loss_account_id = fields.Many2one(
        "account.account", string="Loss on Disposal of Assets", compute="_compute_accounts", store=True,
        readonly=False, check_company=True)
    note = fields.Text(string="Reason")

    @api.depends("asset_id")
    def _compute_accounts(self):
        for wizard in self:
            wizard.gain_account_id = wizard.company_id.ia_asset_gain_account_id
            wizard.loss_account_id = wizard.company_id.ia_asset_loss_account_id

    @api.depends("invoice_ids")
    def _compute_sale_line_ids(self):
        for wizard in self:
            wizard.sale_line_ids = wizard.invoice_ids.invoice_line_ids.filtered(
                lambda line: line.display_type == "product")

    @api.depends("sale_line_ids")
    def _compute_sale_amount(self):
        for wizard in self:
            wizard.sale_amount = -sum(wizard.sale_line_ids.mapped("balance"))

    def action_confirm(self):
        self.ensure_one()
        sale_lines = self.env["account.move.line"]
        if self.action == "sell":
            if not self.sale_line_ids:
                raise UserError(_("Choose the customer invoice and the lines of the sale."))
            sale_lines = self.sale_line_ids
            # the domain of the field is the client's only: an RPC call can pass any line
            if sale_lines.filtered(lambda line: line.move_id.move_type != "out_invoice"
                                   or line.move_id.state != "posted" or line.company_id != self.company_id):
                raise UserError(_("The sale lines must come from posted customer invoices of the asset's company."))
            other = self.env["ia.asset"].search([
                ("sale_line_ids", "in", sale_lines.ids), ("id", "!=", self.asset_id.id)])
            if other:
                raise UserError(_("These invoice lines already record the sale of %s.", ", ".join(other.mapped("name"))))
        company = self.company_id
        if not company.ia_asset_gain_account_id and not company.ia_asset_loss_account_id:
            # sudo: remember the first choice for the next disposals; only these two accounts of this
            # company (check_company), which Accounting > Fixed Assets Setup sets otherwise
            company.sudo().write({"ia_asset_gain_account_id": self.gain_account_id.id,
                                  "ia_asset_loss_account_id": self.loss_account_id.id})
        self.asset_id._ia_dispose(self.date, sale_lines, self.note, self.gain_account_id, self.loss_account_id)
        return {"type": "ir.actions.act_window_close"}
