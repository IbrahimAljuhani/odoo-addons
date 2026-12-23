# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).


def migrate(cr, version):
    """1.1 adds the Responsible of a return: give the existing returns their creator, so the
    reminders reach a person. When the column is added, Odoo fills the old rows with the
    field's default, the current user, which is OdooBot (user 1) during an upgrade: before 1.1
    nobody could choose a responsible, so user 1 here always means "filled by the upgrade"."""
    cr.execute(
        """UPDATE sa_vat_return
              SET user_id = create_uid
            WHERE (user_id IS NULL OR user_id = 1) AND create_uid IS NOT NULL AND create_uid != 1""")
