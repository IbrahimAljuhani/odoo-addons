# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).

SAR_SIGN = "\u20c1"  # SAUDI RIYAL SIGN
ODOO_SYMBOL = "SR"  # the symbol Odoo ships for SAR


def _sar(env):
    return env.ref("base.SAR", raise_if_not_found=False)


def post_init_hook(env):
    currency = _sar(env)
    if currency:
        currency.symbol = SAR_SIGN


def uninstall_hook(env):
    # Only undo our own change: a symbol the user set by hand stays.
    currency = _sar(env)
    if currency and currency.symbol == SAR_SIGN:
        currency.symbol = ODOO_SYMBOL
