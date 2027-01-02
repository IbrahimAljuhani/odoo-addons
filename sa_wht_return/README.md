# Saudi Withholding Tax Return

**ZATCA monthly withholding tax return for Saudi companies: the ZATCA portal form with its 13 payment types and their schedules, the reconciliation with Odoo's 8 lines, checks, PDF and Excel.**

[العربية](README.ar.md) · Version `18.0.1.1.1` · License LGPL-3

## Features

- **The ZATCA form, row by row:** the 13 types of payment of the ZATCA e-service, in its order, with *Applies / Does not apply*, the total payment and the withholding amount: rent 5%, royalty 15%, management fees 20%, air tickets or air freight 5%, tickets or maritime freight 5%, international telephone services 5%, services paid to the head office 15%, services paid to a related company 15%, dividends 5%, technical or consulting services 5%, loan returns 5%, insurance or reinsurance premium 5%, any other payments 15%. Then the monthly total, the late payment fine (an estimate) and the total due.
- **A schedule for every type:** the magnifier on a row lists its payments (supplier, country, payment date, amount paid, tax): the schedule the portal asks you to attach.
- **Counted in the month of payment, as ZATCA asks:** Odoo 18 books the withholding tax on the bill; the return counts each bill in the month it is paid, through the withholding tags of Odoo's Saudi localization. A partly paid bill counts in each month for the part paid in it, and a refunded credit note lowers the return.
- **The 13 withholding taxes of Odoo 18 are the 13 types of the form**, one tax per type. Odoo's *Paid Services from another branch* is the form's *services paid to a related company*.
- **Reconciliation with Odoo:** the same payments in the 8 lines of Odoo's own withholding report, in a tab after the payments, with the same monthly total (up to rounding; a check warns when they differ by more). It is not a second return.
- **Payments annex:** every payment with withholding in the month, with its supplier, the supplier's country, the type of payment, Odoo's line, the bills paid, the amount paid and the tax.
- **Checks before filing:** suppliers in Saudi Arabia (withholding is for non-residents), suppliers without a country, withholding without a supplier, a rate other than the line's, draft entries, bills with withholding not fully paid, suppliers marked for withholding paid without it, a missing month, a total that differs from Odoo's withholding report, and an estimate of ZATCA's late fine (1% of the unpaid tax for every 30 days).
- **Withholding type on the supplier:** set the type of payment on a non-resident supplier (Sales & Purchase tab); the return warns about payments to them without withholding. The row of the form comes from the tax of the bill.
- **Review and file:** Draft, Reviewed, Filed. Filing attaches the PDF to the return, with the ZATCA reference and the SADAD bill number. A filed return cannot be changed or deleted.
- **Reminders:** once a month ends, its draft return is created, and the responsible person gets a to-do 5 days before the 10th. To change the number of days, activate the developer mode, open Settings > Technical > System Parameters, and create the key `sa_wht_return.reminder_days` with the number (for example `7`).
- **PDF and Excel:** the PDF has the ZATCA form and the schedule of every type that applies: the document to keep with the filing. The Excel working paper has the ZATCA form, the schedules, the payments, the reconciliation with Odoo's lines, the journal items of every line and the checks.
- **Arabic and English**, and multi-company: each company has its own returns.

## How to use

1. Go to *Accounting > Reporting > Withholding Tax Returns (Saudi Arabia)* and create a return. Choose any day of the month.
2. Read the checks at the top, then the *ZATCA Form* tab: the magnifier on a row opens its schedule.
3. In the *Reconciliation with Odoo* tab, the magnifier on a line opens the bill items behind it (at their full amount: a partly paid bill counts its paid share).
4. *Mark as reviewed*, enter the form on the ZATCA portal row by row and attach the schedules, then *Mark as filed* with the ZATCA reference and the SADAD bill number.

## Setting up the taxes (Odoo 18)

- Use the purchase taxes "5% WH R", "15% WH R" and the like on the bill line. Odoo 18 computes them as a percentage of the amount (10,000 x 5% = 500) and books them as an expense of the company against the withholding tax payable: the supplier is paid the full amount.
- Odoo 18 has no withholding on payment (deducting the tax from what the supplier is paid): that came in Odoo 19.
- A payment counts once it has a journal entry: when its payment method has an outstanding account, or when it is matched with the bank statement.

## Limits

- **It does not send anything to ZATCA.** You enter the figures on the ZATCA portal yourself.
- **Odoo 18's own *Withholding Tax Report*** counts the tax at the bill date; this return counts it at payment, as ZATCA asks.
- **Tax treaties:** a reduced treaty rate is not checked against the line's rate; the return warns, and your accountant decides.
- **No tax lock:** locking the tax period in Odoo would also lock VAT, so the module does not do it.
- **Rounding:** each row of the form and each of Odoo's lines is rounded on its own, so the two monthly totals can differ by a halala or two.
- **Excel is a working paper.** ZATCA takes the return by entry on its portal.
- The module follows ZATCA's published rules. Have your accountant review your first returns.

## Uninstall

Uninstalling the module deletes everything it stored: the returns in every state, filed ones included, with their ZATCA form, their Odoo lines and their payments annex, the withholding tax type of the suppliers, and the scheduled action with its reminders. Journal entries, taxes and payments are not touched: they belong to Accounting.

Before uninstalling, export every filed return to PDF and Excel and keep the files: they are your record of what was filed with ZATCA.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install sa_wht_return --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [18.0 branch README](../README.md#install).

## Requirements

- Odoo 18 (Community or Enterprise), with `l10n_sa` (Saudi Arabia - Accounting).
- Python `xlsxwriter` (shipped with Odoo).
- Access: *Accounting / Administrator* to prepare and file; *Accounting / Read-only* to view.

## Feedback

Accountants and users: send any note on this module to odoo@ia.sa. Please include:

- the module name: `sa_wht_return`
- the module version: `18.0.1.1.1`
- your Odoo version and edition (Community or Enterprise)

Example subject: `sa_wht_return 18.0.1.1.1 - Odoo 18 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
