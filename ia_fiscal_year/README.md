# Fiscal Years and Year-End Closing

**Fiscal years, lock dates and the year-end closing entry for Odoo Community: close a year, move its net income to the retained earnings, lock it, and reopen it if needed.**

[العربية](README.ar.md) · Version `19.0.1.0.1` · License LGPL-3

## Features

- **Fiscal years:** one record per year with its dates and status (Open / Closed). The first year of a
  new company may run up to 18 months. Years of one company never overlap. «Create Next Year» adds the
  following year.
- **Year-end closing entry:** a wizard shows the net income, the number of income and expense accounts
  and any draft entry left in the year, then posts one entry on the last day of the year that sets every
  income and expense account to zero and moves the net income (profit or loss) to the retained earnings
  account you choose. If the chart of accounts has none, the wizard creates it (type Equity). The entry
  goes to a «Closing Entries» journal (code `CLOS`), created the first time.
- **Lock:** closing sets the global lock date to the last day of the year.
- **Reopen:** reverses the closing entry and moves the lock date back, unless a hard lock date covers the
  year or a later year is still closed. Every closing and reversal stays in the year's history.
- **Lock dates screen:** Accounting > Configuration > Accounting > Lock Dates sets the global, tax return, sales,
  purchase and hard lock dates that Odoo Community keeps but does not show. The hard lock date asks for
  an explicit confirmation, because it can never be removed or moved back.
- Closing entries are marked (`ia_is_closing`) so that reports can leave them out of the year's income
  and expenses.

## Who can do what

- Accounting administrators (Invoicing / Accounting: Administrator) create, close and reopen years and set
  lock dates, without being Settings administrators.
- Users with read-only accounting rights see the years.

## Uninstall

Uninstalling deletes the fiscal year records (dates, status, history links) and the mark on closing
entries. It does **not** delete the closing entries, their reversals, the «Closing Entries» journal, the
retained earnings account or the lock dates: they are accounting, and they stay. Before uninstalling,
export the fiscal years list (dates, status, net income) if you want to keep it.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install ia_fiscal_year --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [20.0 branch README](../README.md#install).

## Requirements

- Odoo 19 Community, with `account`. It cannot be installed with Odoo Enterprise's Accounting
  (`account_accountant`), which has its own fiscal years and closing: Odoo refuses the pair.
- Made for the Saudi market: built and tested with the Saudi chart of accounts (`l10n_sa`), in Arabic and English.

## Feedback

This module is made for the Saudi market: we follow up notes and requests from users in Saudi Arabia.

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `ia_fiscal_year`
- the module version: `19.0.1.0.1`
- your Odoo version and edition (Community or Enterprise)

Example subject: `ia_fiscal_year 19.0.1.0.1 - Odoo 19 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
