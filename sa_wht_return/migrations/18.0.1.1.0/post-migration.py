# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Returns made before 1.1.0 get their ZATCA form, built from their payments annex: their
    figures are not read again from the books, so a filed return keeps what was filed."""
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    returns = env["sa.wht.return"].search([])
    for item in returns.item_ids:
        item.portal_type = item._guess_portal_type()
    returns._portal_from_items()
