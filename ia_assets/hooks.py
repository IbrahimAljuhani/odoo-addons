# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).


def uninstall_hook(env):
    """Leave nothing behind.

    - The depreciation entries not posted yet belong to the assets: delete them, or Odoo would post
      them later for assets that no longer exist. Posted entries stay: they are the books.
    - Odoo files the inheritance of mail.thread by our models under every module that extends it
      (mail, portal, sms...). On uninstall it removes the inheritance records but not those external
      ids: remove them while the module still knows them.
    - The foreign keys of our Many2one fields on other modules' tables (account_move.ia_asset_id, the
      company's gain and loss accounts) are reflected in ir_model_constraint without an external id, so
      the uninstall never deletes those rows; the key itself goes with the dropped column.
    """
    env.cr.execute("""
        DELETE FROM account_move
         WHERE state = 'draft' AND ia_asset_id IS NOT NULL
    """)
    env.cr.execute(
        r"""DELETE FROM ir_model_data
             WHERE model = 'ir.model.inherit'
               AND module != 'ia_assets'
               AND name ~ '(^|_)ia_asset(_category)?__'""",
    )
    env.cr.execute("""
        DELETE FROM ir_model_constraint
         WHERE type = 'f'
           AND module = (SELECT id FROM ir_module_module WHERE name = 'ia_assets')
    """)
