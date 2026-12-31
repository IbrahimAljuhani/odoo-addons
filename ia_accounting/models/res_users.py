# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import models
from odoo.addons.base.models.res_users import get_selection_groups, is_selection_groups


class ResUsers(models.Model):
    _inherit = "res.users"

    def _remove_reified_groups(self, values):
        """Odoo 18 keeps the groups a user received through another group. A Bookkeeper moved to
        Read-only would keep the hidden "Basic" group, which implies Billing: Odoo then warns and
        gives Billing as well. When the Accounting choice changes, drop "Basic" too, unless the new
        choice brings it back (Bookkeeper, Administrator). Not needed on 19 and 20, which do not
        store implied groups."""
        result = super()._remove_reified_groups(values)
        basic = self.env.ref("account.group_account_basic", raise_if_not_found=False)
        readonly = self.env.ref("account.group_account_readonly", raise_if_not_found=False)
        if not basic or not readonly or "groups_id" not in result:
            return result
        for key, val in values.items():
            if is_selection_groups(key) and readonly.id in get_selection_groups(key):
                chosen = self.env["res.groups"].sudo().browse(val or [])
                if basic not in chosen | chosen.trans_implied_ids:
                    result["groups_id"] = list(result["groups_id"]) + [(3, basic.id)]
        return result
