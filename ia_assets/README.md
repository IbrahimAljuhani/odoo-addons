# Fixed Assets

**Fixed assets for Odoo Community: an asset register, straight-line depreciation posted by Odoo on its date, assets created from vendor bills, sale and disposal with the gain or loss, and the depreciation schedule (the property, plant and equipment note) in PDF and Excel.**

[العربية](README.ar.md) · Version `19.0.1.0.0` · License LGPL-3

## Features

- **Saudi setup in one step:** Accounting > Configuration > Accounting > Fixed Assets Setup proposes one
  category for each asset account of the chart, **each with its own accumulated depreciation and expense
  accounts**. The Saudi chart of Odoo 19 has four asset accounts, each with its own accumulated depreciation
  and expense account: motor vehicles (5 years), furniture and equipment (5 years), computer hardware and
  software (3 years), leasehold improvements (5 years); change the useful life before you keep a line. It
  also sets the gain and loss accounts of disposals (400052 Loss On Fixed Assets Disposal is proposed).
- **Assets from vendor bills:** a posted bill line booked on the asset account of a category creates the
  asset, at the amount before the recoverable VAT, running at once or in draft for review; one asset per
  line or one per unit. A bill set back to draft or cancelled takes its assets with it, posted depreciation
  included (outside locked periods; cancelled, not deleted, under a restrictive audit trail). A sold or
  scrapped asset stops it: correct the bill with a credit note.
- **Straight-line depreciation** over a useful life in months or a yearly rate (25% = 4 years), with a salvage
  value. The first month counts its days: an asset started on 15 January depreciates 17/31 of a month.
- **Posted by Odoo itself:** the schedule is a set of entries, one at each month end. Those up to today are
  posted; the later ones wait in draft with «post at date», and Odoo's own scheduled action posts them on
  their date. Lock dates are respected: as for any entry, Odoo moves an entry of a locked period to the first open day.
- **Assets already in use:** enter the depreciation done before Odoo and its cut-off date; entries start after
  that date, and the first one catches up any difference with the straight line.
- **Sell or dispose:** choose the customer invoice lines of the sale, or dispose of the asset without a price.
  The depreciation is posted up to the day, then **one posted entry** takes the cost and the accumulated
  depreciation out and books the gain or the loss. Future draft entries are deleted.
- **Depreciation schedule (PDF and Excel):** Accounting > Reporting > Statement Reports > Depreciation
  Schedule. For each category: cost at the start, additions, disposals, cost at the end; the same for the
  accumulated depreciation; then the book value. Then the register: every asset with its cost, accumulated
  depreciation, book value, purpose and ownership document.
- **Saudi zakat and income tax fields on every asset:** purpose (used in the business or held for resale) and
  ownership document (title deed, contract, purchase invoice), the two conditions for deducting a fixed
  asset from the zakat base (Zakat Regulations, article 48); the income tax depreciation group (Income Tax
  Law, article 17: five groups, 5% to 25%) and the share used in taxable income. The yearly income tax
  depreciation table comes in a later version.
- Depreciation and disposal entries are marked (`ia_asset_move_type`) so that the cash flow statement can tell
  the sale of an asset from its depreciation.

## Who can do what

- Accountants (Show Full Accounting Features) create, confirm, sell and dispose of assets.
- Accounting administrators manage the categories and run the setup.
- Users with read-only accounting rights see the assets and print the depreciation schedule.
- Users with Invoicing rights only can still post a bill that creates an asset; they do not see the assets.

## Uninstall

Uninstalling deletes the assets, the categories, the gain and loss account settings and the depreciation
entries **not posted yet**. It does **not** delete the posted depreciation and disposal entries, nor the
accumulated depreciation accounts the setup created: they are accounting, and they stay. Before
uninstalling, print the depreciation schedule and export the asset list (cost, accumulated depreciation,
book value, purpose, ownership document) if you want to keep the register.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install ia_assets --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [20.0 branch README](../README.md#install).

## Requirements

- Odoo 20 Community, with `ia_account_reports` (installed with it). It cannot be installed with Odoo
  Enterprise's Assets (`account_asset`) nor with the Odoo Mates assets module (`om_account_asset`): each of
  them creates an asset from the same vendor bill line, so Odoo refuses the pair.
- Made for the Saudi market: built and tested with the Saudi chart of accounts (`l10n_sa`), in Arabic and English.

## Feedback

This module is made for the Saudi market: we follow up notes and requests from users in Saudi Arabia.

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `ia_assets`
- the module version: `19.0.1.0.0`
- your Odoo version and edition (Community or Enterprise)

Example subject: `ia_assets 19.0.1.0.0 - Odoo 20 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
