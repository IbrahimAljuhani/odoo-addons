# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Fiscal Years and Year-End Closing",
    "summary": "Fiscal years, lock dates and the year-end closing entry (net income to retained earnings) for Odoo Community",
    "version": "18.0.1.0.1",
    "category": "Accounting/Accounting",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["account"],
    # Enterprise's Accounting (account_accountant) has its own fiscal years and closing: two of them would clash
    "excludes": ["account_accountant"],
    "data": [
        "security/ia_fiscal_year_security.xml",
        "security/ir.model.access.csv",
        "views/ia_fiscal_year_views.xml",
    ],
    "images": ["static/description/banner.png", "static/description/icon.png"],
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": False,
}
