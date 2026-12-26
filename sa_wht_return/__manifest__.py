# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Saudi Withholding Tax Return",
    "summary": "ZATCA monthly withholding tax return for Saudi companies: the portal form with its 13 payment types, schedules, checks, PDF and Excel",
    "version": "19.0.1.1.0",
    "category": "Accounting/Localizations",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    # 19.0: l10n_sa_withholding_tax brings the withholding on payment (the "Deducted" taxes).
    "depends": ["l10n_sa_withholding_tax"],
    "external_dependencies": {"python": ["xlsxwriter"]},
    "data": [
        "security/sa_wht_return_security.xml",
        "security/ir.model.access.csv",
        "data/sa_wht_return_data.xml",
        "views/sa_wht_return_views.xml",
        "views/res_partner_views.xml",
        "report/sa_wht_return_report.xml",
    ],
    "images": ["static/description/banner.png", "static/description/icon.png"],
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": False,
}
