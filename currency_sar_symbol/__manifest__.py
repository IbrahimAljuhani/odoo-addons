# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Saudi Riyal Symbol",
    "summary": "Shows the new Saudi Riyal sign for SAR amounts everywhere in Odoo",
    "description": """
Saudi Riyal Symbol
==================
Replaces the "SR" text of the Saudi riyal (SAR) with the official Saudi Riyal
sign (Unicode U+20C1), and ships a tiny font so the sign shows on every device:

* the backend: invoices, sales, lists and dashboards
* Point of Sale and its receipts
* PDF reports, the website and the customer portal

Uninstalling puts "SR" back.
""",
    "version": "18.0.1.0.0",
    "category": "Accounting/Localizations",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["web"],
    "data": [],
    "assets": {
        "web.assets_backend": [
            "currency_sar_symbol/static/src/scss/sar_symbol.scss",
        ],
        "web.assets_frontend": [
            "currency_sar_symbol/static/src/scss/sar_symbol.scss",
        ],
        "point_of_sale._assets_pos": [
            "currency_sar_symbol/static/src/scss/sar_symbol.scss",
        ],
        "web.report_assets_common": [
            "currency_sar_symbol/static/src/scss/sar_symbol.scss",
            "currency_sar_symbol/static/src/scss/sar_symbol_report.scss",
        ],
    },
    "images": ["static/description/banner.png", "static/description/icon.png"],
    "post_init_hook": "post_init_hook",
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": False,
}
