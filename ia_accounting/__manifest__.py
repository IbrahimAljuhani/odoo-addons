# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Accounting",
    "summary": "Full accounting in Odoo Community: the Accounting app, the Bookkeeper and Read-only access groups, and every accounting menu",
    "version": "19.0.1.0.0",
    "category": "Accounting/Accounting",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["account"],
    "data": [
        "security/ia_accounting_security.xml",
        "views/ia_accounting_menus.xml",
    ],
    "images": ["static/description/banner.gif", "static/description/banner.png", "static/description/icon.png"],
    "excludes": ["accountant", "om_account_accountant"],
    "post_init_hook": "post_init_hook",
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": True,
}
