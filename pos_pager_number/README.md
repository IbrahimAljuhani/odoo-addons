# POS Pager Number

**Guest pager number for the Odoo 18 Point of Sale.** For restaurants and cafés that
hand customers a pager (coaster pager / buzzer).

[العربية](README.ar.md) · Version `18.0.1.2.2` · License LGPL-3

The cashier taps a bell icon, types the pager number, and the number is printed large
at the top of the receipt. No configuration.

## Features

- **Bell icon** in the cashier's control buttons, next to the note button. After a
  number is entered, the icon shows it.
- **Digits-only number pad**: Odoo's own number pad, without a decimal point.
- **Editable:** tap the icon again to correct the number.
- **On the receipt:** the number in large bold type under a small label in Arabic and
  English ("رقم جهاز النداء / Pager Number"). With the Saudi localization it sits
  above the "Simplified Tax Invoice" title.
- **Nothing changes when no number is entered:** the receipt looks as before.
- **Saved on the order:** the `pager_number` field of `pos.order`.
- **In Arabic and English:** the number pad title and the field follow the user's language (Arabic translation included).

## Screenshots

| | |
|---|---|
| Icon before a number is entered | ![Icon empty](static/description/screenshot_1_icon_empty.png) |
| Number pad | ![Number pad](static/description/screenshot_2_numpad.png) |
| Icon showing the number | ![Icon filled](static/description/screenshot_3_icon_filled.png) |
| Printed receipt | ![Receipt](static/description/screenshot_4_receipt.png) |

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install pos_pager_number --db mycompany
```

It backs up the database first and rolls back if the install fails. You can also pick
it from the menu: `sudo odoo-manage` → **Modules & Updates** → **Add modules from
odoo-addons**.

**By hand:** see the [18.0 branch README](../README.md#install).

Then open a POS session: the bell icon is in the control buttons.

## Uninstall

Uninstalling the module deletes the `pager_number` field of the POS orders, with every pager number saved on past orders. The orders, their payments and their journal entries are not touched, and receipts already printed stay as they are; a receipt printed again after the uninstall has no pager number.

If you need the pager numbers of past orders, export them first: *Point of Sale > Orders > Orders*, select the orders, *Export*, and add the *Pager Number* column.

## Requirements

- Odoo 18 (Community or Enterprise), with **Point of Sale**.
- No other module is needed.

## Feedback

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `pos_pager_number`
- the module version: `18.0.1.2.2`
- your Odoo version and edition (Community or Enterprise)

Example subject: `pos_pager_number 18.0.1.2.2 - Odoo 18 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
