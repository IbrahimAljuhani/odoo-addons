# Changelog — ia_accounting (Odoo 18)

## 18.0.1.0.0 — 2026-12-30

### Added
- First version.

## Differences from 20.0

- The two groups are shown by moving them to the Accounting category (Odoo 18 has no group privileges or sequence); the uninstall moves them back to the hidden category.
- No Review menu to move (it appears in Odoo 19).
- Settings are read with `get_param`/`set_param`.
- Odoo 18 keeps the groups a user received through another group: a Bookkeeper moved to Read-only would keep the hidden "Basic" group and so Billing. The module drops "Basic" when the Accounting level changes (not needed on 19 and 20).
