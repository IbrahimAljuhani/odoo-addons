# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).


def uninstall_hook(env):
    """Leave nothing behind.

    Odoo files some records of our models under the modules whose mixins they use (the inheritance of
    mail.thread under mail, portal, sms...; the selection values of the activity fields under mail) and
    removes the records but not those external ids. It also keeps the foreign keys we add on other
    modules' tables (the company of a worksheet line) without an external id. Remove both while the
    module still knows them.
    """
    env.cr.execute(
        r"""DELETE FROM ir_model_data
             WHERE model IN ('ir.model.inherit', 'ir.model.fields.selection')
               AND module != 'ia_zakat'
               AND name ~ '(^|_)ia_zakat_(return|line)__'""",
    )
    env.cr.execute(
        """DELETE FROM ir_model_constraint
            WHERE type = 'f' AND module = (SELECT id FROM ir_module_module WHERE name = 'ia_zakat')""",
    )
