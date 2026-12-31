# Accounting Reports

**Trial Balance and General Ledger on screen, in PDF and in Excel, for Odoo Community.**

[العربية](README.ar.md) · Version `18.0.1.0.0` · License LGPL-3

## Features

Two reports under **Accounting > Reporting > Statement Reports**, read from the journal items:

- **Trial Balance:** opening balance, movements of the period and closing balance, each in debit and
  credit (balance columns on request), with totals that must balance (a red warning when they do not).
  - Balance sheet accounts carry everything before the start date; income and expense accounts start
    at the fiscal year; earlier results appear on one *Undistributed Profits/Losses* line.
  - Grouped by account type, by the first one or two digits of the account code, or not grouped.
  - Click an account to open its General Ledger for the same period.
- **General Ledger:** per account, the opening balance, then each journal item (date, entry, partner,
  label, debit, credit, running balance). Click an item to open its entry.
- **Filters:** dates, journals, posted entries only (or drafts too), accounts without balance.
- **Year-end closing:** with `ia_fiscal_year` installed, its fiscal years are used and its closing
  entries are left out unless you ask for them, so the trial balance shows the year before closing.
- **PDF** (A4 landscape) and **Excel** (real numbers, right to left in Arabic).
- Arabic and English.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install ia_account_reports --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [18.0 branch README](../README.md#install).

## Uninstall

The reports store nothing: uninstalling removes the menus, the screen and the PDF layout, and leaves
every journal entry as it is.

## Requirements

- Odoo 18 (Community or Enterprise), with `account`.
- Made for the Saudi market: built and tested with the Saudi chart of accounts (`l10n_sa`), in Arabic and English.

## Feedback

This module is made for the Saudi market: we follow up notes and requests from users in Saudi Arabia.

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `ia_account_reports`
- the module version: `18.0.1.0.0`
- your Odoo version and edition (Community or Enterprise)

Example subject: `ia_account_reports 18.0.1.0.0 - Odoo 18 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
