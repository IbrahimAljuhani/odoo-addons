# Changelog — ia_account_reports (Odoo 19)

## 19.0.1.0.1 — 2027-01-01

### Fixed
- Reloading the page (F5) kept the report but went back to the default dates: the screen now has its own
  address (`/odoo/ia-account-reports?...`), which keeps the report, the dates and the account.
- After a reload, the breadcrumb of a screen opened from a report said "Untitled"; it now says
  "Accounting Reports".
- The From / To dates use Odoo's date picker, with the date format and digits of the user's language like
  every other date in Odoo; the browser's own date field followed the device settings (Arabic-Indic digits,
  even in English).
- The filters moved from the control panel to the top of the report: Odoo 19 gave the screen title
  and the buttons too little room, and cut them even on a 1366px screen.

## 19.0.1.0.0 — 2026-12-31

### Added
- First version.

### Differences from 20.0

- Owl 2.8 screen: `useState` and static props; Font Awesome carets, as in Odoo 19's grouped lists.
- Control panel slots `control-panel-always-buttons` and `layout-actions` (as Odoo's BoM overview).
- Access rights in `ir.model.access.csv`; `content_disposition` from `odoo.http`.
