# -*- coding: utf-8 -*-
# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    'name': 'POS Pager Number',
    'version': '17.0.1.2.0',
    'category': 'Point of Sale',
    'summary': 'Record the guest pager number on POS orders and print it on the receipt',
    'description': """
POS Pager Number
================

Adds a pager icon to the POS cashier screen. Tapping it opens a number pad to
enter the number of the guest pager handed to the customer. The number is
stored on the order and printed large on the receipt (label in Arabic and
English), at the top of the receipt.
    """,
    'author': 'Ibrahim Aljuhani',
    'maintainer': 'Ibrahim Aljuhani',
    'website': 'https://odoo.ia.sa/modules/',
    'support': 'odoo@ia.sa',
    'license': 'LGPL-3',
    'depends': [
        'point_of_sale',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_pager_number/static/src/css/pos_pager_number.css',
            'pos_pager_number/static/src/overrides/models/*.js',
            'pos_pager_number/static/src/app/**/*.js',
            'pos_pager_number/static/src/app/**/*.xml',
            'pos_pager_number/static/src/overrides/components/**/*.xml',
        ],
    },
    'images': ['static/description/banner.png', 'static/description/screenshot_4_receipt.png'],
    'installable': True,
    'auto_install': False,
    'application': False,
}
