# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Accounting Reports",
    "summary": "Trial Balance and General Ledger on screen, in PDF and in Excel, for Odoo Community",
    "version": "19.0.1.0.1",
    "category": "Accounting/Accounting",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["account"],
    "data": [
        "security/ir.model.access.csv",
        "report/ia_account_report_pdf.xml",
        "views/ia_account_report_menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ia_account_reports/static/src/report/*",
        ],
    },
    "images": ["static/description/banner.png", "static/description/icon.png"],
    "installable": True,
    "application": False,
}
