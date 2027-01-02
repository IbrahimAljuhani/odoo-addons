# odoo-addons

**Open-source Odoo modules** by Ibrahim Aljuhani.

[العربية](README.ar.md) · Website: [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · Contact: odoo@ia.sa

## About

Modules are apps you install inside Odoo, from the **Apps** menu. Each one adds a
focused feature that businesses need day to day. Every module is:

- **Open source** under LGPL-3: you can read all of it before installing.
- **Written for each Odoo version separately**, not one copy forced onto every
  version.
- **Tested before release** on a real Odoo installation.
- **Free of trackers.** A module never sends your data anywhere unless that is its
  stated purpose.

They work on any Odoo where you can add your own modules: your own server or Odoo.sh.
Odoo Online (the SaaS edition) does not accept custom modules.

## Choose your Odoo version

This branch (`main`) only introduces the project. **The modules are in the branch of
your Odoo version:**

| Odoo | Branch |
|---|---|
| Odoo 20 | [`20.0`](../../tree/20.0) |
| Odoo 19 | [`19.0`](../../tree/19.0) |
| Odoo 18 | [`18.0`](../../tree/18.0) |
| Odoo 17 | [`17.0`](../../tree/17.0) |

Your version is shown in Odoo under **Settings**, at the bottom of the page.

## Modules

| Module | What it does | 17 | 18 | 19 | 20 |
|---|---|:-:|:-:|:-:|:-:|
| [currency_sar_symbol](../../tree/18.0/currency_sar_symbol) | Shows the new Saudi Riyal sign for SAR amounts everywhere in Odoo | ✓ | ✓ | ✓ | ✓ |
| [ia_account_reports](../../tree/18.0/ia_account_reports) | Trial Balance and General Ledger: screen, PDF and Excel (Saudi market) | – | ✓ | ✓ | ✓ |
| [ia_accounting](../../tree/18.0/ia_accounting) | Community only: the Accounting app with the Bookkeeper and Read-only levels (Saudi market) | – | ✓ | ✓ | ✓ |
| [ia_financial_statements](../../tree/18.0/ia_financial_statements) | The five financial statements with checks before filing: screen, PDF and Excel (Saudi market) | – | ✓ | ✓ | ✓ |
| [ia_assets](../../tree/18.0/ia_assets) | Fixed assets: depreciation posted by Odoo, assets from bills, sale and disposal, schedule in PDF and Excel (Community only, Saudi market) | – | ✓ | ✓ | ✓ |
| [ia_zakat](../../tree/18.0/ia_zakat) | Zakat return: the base from the financial statements, limits, rate by days, mixed ownership, investments, provision entry, worksheet in PDF and Excel (Saudi market) | – | ✓ | ✓ | ✓ |
| [ia_fiscal_year](../../tree/18.0/ia_fiscal_year) | Community only: fiscal years, year-end closing entry, reopening and lock dates (Saudi market) | – | ✓ | ✓ | ✓ |
| [pos_pager_number](../../tree/18.0/pos_pager_number) | POS: records the guest pager number on the order and prints it on the receipt | ✓ | ✓ | ✓ | ✓ |
| [sa_vat_return](../../tree/18.0/sa_vat_return) | Saudi ZATCA VAT return: official form, corrections, checks, PDF and Excel | ✓ | ✓ | ✓ | ✓ |
| [sa_wht_return](../../tree/18.0/sa_wht_return) | Saudi ZATCA withholding tax return: the ZATCA form with its 13 types, the reconciliation with Odoo's 8 lines, in the month of payment, payments annex, checks, PDF and Excel | ✓ | ✓ | ✓ | ✓ |
| [web_modern_ui](../../tree/18.0/web_modern_ui) | Community only: full-screen home menu, branded navbar, dark mode and a language switch | ✓ | ✓ | ✓ | ✓ |

`–` means the module is not available for that Odoo version yet.

The installation steps are in each branch's README.

## Security

Report a vulnerability privately to **odoo@ia.sa**, not in a public issue. Security
notices are published on [odoo.ia.sa/news](https://odoo.ia.sa/en/news/).

## License

[LGPL-3.0](LICENSE). This is an independent project, not affiliated with Odoo S.A.
"Odoo" is a trademark of Odoo S.A.
