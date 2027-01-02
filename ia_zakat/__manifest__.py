# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Zakat Return",
    "summary": "Zakat base of a Saudi company from its financial statements: worksheet, limits, rate by days, provision",
    "version": "18.0.1.0.0",
    "category": "Accounting/Localizations",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["ia_financial_statements"],
    "data": [
        "security/ir.model.access.csv",
        "security/ia_zakat_security.xml",
        "views/ia_zakat_return_views.xml",
        "views/res_config_settings_views.xml",
        "report/ia_zakat_worksheet_pdf.xml",
    ],
    "images": ["static/description/banner.png", "static/description/icon.png"],
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": False,
}
