# Zakat Return

**The zakat base of a Saudi company keeping accounts, read from its financial statements: a worksheet in the order of the ZATCA return, the minimum and maximum limits, the rate by the actual days of the year, and the provision entry for the difference.**

[العربية](README.ar.md) · Version `19.0.1.0.0` · License LGPL-3

## Features

- **The base from the books:** Accounting > Reporting > Taxes & Fiscal > Zakat Returns. Create the return of a
  year (the last fiscal year is proposed) and press «Compute from the books». The amounts come from the
  financial statements of `ia_financial_statements`, so the account mapping you confirmed there decides what is
  equity, a non-current liability or a fixed asset, whatever the account type (the Saudi chart of Odoo 18-19
  types furniture as a current asset).
- **A worksheet in the order of the return:** equity and its equivalents, non-current liabilities, non-current
  assets deducted, non-current assets not deducted, current assets deducted, adjustments to the net profit.
  Every line read from the books opens its journal items. Lines read from the books change only when the return
  is computed again; what the books cannot show (a partners' loan, spare parts not for sale, advances for fixed
  assets, a disallowed cost) is added by hand, **with its reason**.
- **The Implementing Regulation for Zakat Collection (1445H), step by step, each with its article:**
  - liabilities added to the base (art. 25): non-current liabilities less the share that finances non-current
    assets not deducted; the share of current liabilities that finances current assets deducted; together at
    most the assets deducted;
  - the minimum limit (art. 27), the maximum limit (art. 28), and no base when the base is negative and there is
    no adjusted profit (art. 27/3); the return shows which rule decided.
- **The rate by days (art. 15/2):** 2.5% × the days of the year ÷ 354 for a Gregorian year (2.5777% for 365 days,
  2.5847% for a leap year), 2.5% for a Hijri year. The zakat uses the exact rate and is rounded once, at the end.
- **The worksheet in PDF and Excel:** the buttons «Print the worksheet» and «Worksheet in Excel» of a computed
  return give the lines of each section with their reasons, the computation step by step with its article, the
  ownership and the investments: one document to review, sign or keep with the return. It is not a file for
  the ZATCA portal: its figures are entered there by hand.
- **The provision entry:** a draft entry, on the last day of the year in the Zakat journal, for the difference
  between the zakat due and the zakat already charged. The zakat charged is added back to the profit, so
  posting the provision does not change the base.
- **Mixed ownership (art. 3, 6, 13/4):** list the partners and shareholders of the company and their shares in
  Settings, Invoicing, Zakat Return, «Partners and shareholders», each one «Subject to zakat» (Saudi, GCC, a
  government body, the traded shares of non-Saudi shareholders of a listed company) or «Subject to income tax»
  (a non-Saudi partner, the non-Saudi founders of a listed company, oil and hydrocarbons). The return takes the
  list when it is first computed, in its tab «Ownership at the end of the year»: the shares at the end of the
  zakat year, whatever they were during it. The base and its limits are computed for the whole company, then
  the zakat is due on the share subject to zakat only. The share subject to income tax is shown with its
  percentage; its income tax is computed in its own return, not in this module. An empty list means a wholly
  Saudi company.
- **Investments (art. 42-47, 55-56, 77):** the tab «Investments» of the return lists each investment with its
  kind (an entity in the Kingdom, a financing fund, an entity outside the Kingdom, an investment fund, an entity
  not subject to zakat, sukuk, government sukuk, deposits, a statutory deposit, derivatives) and the questions
  the Regulation asks for that kind: a current asset, held for trading, registered with ZATCA, treated as capital
  by the issuer. The amount is typed, or read from its accounts at the end of the year. Each line shows whether
  it is deducted and why, with the article. A deducted investment leaves the assets not deducted; one that is
  not deducted stays in the base and the non-current liabilities are apportioned to it (art. 25/2).
  For an entity outside the Kingdom, an investment fund or an entity not subject to zakat, the company may
  choose «Pay its zakat in this return»: it enters the ownership and the base of the investee, or the zakat of
  the licensed accountant's certificate, and that zakat is added after the limits of the base, even when there
  is no base. Each of these lines shows «Total zakat with the other choice», to compare before choosing.
  «Take the investments of the previous return» copies the lines and their answers to the new year (the figures
  of the certificate belong to one year and are not copied).
- **Review and filing:** draft, reviewed, filed with the number the ZATCA portal gave the return, and the due
  date (120 days after the end of the year, art. 102). By default the accounting manager who reviews must not
  be the one who computed the return (Settings, Invoicing, Zakat Return). A filed return can be reset to draft
  to prepare an amendment (art. 103).
- **Warnings on the return:** a year shorter than 354 days, investments in the books with no investment listed
  (they stay in the base), investments deducted beyond what the books hold (the review refuses them), a paid
  investment without the zakat of its certificate, government sukuk (their zakat is refunded by the state),
  accounts placed by their type only, no manual line at all, shares that do not add up to 100%
  (the review refuses them), and a company wholly subject to income tax.

### What this version does not do yet

- The estimated taxpayer (a taxpayer without commercial books, assessed by ZATCA on sales): the module is for a company keeping accounts.
- The base of an investee outside the Kingdom (art. 44, 46) is not computed here: it comes from the certificate
  of the licensed accountant. The refund of the zakat of government sukuk (decision 2218) is not computed.
- With mixed ownership, the zakat of the investments the company pays follows the share subject to zakat, like
  the base. The ZATCA guides do not state this case: confirm it with your zakat accountant.
- The income tax of the share of non-Saudi partners: it has its own base under the Income Tax Law (allowed
  expenses, losses carried forward, advance payments), so it is not estimated here.
- The zakat already charged is read from the zakat expense line of the statements only: a company that charges
  zakat and income tax to one account separates them, or the provision difference includes the income tax.
- Filing: the return is entered in the ZATCA portal by hand. The module never connects to ZATCA.

## Who can do what

- Accountants compute the return, add manual lines and create the provision entry.
- Accounting managers also review, file and reset to draft, and keep the list of partners and shareholders of
  the company. Accountants change the ownership of a draft return, not the list of the company.
- Users with read-only accounting rights see the returns.

## Uninstall

Uninstalling deletes the zakat returns, their worksheets, ownership and investments, the list of partners and shareholders
of the company, and the setting of the review by another person.
It does **not** delete the provision entries created from a return: they are accounting, and they stay. Before
uninstalling, export the returns (base, limits, shares, zakat due, ZATCA number) if you want to keep them.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install ia_zakat --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [19.0 branch README](../README.md#install).

## Requirements

- Odoo 19 (Community or Enterprise), with `ia_financial_statements` (installed with it).
- Made for the Saudi market: built and tested with the Saudi chart of accounts (`l10n_sa`), in Arabic and English.

## Credits

The idea of a worksheet computed from the financial statements, with manual lines, comes from the Odoo Mates
module `om_l10n_sa_zakat` (LGPL-3). No code was copied.

## Feedback

This module is made for the Saudi market: we follow up notes and requests from users in Saudi Arabia.

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `ia_zakat`
- the module version: `19.0.1.0.0`
- your Odoo version and edition (Community or Enterprise)

Example subject: `ia_zakat 19.0.1.0.0 - Odoo 19 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
