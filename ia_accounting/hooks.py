# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Install and uninstall of the Accounting app.

The module changes records that belong to `account` (two group names, the administrator group,
the parents of the accounting menus). Odoo does not undo such changes when a module is
uninstalled, so the uninstall hook puts every one of them back as it was before the install.
"""
import json
import logging

from odoo import Command
from odoo.tools.translate import TranslationImporter, get_po_paths

_logger = logging.getLogger(__name__)

PARAM_PREVIOUS_USERS = "ia_accounting.previous_group_users"

# Groups whose name and place this module changes, with their values in `account`.
GROUPS = {
    "account.group_account_readonly": {
        "name": "Show Accounting Features - Readonly", "comment": False, "category_id": "base.module_category_hidden"},
    "account.group_account_user": {
        "name": "Show Full Accounting Features", "comment": False, "category_id": "base.module_category_hidden"},
}

# Menus moved under the Accounting app; their parent in `account`.
MENUS = (
    "account.menu_board_journal_1",
    "account.menu_finance_receivables",
    "account.menu_finance_payables",
    "account.menu_finance_entries",
    "account.menu_finance_reports",
    "account.menu_finance_configuration",
)
MENU_ROOT = "account.menu_finance"


def _load_translations(env, module, xmlids):
    """Load the translations of `xmlids` from `module`'s .po files, overwriting the current ones.

    Writing a translated field from XML changes its English value only: without this, Arabic users
    would still see the names Odoo gave these groups before.
    """
    importer = TranslationImporter(env.cr, verbose=False)
    for lang, _name in env["res.lang"].get_installed():
        if lang == "en_US":
            continue
        for po_path in get_po_paths(module, lang):
            importer.load_file(po_path, lang, xmlids=set(xmlids))
    # force: the card's xmlid base.module_<name> is noupdate, which plain overwrite skips
    importer.save(overwrite=True, force_overwrite=True)


def post_init_hook(env):
    """Remember who was in the two groups before, give the administrators the bookkeeper rights,
    and load the Arabic (and other) names of the groups."""
    previous = {xmlid: env.ref(xmlid).users.ids for xmlid in GROUPS}
    env["ir.config_parameter"].sudo().set_param(PARAM_PREVIOUS_USERS, json.dumps(previous))
    bookkeeper = env.ref("account.group_account_user")
    for xmlid in ("base.user_root", "base.user_admin"):
        user = env.ref(xmlid, raise_if_not_found=False)
        if user:
            bookkeeper.users = [Command.link(user.id)]
    # the groups, and the module's own card in Apps (its xmlid is noupdate)
    _load_translations(env, "ia_accounting", list(GROUPS) + ["base.module_ia_accounting"])


def uninstall_hook(env):
    """Put back what the module changed in `account`, before Odoo deletes the module's records."""
    root = env.ref(MENU_ROOT, raise_if_not_found=False)
    for xmlid in MENUS:
        menu = env.ref(xmlid, raise_if_not_found=False)
        if menu and root:
            menu.parent_id = root

    manager = env.ref("account.group_account_manager")
    bookkeeper = env.ref("account.group_account_user")
    manager.implied_ids = [Command.unlink(bookkeeper.id)]

    previous = json.loads(env["ir.config_parameter"].sudo().get_param(PARAM_PREVIOUS_USERS) or "{}")
    for xmlid, values in GROUPS.items():
        group = env.ref(xmlid)
        group.write(dict(values, category_id=env.ref(values["category_id"]).id,
                         users=[Command.set(previous.get(xmlid, []))]))
    env["ir.config_parameter"].sudo().search([("key", "=", PARAM_PREVIOUS_USERS)]).unlink()

    # Odoo's own translations of the two group names.
    _load_translations(env, "account", list(GROUPS))
    _logger.info("ia_accounting: account groups and menus restored")
