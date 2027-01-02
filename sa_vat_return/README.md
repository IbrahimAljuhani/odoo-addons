# Saudi VAT Return

**ZATCA VAT return for Saudi companies: the official form, corrections, checks, PDF and Excel.**

[العربية](README.ar.md) · Version `17.0.1.2.3` · License LGPL-3

## Features

- **The official form, box by box:** boxes 1 to 16 with the same numbers and wording as the ZATCA return, in three columns (amount, adjustment, VAT). Sales and purchases are two separate tables.
- **Filled from your books:** the amounts come from the posted journal items of the period, through the tax tags of Odoo's Saudi localization (`l10n_sa`). *Update from the books* reloads them and keeps your adjustments.
- **Right sums and signs:** box 13 = 6 − 12 and box 16 = 13 + 14 − 15, computed by the module itself. ZATCA's own worked example (net VAT 83,200) is one of the module's tests.
- **Adjustments with a reason:** any amount in the adjustment column needs its reason before the return can be saved.
- **Corrections of earlier periods (box 14):** each error with its period, direction (underpaid or overpaid) and reason. The ZATCA rules are checked:
  - from SAR 15,000 per direction (both can be changed in the settings), the original return must be amended instead;
  - overpaid VAT older than five years cannot be corrected.
- **Checks before filing.** Blocking problems stop the review; warnings only inform. Each check can be set to off, warning or blocking in the settings:
  - draft entries left in the period;
  - unknown VAT tags;
  - imports without customs VAT;
  - sales to citizens without a national ID;
  - tax lines that fall in no box;
  - a gap between returns;
  - customer invoices of an already filed period booked in this one (vendor bills may be deducted later);
  - the books changed after the figures were read;
  - business customers without a VAT number;
  - credit notes without their original invoice;
  - exports to a Saudi customer, and reverse charge on a Saudi vendor;
  - invoices not yet cleared or reported to ZATCA, when `l10n_sa_edi` is installed;
  - sales to government entities in box 1 (see Limits).
- **Drill-down:** the search icon on each box opens the journal items behind it.
- **A clear workflow:** Draft → Reviewed → Filed.
  - **Filing** attaches the PDF to the return.
  - **A filed return** cannot be changed, reset or deleted.
  - **Lock taxes of this period:** a button that sets the tax lock date once the return is filed (accounting managers only; no Settings rights needed).
- **PDF in Arabic or English,** ready to keep with your records, with the corrections listed.
- **Excel working paper:** the return, the journal items of every box, sales and purchase registers, the corrections and the checks, in Arabic (right-to-left) or English.
- **Reminders:** the responsible person gets an activity 10 days before the due date. When a period ends, the next draft return is created for them, while it can still be filed on time.
- **Settings per company:** the level of each check, the correction limit, box 15 carried forward automatically or by hand, and negative amounts as `-1,200.00` or `(1,200.00)`. A correction limit of zero means no limit.
- **Multi-company:** each company sees only its own returns. Periods of one company may not overlap.

## How to use

1. Go to *Accounting → Reporting → VAT Returns (Saudi Arabia)*.
2. Create a return: choose the first month and the periodicity (monthly or quarterly). The boxes fill from the books.
3. Read the checks. Enter adjustments and corrections if any, then click *Mark as reviewed*.
4. File the return on the ZATCA portal yourself. Then click *Mark as filed* and enter the ZATCA reference.
5. Optionally click *Lock taxes of this period*.

**Excel:** click *Export to Excel* on any return.

**Reminders:** reminders start once a company has its first return. Change the number of days with the system parameter `sa_vat_return.reminder_days` (default 10). To turn reminders off, archive the scheduled action *Saudi VAT Return: next return and reminders*.

**Settings:** *Settings → Invoicing (or Accounting) → Saudi VAT Return*, shown when the company's fiscal country is Saudi Arabia. *Check levels* opens the list of checks: change the level of any of them. Talk to your accountant before turning a check off.

Only members of the group *Saudi VAT Return / Manage settings* (on the user form) change these settings; making a check weaker needs a reason. *Change log* lists every change; *Restore defaults* puts everything back. *Copy for an AI assistant* gives the settings as text (no amounts or names) to paste into an AI assistant. The [settings guide](https://odoo.ia.sa/en/docs/sa-vat-return-settings/) explains each setting.

Accounting managers who cannot open Odoo's Settings find the same settings and buttons in *Accounting → Configuration → Saudi VAT Return Settings*: members of the group change them there, the others see them read-only.

**Government entities:** add the tag *Government entity (procurement law)* to customers that are government entities contracting under the Government Tenders and Procurement Law.

## Limits

- **It does not send anything to ZATCA.** You copy the boxes to the ZATCA portal yourself. This module is not e-invoicing (FATOORA).
- **Proportional deduction:** for a company with exempt sales, enter the deduction in the adjustment column of the purchase boxes.
- **Box 14:** enter corrections of earlier returns in the Corrections tab. Odoo 17 has no tax tag for boxes 14 and 15.
- **Box 2 (sales to citizens):** Odoo 17 has no tax for it, so it stays at zero unless you create a tax with its tag. Healthcare and education at 0% are in box 3.
- **Requires `l10n_sa` taxes:** taxes you created yourself need the Saudi tax tags. If they lack them, the return warns about the tax lines that fall in no box.
- **Sales to government entities:** since 1 November 2021 ZATCA's form has a separate field for them. Odoo's Saudi localization has no tag for it, so they stay in box 1. The VAT is due on the payment order or the payment, whichever comes first. The return warns about tagged customers; move the amounts with the adjustment column, with your accountant.
- **Excel is a working paper.** ZATCA takes the return by manual entry on its portal and publishes no upload file.
- The module follows ZATCA's published VAT return guide. Have your accountant review your first returns.

## Uninstall

Uninstalling the module deletes everything it stored: the returns in every state, filed ones included, their lines, the box 14 corrections, the check levels, the settings change log, the return settings of the company, and the scheduled action with its reminders. Journal entries and tax lock dates are not touched: they belong to Accounting.

Before uninstalling, export every filed return to PDF and Excel and keep the files: they are your record of what was filed with ZATCA.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install sa_vat_return --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [17.0 branch README](../README.md#install).

## Requirements

- Odoo 17 (Community or Enterprise), with `l10n_sa` (Saudi Arabia - Accounting).
- Access: *Accounting / Administrator* to prepare and file; *Accounting / Read-only* to view.

## Feedback

Accountants and users: send any note on this module to odoo@ia.sa. Please include:

- the module name: `sa_vat_return`
- the module version: `17.0.1.2.3`
- your Odoo version and edition (Community or Enterprise)

Example subject: `sa_vat_return 17.0.1.2.3 - Odoo 17 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
