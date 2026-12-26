# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Saudi VAT Return",
    "summary": "ZATCA VAT return for Saudi companies: the official form, corrections, checks, PDF and Excel",
    "version": "20.0.1.2.2",
    "category": "Accounting/Localizations",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["l10n_sa"],
    "external_dependencies": {"python": ["xlsxwriter"]},
    "data": [
        "security/sa_vat_return_security.xml",
        "security/ir.access.csv",
        "data/sa_vat_return_data.xml",
        "views/sa_vat_return_views.xml",
        "views/res_config_settings_views.xml",
        "report/sa_vat_return_report.xml",
    ],
    "images": ["static/description/vat_return.gif", "static/description/banner.png"],
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": False,
}
