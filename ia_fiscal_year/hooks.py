# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).


def uninstall_hook(env):
    """Leave nothing behind.

    Odoo files the inheritance of mail.thread by ia.fiscal.year under every module that extends
    it (mail, portal, sms...). On uninstall it removes the inheritance records but not those
    external ids, which would stay pointing at nothing. Remove them while the module still knows them.
    """
    env.cr.execute(
        r"""DELETE FROM ir_model_data
             WHERE model = 'ir.model.inherit'
               AND module != 'ia_fiscal_year'
               AND name ~ '(^|_)ia_fiscal_year__'""",
    )
