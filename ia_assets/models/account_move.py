# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import Command, _, fields, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    ia_asset_id = fields.Many2one(
        "ia.asset", string="Fixed Asset", readonly=True, copy=False, index="btree_not_null", ondelete="set null",
        check_company=True)
    ia_asset_move_type = fields.Selection(
        [("depreciation", "Depreciation"), ("disposal", "Disposal")], string="Asset Entry", readonly=True,
        copy=False,
        help="Lets the cash flow statement tell the sale of an asset from its depreciation.")
    ia_asset_depreciation = fields.Monetary(
        string="Depreciation Amount", readonly=True, copy=False, currency_field="company_currency_id")
    ia_asset_ids = fields.Many2many(
        "ia.asset", compute="_compute_ia_asset_ids", string="Assets of this Bill")
    ia_asset_count = fields.Integer(compute="_compute_ia_asset_ids", string="Assets")

    def _compute_ia_asset_ids(self):
        # sudo: the bill form is open to Invoicing users, who cannot read assets; only ids and a count
        # come out, and the button that opens the assets is for the accounting groups
        assets = self.env["ia.asset"].sudo().search([("bill_line_id.move_id", "in", self.ids)]) if self.ids else \
            self.env["ia.asset"]
        by_move = assets.grouped(lambda a: a.bill_line_id.move_id.id)
        for move in self:
            ids = by_move.get(move.id, self.env["ia.asset"]).ids
            move.ia_asset_ids = [Command.set(ids)]
            move.ia_asset_count = len(ids)

    # ------------------------------------------------------------------ vendor bills
    def _post(self, soft=True):
        # _post, not action_post: bills posted by the auto-post cron or as recurring entries create assets too
        posted = super()._post(soft=soft)
        posted.filtered(lambda m: m.move_type == "in_invoice")._ia_create_assets_from_bill()
        return posted

    def _ia_create_assets_from_bill(self):
        # sudo: a user with Invoicing rights only may post the bill but has no right on the assets. The
        # assets are made from the lines of the bills just posted, in their company, nothing else.
        Asset = self.env["ia.asset"].sudo()
        Category = self.env["ia.asset.category"].sudo()
        existing = set(Asset.search([("bill_line_id", "in", self.line_ids.ids)]).bill_line_id.ids)
        for line in self.invoice_line_ids.filtered(lambda l: l.display_type == "product" and l.id not in existing):
            category = Category.search([
                ("company_id", "=", line.company_id.id), ("account_asset_id", "=", line.account_id.id),
                ("create_from_bill", "=", True),
            ], limit=1)
            if not category or line.company_currency_id.compare_amounts(line.balance, 0.0) <= 0:
                continue
            name = line.name or line.product_id.display_name or line.move_id.name
            units = int(line.quantity) if category.split_units and line.quantity > 1 \
                and line.quantity == int(line.quantity) else 1
            share = line.company_currency_id.round(line.balance / units)
            values = []
            for unit in range(units):
                # the last unit takes the rounding difference
                value = share if unit < units - 1 else line.balance - share * (units - 1)
                values.append({
                    "name": name if units == 1 else f"{name} ({unit + 1}/{units})",
                    "category_id": category.id,
                    "company_id": line.company_id.id,
                    "acquisition_date": line.move_id.invoice_date or line.move_id.date,
                    "original_value": value,
                    "bill_line_id": line.id,
                    "analytic_distribution": line.analytic_distribution,
                    "ownership_doc_type": "invoice",
                    "ownership_doc_ref": line.move_id.ref or line.move_id.name,
                })
            assets = Asset.create(values)
            for asset in assets:
                asset.message_post(body=_("Created from the vendor bill %s.", line.move_id._get_html_link()))
            if category.confirm_from_bill:
                for asset in assets:
                    try:
                        with self.env.cr.savepoint():
                            asset.action_confirm()
                    except UserError as error:
                        # a lock date, a missing account...: the bill is posted, the asset waits in draft
                        asset.message_post(body=_("Left in draft: %s", error))
        # ia_asset_ids has no dependency to trigger it: Odoo (18 at least) reads it while posting, before the assets
        # exist, and would keep that empty value in cache (ia_assets 18 lab, 2027-01-01)
        self.invalidate_recordset(["ia_asset_ids", "ia_asset_count"])

    def button_draft(self):
        self._ia_release_bill_assets()
        return super().button_draft()

    def button_cancel(self):
        self._ia_release_bill_assets()
        return super().button_cancel()

    def _ia_release_bill_assets(self):
        """A bill set back to draft or cancelled takes its assets with it, depreciation included (see
        ia.asset._ia_remove_depreciation). An asset already sold or scrapped stops it: that is a real event
        in the books, and the bill is corrected with a credit note."""
        # sudo: same reason as above; only the assets made from these bills
        assets = self.env["ia.asset"].sudo().search([("bill_line_id.move_id", "in", self.ids)])
        if not assets:
            return
        closed = assets.filtered(lambda a: a.state == "close")
        if closed:
            raise UserError(_(
                "These assets of the bill were already sold or disposed of: %s. The disposal is in the books: "
                "correct the bill with a credit note instead.", ", ".join(closed.mapped("name"))))
        assets._ia_remove_depreciation()
        assets.unlink()
        self.invalidate_recordset(["ia_asset_ids", "ia_asset_count"])

    def action_open_ia_assets(self):
        self.ensure_one()
        action = {
            "type": "ir.actions.act_window",
            "name": _("Assets"),
            "res_model": "ia.asset",
            "view_mode": "list,form",
            "domain": [("id", "in", self.ia_asset_ids.ids)],
            "context": {"create": False},
        }
        if len(self.ia_asset_ids) == 1:
            action.update({"view_mode": "form", "res_id": self.ia_asset_ids.id})
        return action
