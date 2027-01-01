# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Fixed Assets",
    "summary": "Fixed asset register, straight-line depreciation posted by Odoo on its date, assets from vendor "
               "bills, sale and disposal, and the depreciation schedule in PDF and Excel",
    "version": "18.0.1.0.0",
    "category": "Accounting/Accounting",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["ia_account_reports"],
    # Enterprise's Assets and the Odoo Mates assets both create an asset from the same vendor bill line
    "excludes": ["account_asset", "om_account_asset"],
    "data": [
        "security/ir.model.access.csv",
        "security/ia_assets_security.xml",
        "views/ia_asset_views.xml",
        "views/ia_asset_category_views.xml",
        "wizard/ia_asset_setup_views.xml",
        "wizard/ia_asset_dispose_views.xml",
        "wizard/ia_asset_schedule_views.xml",
        "report/ia_asset_schedule_pdf.xml",
        "views/ia_asset_menus.xml",
    ],
    "images": ["static/description/banner.png", "static/description/icon.png"],
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": False,
}
