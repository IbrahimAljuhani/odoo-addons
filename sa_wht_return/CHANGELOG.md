# Changelog — sa_wht_return (Odoo 20)

## 20.0.1.0.0 — 2026-12-24

### Added
- First version, ported from 19.0.1.0.0 with the same features.

### Differences from 19.0
- Depends on `l10n_sa` (which brings `l10n_account_withholding_tax` in 20); 19 needs `l10n_sa_withholding_tax`.
- Access rights and company rules in `security/ir.access.csv` (20.0 replaced `ir.model.access` and `ir.rule`).
- Payments in state *Paid* or *Reconciled* (20.0 has no *In Process*); the payment wizard's *Withhold and Pay* choice.
