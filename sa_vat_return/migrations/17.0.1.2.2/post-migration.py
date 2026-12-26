# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).


def migrate(cr, version):
    """Up to 1.2.1 the daily cron had no numbercall: 17.0 defaults to 1, so it ran once, set its
    numbercall to 0 and switched itself off. The record is noupdate, so the data file cannot fix it.
    Make it run forever, and switch it back on only when it stopped by itself (numbercall 0): a cron
    the user archived keeps a numbercall of 1 and stays archived."""
    cr.execute(
        """UPDATE ir_cron c
              SET active = CASE WHEN c.numbercall = 0 THEN TRUE ELSE c.active END,
                  numbercall = -1
             FROM ir_model_data d
            WHERE d.module = 'sa_vat_return' AND d.name = 'ir_cron_sa_vat_return_reminders'
              AND d.model = 'ir.cron' AND d.res_id = c.id AND c.numbercall >= 0""")
