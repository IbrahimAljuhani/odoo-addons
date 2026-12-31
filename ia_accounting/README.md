# Accounting

**Full accounting in Odoo Community: the Accounting app, the Bookkeeper and Read-only access groups, and every accounting menu.**

[العربية](README.ar.md) · Version `19.0.1.0.0` · License LGPL-3

## Features

Odoo Community already holds the full accounting (journal entries, the chart of accounts, reconciliation,
reports, lock dates), but it keeps it behind two hidden access groups. This module opens it:

- **The Accounting app** on the home screen, with Odoo's own menu tree under it: Dashboard, Customers,
  Vendors, Accounting, Review, Reporting and Configuration. The Invoicing app is replaced by it.
- **Two access levels in the user form**, under Accounting, with Odoo's own names:
  - **Read-only:** sees all the accounting data without changing anything (for an auditor);
  - **Bookkeeper:** all the accounting features without the configuration.
  - Billing and Administrator stay as they are; the Administrator now sees everything the Bookkeeper sees.
- The administrator user gets the Bookkeeper rights when the module is installed.
- It is the base of a family of modules (fiscal years and year-end closing, reports, assets...), each
  installed on its own.
- It cannot be installed together with Odoo Enterprise's Accounting or another accounting app that
  does the same (`accountant`, `om_account_accountant`).

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install ia_accounting --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [19.0 branch README](../README.md#install).

## Requirements

- Odoo 19 Community, with `account`. Enterprise already has its own Accounting app.
- Made for the Saudi market: built and tested with the Saudi chart of accounts (`l10n_sa`), in Arabic and English.

## Uninstall

Uninstalling puts everything back as it was: the Invoicing app and its menus, the two groups hidden with
their former names, the administrator group as before, and only the users who were in the two groups
before the install. It deletes no accounting data: journal entries, accounts and lock dates stay.

## Feedback

This module is made for the Saudi market: we follow up notes and requests from users in Saudi Arabia.

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `ia_accounting`
- the module version: `19.0.1.0.0`
- your Odoo version and edition (Community or Enterprise)

Example subject: `ia_accounting 19.0.1.0.0 - Odoo 19 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
