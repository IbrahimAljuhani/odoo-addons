# Changelog — sa_wht_return (Odoo 17)

## 17.0.1.0.0 — 2026-12-24

### Added
- First version, ported from 18.0.1.0.0 with the same features: the same 14 withholding taxes and tags, counted in the month of payment.

### Differences from 18.0
- List views are `<tree>`, and the chatter is the `oe_chatter` block.
- A payment is a journal entry: payments in state *Posted* count for the "marked supplier" check.
- The daily reminder sets `numbercall = -1`: in 17.0 a scheduled action runs once by default.
