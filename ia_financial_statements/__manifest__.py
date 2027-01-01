# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Financial Statements",
    "summary": "Statement of financial position, profit or loss, other comprehensive income, cash flows and "
               "changes in equity, with checks before filing, in PDF and Excel",
    "version": "18.0.1.0.0",
    "category": "Accounting/Accounting",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["ia_account_reports"],
    "data": [
        "security/ir.model.access.csv",
        "security/ia_financial_statements_security.xml",
        "report/ia_financial_statement_pdf.xml",
        "views/ia_financial_statements_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ia_financial_statements/static/src/statement/*",
        ],
    },
    "images": ["static/description/banner.png", "static/description/icon.png"],
    "installable": True,
    "application": False,
}
