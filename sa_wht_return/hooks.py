# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).


def uninstall_hook(env):
    """Leave nothing behind.

    Odoo files some records of our models under the modules whose mixins they use (the
    inheritance of mail.thread, the selection values of the activity fields). On uninstall it
    removes the records but not those external ids. Remove them while the module still knows them.
    """
    env.cr.execute(
        r"""DELETE FROM ir_model_data
             WHERE model IN ('ir.model.inherit', 'ir.model.fields.selection')
               AND module != 'sa_wht_return'
               AND name ~ '(^|_)sa_wht_return(_line|_item|_portal)?__'""",
    )
