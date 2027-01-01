# Financial Statements

**The five financial statements of a small company, with checks before filing, on screen, in PDF and in Excel, for Odoo Community.**

[العربية](README.ar.md) · Version `18.0.1.0.0` · License LGPL-3

## Features

Under **Accounting > Reporting > Statement Reports > Financial Statements**, read from the journal
items, each with the current and the prior period:

- **Statement of financial position** (current / non-current), **profit or loss** (by function),
  **other comprehensive income**, **cash flows** (indirect method) and **changes in equity**.
- The lines follow the small-company filing template, with its line codes; the Excel file keeps its
  order and codes, one sheet per statement, so the figures can be copied line by line.
- **Checks before filing:** total assets equal equity and liabilities, the cash of the cash flows
  equals the cash of the statement of financial position, capital and sales are not empty, zakat
  payable has a zakat expense, and the accounts placed by their type only are listed.
- **Account mapping:** each account goes to one line. The default map of the Saudi chart of
  accounts is used when both the template and the code of the account match it (the template id alone is not enough:
  Odoo 20 gave some ids of 18 and 19 to other accounts); then the payment accounts of the bank and cash journals
  (Outstanding Receipts/Payments) go to cash, as Odoo counts them in its cash flow statement; then the
  account type. Your own mapping, under
  **Accounting > Configuration > Accounting > Financial Statements Mapping**, comes first.
- Click a line to see its accounts and where each was placed; click an account to open its General
  Ledger (from `ia_account_reports`).
- Depreciation goes under *Other expenses*, not inside general and administrative expenses.
- The Odoo 18 Saudi chart of accounts has no share capital, long-term loan or dividends account. Create
  them when you need them and map them; until then an equity account shows in *Other components of equity*
  and the checks list it.
  Its depreciation accounts have the type *Expenses*, not *Depreciation*: the default map knows them, so the
  cash flows add depreciation back on its own line without changing their type.
- Retained earnings include the profit of the years not yet closed, so the statement of financial
  position balances with or without year-end closing entries (`ia_fiscal_year`).
- Actual amounts or thousands; a *Note* column for your note numbers.
- Arabic and English.

**Not in this version:** the statement of financial position by liquidity, profit or loss by nature,
the full IFRS and SOCPA sets, generated notes, Hijri dates.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install ia_financial_statements --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [18.0 branch README](../README.md#install).

## Uninstall

Uninstalling deletes your account mapping (the *Financial Statements Mapping* list). Journal
entries, accounts and `ia_account_reports` stay as they are. Export the mapping list first if you
may install the module again.

## Requirements

- Odoo 18 (Community or Enterprise), with `ia_account_reports`.
- Made for the Saudi market: built and tested with the Saudi chart of accounts (`l10n_sa`), in Arabic and English. With another chart the statements work from the account types and your mapping.

## Feedback

This module is made for the Saudi market: we follow up notes and requests from users in Saudi Arabia.

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `ia_financial_statements`
- the module version: `18.0.1.0.0`
- your Odoo version and edition (Community or Enterprise)

Example subject: `ia_financial_statements 18.0.1.0.0 - Odoo 18 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
