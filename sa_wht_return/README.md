# Saudi Withholding Tax Return

**ZATCA monthly withholding tax return for Saudi companies: the eight lines of the form, a payments annex, checks, PDF and Excel.**

[العربية](README.ar.md) · Version `17.0.1.0.0` · License LGPL-3

## Features

- **The ZATCA form, line by line:** lines 1 to 8 with their rates (rent 5%, air tickets and freight 5%, technical and consulting services 5%, dividends 5%, loan returns and insurance 5%, royalty 15%, other payments 15%, management fees 20%) and line 9, the total.
- **Counted in the month of payment, as ZATCA asks:** Odoo 17 books the withholding tax on the bill; the return counts each bill in the month it is paid, through the withholding tags of Odoo's Saudi localization. A partly paid bill counts in each month for the part paid in it, and a refunded credit note lowers the return.
- **The 14 withholding taxes of Odoo 17** (rent, air and sea freight, consulting, telecommunication, dividends, loans, insurance, royalties, services from a branch, others, management) fall into the 8 lines of the form.
- **Payments annex:** every payment with withholding in the month, with its supplier, the supplier's country, the type of payment, the bills paid, the amount paid and the tax.
- **Checks before filing:** suppliers in Saudi Arabia (withholding is for non-residents), suppliers without a country, withholding without a supplier, a rate other than the line's, draft entries, bills with withholding not fully paid, suppliers marked for withholding paid without it, a missing month, and an estimate of ZATCA's late fine (1% of the unpaid tax for every 30 days).
- **Withholding type on the supplier:** set the type of payment on a non-resident supplier (Sales & Purchase tab); the return warns about payments to them without withholding.
- **Review and file:** Draft, Reviewed, Filed. Filing attaches the PDF to the return. A filed return cannot be changed or deleted.
- **Reminders:** once a month ends, its draft return is created, and the responsible person gets a to-do 5 days before the 10th. To change the number of days, activate the developer mode, open Settings > Technical > System Parameters, and create the key `sa_wht_return.reminder_days` with the number (for example `7`).
- **PDF and Excel:** the PDF follows the form and lists the payments; the Excel working paper has the return, the payments, the journal items of every line and the checks.
- **Arabic and English**, and multi-company: each company has its own returns.

## How to use

1. Go to *Accounting > Reporting > Withholding Tax Returns (Saudi Arabia)* and create a return. Choose any day of the month.
2. Read the checks at the top, and the *Payments* tab.
3. Click the magnifier on a line to see the bill items behind it (at their full amount: a partly paid bill counts its paid share).
4. *Mark as reviewed*, enter the figures on the ZATCA portal, then *Mark as filed* with the ZATCA reference.

## Setting up the taxes (Odoo 17)

- Use the purchase taxes "5% WH R", "15% WH R" and the like on the bill line. Odoo 17 computes them as a percentage of the amount (10,000 x 5% = 500) and books them as an expense of the company against the withholding tax payable: the supplier is paid the full amount.
- Odoo 17 has no withholding on payment (deducting the tax from what the supplier is paid): that came in Odoo 19.
- A payment counts once it has a journal entry: when its payment method has an outstanding account, or when it is matched with the bank statement.

## Limits

- **It does not send anything to ZATCA.** You enter the figures on the ZATCA portal yourself.
- **Odoo 17's own *Withholding Tax Report*** counts the tax at the bill date; this return counts it at payment, as ZATCA asks.
- **Tax treaties:** a reduced treaty rate is not checked against the line's rate; the return warns, and your accountant decides.
- **No tax lock:** locking the tax period in Odoo would also lock VAT, so the module does not do it.
- **Excel is a working paper.** ZATCA takes the return by entry on its portal.
- The module follows ZATCA's published rules. Have your accountant review your first returns.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install sa_wht_return --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [17.0 branch README](../README.md#install).

## Requirements

- Odoo 17 (Community or Enterprise), with `l10n_sa` (Saudi Arabia - Accounting).
- Python `xlsxwriter` (shipped with Odoo).
- Access: *Accounting / Administrator* to prepare and file; *Accounting / Read-only* to view.

## Feedback

Accountants and users: send any note on this module to odoo@ia.sa. Please include:

- the module name: `sa_wht_return`
- the module version: `17.0.1.0.0`
- your Odoo version and edition (Community or Enterprise)

Example subject: `sa_wht_return 17.0.1.0.0 - Odoo 17 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
