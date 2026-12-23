# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).


def uninstall_hook(env):
    """Leave nothing behind.

    Odoo files some records of our models under the modules whose mixins they use:
    - the inheritance of mail.thread under every module that extends it (portal, sms...);
    - the selection values of the activity fields (activity_state...) under mail.
    On uninstall it removes the records themselves but not those external ids, which would
    stay pointing at nothing. Remove them while the module still knows them.
    """
    env.cr.execute(
        r"""DELETE FROM ir_model_data
             WHERE model IN ('ir.model.inherit', 'ir.model.fields.selection')
               AND module != 'sa_vat_return'
               AND name ~ '(^|_)sa_vat_return(_line|_correction)?__'""",
    )
