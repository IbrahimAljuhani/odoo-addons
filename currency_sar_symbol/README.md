# Saudi Riyal Symbol

**Shows the new Saudi Riyal sign (⃁, Unicode U+20C1) for SAR amounts everywhere in Odoo, on every device.**

[العربية](README.ar.md) · Version `19.0.1.0.2` · License LGPL-3

## Features

- **The official sign:** the SAR currency shows the Saudi Riyal sign instead of "SR". The glyph is drawn from the design published by the Saudi Central Bank (SAMA).
- **Shows on every device:** most fonts do not have the new sign yet, so the module ships a tiny font (about 1 KB) used for this one character only. Numbers and text keep their usual font.
- **Everywhere amounts show:** the backend, Point of Sale and its receipts, PDF invoices and quotations (with every company report font), the website and the customer portal.
- **Nothing to set up**, and uninstalling puts "SR" back. A symbol you changed by hand is left alone.

## Limits

- **Emails and exported files** (Excel, CSV) carry the character, but they are shown by the reader's own app and fonts. A device whose fonts do not have the sign yet shows an empty box there.
- The sign follows the currency's **Symbol Position** (after the amount, as Odoo ships SAR). Change it in *Accounting → Configuration → Currencies* if you want it before the amount.

## Uninstall

Uninstalling puts "SR" back as the symbol of the SAR currency, unless you changed the symbol by hand (then it is left as you set it). Nothing else is stored, so nothing is deleted and nothing needs exporting first; amounts, invoices and reports are not touched. PDFs already printed keep the sign.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install currency_sar_symbol --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [19.0 branch README](../README.md#install).

## Requirements

- Odoo 19 (Community or Enterprise), with `web`.

## Feedback

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `currency_sar_symbol`
- the module version: `19.0.1.0.2`
- your Odoo version and edition (Community or Enterprise)

Example subject: `currency_sar_symbol 19.0.1.0.2 - Odoo 19 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
