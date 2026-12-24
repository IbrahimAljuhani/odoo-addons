# Changelog — sa_wht_return (Odoo 18)

## 18.0.1.0.0 — 2026-12-24

### Added
- First version, ported from 19.0.1.0.0 with the same form, annex, checks, states, files and reminders.

### Differences from 19.0
- Odoo 18 books the withholding tax on the bill: the return counts each bill in the month of its payments, pro rata, instead of reading cash-basis entries.
- The 14 withholding taxes of the 18.0 Saudi chart and their tags are grouped into the 8 lines.
- No withholding on payment in 18.0: the "deducted from the supplier" part stays at zero and is hidden.
- Depends on `l10n_sa` only; the menu is under Accounting > Reporting.
