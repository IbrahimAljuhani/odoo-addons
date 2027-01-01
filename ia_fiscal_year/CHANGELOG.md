# Changelog — ia_fiscal_year (Odoo 20)

## 20.0.1.0.1 — 2027-01-01

### Changed
- The module now refuses to be installed together with Odoo Enterprise's Accounting
  (`account_accountant`), which has its own fiscal years and closing; before, both could be installed and
  the company had two fiscal year systems. On Community nothing changes.

### Existing databases
- A database that already has this module AND Enterprise's Accounting: uninstall this module before
  upgrading to this version. Odoo checks the exclusion at every later module install, so with both
  installed it would refuse to install any other module.

## 20.0.1.0.0 — 2026-12-30

### Added
- First version.
