# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).


def migrate(cr, version):
    """1.0.0 kept one of Odoo's 8 lines on the supplier ("1".."8"); 1.1.0 keeps one of the 13
    types of the ZATCA form. Each line becomes its first type (wht_lines.LINE_DEFAULT_PORTAL).
    Before the module loads: Odoo would leave the old values in place."""
    if not version:
        return
    cr.execute("""
        UPDATE res_partner
           SET sa_wht_type = CASE sa_wht_type
                   WHEN '1' THEN 'rent' WHEN '2' THEN 'air' WHEN '3' THEN 'technical'
                   WHEN '4' THEN 'dividends' WHEN '5' THEN 'loan' WHEN '6' THEN 'royalty'
                   WHEN '7' THEN 'other' WHEN '8' THEN 'management' END
         WHERE sa_wht_type IN ('1', '2', '3', '4', '5', '6', '7', '8')
    """)
