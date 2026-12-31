# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The Accounting app: groups shown with their names, menus under the app, clean uninstall."""
import json

from odoo.tests import TransactionCase, new_test_user, tagged

from ..hooks import GROUPS, MENU_ROOT, MENUS, PARAM_PREVIOUS_USERS, uninstall_hook


@tagged("post_install", "-at_install")
class TestIaAccounting(TransactionCase):

    def test_groups_are_shown_under_accounting(self):
        category = self.env.ref("base.module_category_accounting_accounting")
        readonly = self.env.ref("account.group_account_readonly")
        bookkeeper = self.env.ref("account.group_account_user")
        self.assertEqual(readonly.category_id, category)
        self.assertEqual(bookkeeper.category_id, category)
        self.assertEqual(readonly.with_context(lang="en_US").name, "Read-only")
        self.assertEqual(bookkeeper.with_context(lang="en_US").name, "Bookkeeper")

    def test_manager_sees_the_full_accounting(self):
        manager = new_test_user(self.env, login="ia_acc_manager", groups="account.group_account_manager")
        self.assertTrue(manager.has_group("account.group_account_user"))
        self.assertTrue(manager.has_group("account.group_account_readonly"))
        billing = new_test_user(self.env, login="ia_acc_billing", groups="account.group_account_invoice")
        self.assertFalse(billing.has_group("account.group_account_user"))

    def test_bookkeeper_moved_to_readonly_gets_no_billing(self):
        """Odoo 18 stores implied groups: without our fix the hidden Basic group stays and brings Billing."""
        from odoo.addons.base.models.res_users import name_selection_groups
        readonly = self.env.ref("account.group_account_readonly")
        user = new_test_user(self.env, login="ia_acc_book", groups="account.group_account_user")
        self.assertTrue(user.has_group("account.group_account_basic"))
        groups = self.env["res.groups"].search([("category_id", "=", readonly.category_id.id)])
        user.write({name_selection_groups(groups.ids): readonly.id})
        self.assertTrue(user.has_group("account.group_account_readonly"))
        self.assertFalse(user.has_group("account.group_account_basic"))
        self.assertFalse(user.has_group("account.group_account_invoice"))
        self.assertFalse(user.has_group("account.group_account_user"))

    def test_admin_is_bookkeeper(self):
        self.assertTrue(self.env.ref("base.user_admin").has_group("account.group_account_user"))

    def test_menus_under_the_app(self):
        root = self.env.ref("ia_accounting.menu_accounting")
        for xmlid in MENUS:
            self.assertEqual(self.env.ref(xmlid).parent_id, root, xmlid)
        self.assertFalse(self.env.ref(MENU_ROOT).child_id, "the Invoicing root is left empty, so Odoo hides it")
        visible = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin"))._visible_menu_ids()
        self.assertIn(root.id, visible)
        self.assertNotIn(self.env.ref(MENU_ROOT).id, visible)

    def test_previous_members_remembered(self):
        previous = json.loads(self.env["ir.config_parameter"].sudo().get_param(PARAM_PREVIOUS_USERS))
        self.assertEqual(set(previous), set(GROUPS))

    def test_uninstall_hook_restores_account(self):
        uninstall_hook(self.env)
        root = self.env.ref(MENU_ROOT)
        for xmlid in MENUS:
            self.assertEqual(self.env.ref(xmlid).parent_id, root, xmlid)
        readonly = self.env.ref("account.group_account_readonly").with_context(lang="en_US")
        bookkeeper = self.env.ref("account.group_account_user").with_context(lang="en_US")
        self.assertEqual(readonly.name, GROUPS["account.group_account_readonly"]["name"])
        self.assertEqual(bookkeeper.name, GROUPS["account.group_account_user"]["name"])
        hidden = self.env.ref("base.module_category_hidden")
        self.assertEqual(readonly.category_id, hidden)
        self.assertEqual(bookkeeper.category_id, hidden)
        self.assertNotIn(bookkeeper, self.env.ref("account.group_account_manager").implied_ids)
        self.assertFalse(self.env["ir.config_parameter"].sudo().get_param(PARAM_PREVIOUS_USERS))
