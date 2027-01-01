# Changelog — ia_account_reports (Odoo 20)

## 20.0.1.0.1 — 2027-01-01

### Fixed
- Reloading the page (F5) kept the report but went back to the default dates: the screen now has its own
  address (`/odoo/ia-account-reports?...`), which keeps the report, the dates and the account.
- After a reload, the breadcrumb of a screen opened from a report said "Untitled"; it now says
  "Accounting Reports".
- The From / To dates use Odoo's date picker, with the date format and digits of the user's language like
  every other date in Odoo; the browser's own date field followed the device settings (Arabic-Indic digits,
  even in English).

## 20.0.1.0.0 — 2026-12-31

### Added
- First version.
