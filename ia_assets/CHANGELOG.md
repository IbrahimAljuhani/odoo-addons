# Changelog — ia_assets (Odoo 18)

## 18.0.1.0.0 — 2027-01-01

### Added
- First version: asset categories and the Saudi setup wizard, assets from vendor bills, straight-line
  depreciation posted by Odoo on its date, depreciation before Odoo, sale and disposal, the depreciation
  schedule in PDF and Excel, and the zakat and income tax fields of every asset.

### Differences from 20.0
- Ported from 20.0.1.0.0 with the same features.
- Access rights in `ir.model.access.csv` and record rules (Odoo 18 has no `ir.access`).
- The setup wizard follows the Saudi chart of Odoo 18: four asset accounts that all have their own accumulated depreciation and expense accounts.
- Odoo 18 calls the audit trail setting `check_account_audit_trail`: with it on, resetting an asset cancels its posted depreciation entries instead of deleting them.
- The notes the module writes on an asset (created from a bill, left in draft, sold or scrapped) are system
  notes (`_message_log`): Odoo 18 refuses `message_post` from a user without an email address.
