# odoo-addons — Odoo 18 (`18.0`)

Open-source modules for **Odoo 18**, by Ibrahim Aljuhani. About the project and
the other versions: [main branch](../../tree/main).

[العربية](README.ar.md) · Website: [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · Contact: odoo@ia.sa

## Modules

| Module | What it does | Version |
|---|---|---|
| [currency_sar_symbol](currency_sar_symbol) | Shows the new Saudi Riyal sign (U+20C1) for SAR amounts everywhere: backend, Point of Sale, PDF reports, website and portal | `18.0.1.0.2` |
| [ia_account_reports](ia_account_reports) | Trial Balance and General Ledger on screen, in PDF and in Excel, with correct opening balances; made for the Saudi market | `18.0.1.0.1` |
| [ia_accounting](ia_accounting) | Community only: the Accounting app with Odoo's full accounting menus, and the Bookkeeper and Read-only access levels; made for the Saudi market | `18.0.1.0.0` |
| [ia_financial_statements](ia_financial_statements) | The five financial statements of a small company, with checks before filing, on screen, in PDF and in Excel; made for the Saudi market | `18.0.1.0.0` |
| [ia_assets](ia_assets) | Fixed assets: straight-line depreciation posted by Odoo, assets from vendor bills, sale and disposal, the depreciation schedule in PDF and Excel; Community only, made for the Saudi market | `18.0.1.0.0` |
| [ia_zakat](ia_zakat) | The zakat return of a company keeping accounts: the base from the financial statements in the order of the ZATCA return, the limits, the rate by days, mixed ownership, investments, the provision entry, the worksheet in PDF and Excel; made for the Saudi market | `18.0.1.0.0` |
| [ia_fiscal_year](ia_fiscal_year) | Community only: fiscal years, the year-end closing entry (net income to retained earnings), reopening, and a lock dates screen; made for the Saudi market | `18.0.1.0.1` |
| [pos_pager_number](pos_pager_number) | POS: records the guest pager number on the order and prints it large on the receipt | `18.0.1.2.2` |
| [sa_vat_return](sa_vat_return) | Saudi Arabia: the ZATCA VAT return from posted entries: the official form, corrections (box 14), pre-filing checks, PDF and Excel | `18.0.1.2.3` |
| [sa_wht_return](sa_wht_return) | Saudi Arabia: the ZATCA monthly withholding tax return, counted in the month of payment: the ZATCA form with its 13 types and their schedules, the reconciliation with Odoo's 8 lines, a payments annex, pre-filing checks, PDF and Excel | `18.0.1.1.1` |
| [web_modern_ui](web_modern_ui) | Community only: full-screen home menu with live search and drag-to-reorder apps, a branded navbar, dark mode, a language switch and one Arabic/Latin font | `18.0.1.1.2` |

Module versions start with the Odoo version: `18.0.1.2.0` is module version 1.2.0
for Odoo 18.

## Install

1. **Copy the module folder** into a folder listed in your Odoo `addons_path`, then
   restart Odoo.
2. In Odoo, turn on **developer mode** (`?debug=1`).
3. Go to **Apps → Update Apps List**.
4. Remove the "Apps" filter, search for the module and install it.

Try a module on a copy of your database before installing it on your live database.

### With InstallOdooScript

On a server installed with
[InstallOdooScript](https://github.com/IbrahimAljuhani/InstallOdooScript) 3.3.0 or
later, one command does everything: it lists the modules for your Odoo version, backs
up the database, installs the module and rolls back if anything fails.

```bash
sudo odoo-manage addons --instance prod                                          # list
sudo odoo-manage addons --instance prod --install MODULE_NAME --db mycompany      # install
sudo odoo-manage addons --instance prod --update                                 # updates
```

It is also in the menu: `sudo odoo-manage` → **Modules & Updates** → **Add modules
from odoo-addons**.

On older versions, step 1 is the commands below. Replace `prod` with your instance and `MODULE_NAME` with the
module:

```bash
git clone --depth 1 -b 18.0 https://github.com/IbrahimAljuhani/odoo-addons.git /tmp/odoo-addons
sudo cp -r /tmp/odoo-addons/MODULE_NAME /prod/custom/addons/
sudo chown -R prod:prod /prod/custom/addons/MODULE_NAME
sudo systemctl restart prod-server
rm -rf /tmp/odoo-addons
```

To update a module later, copy the new folder the same way, then run
`sudo odoo-manage update-modules --instance prod --modules MODULE_NAME`. It takes a
backup first and rolls back if the update fails.

## Security and license

- **Vulnerabilities:** report them privately to odoo@ia.sa, not in a public issue.
- **License:** [LGPL-3.0](LICENSE).
- **Independence:** an independent project, not affiliated with Odoo S.A.
