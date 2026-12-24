# Modern Backend UI

**A full-screen home menu, a branded navbar and a dark mode for Odoo Community.**

[العربية](README.ar.md) · Version `20.0.1.1.1` · License LGPL-3

## Features

**Home menu**
- **Full-screen home menu**: every app as a large icon on a calm purple-to-teal background.
- **It has its own address** (`/odoo`), so the browser Back button returns to it.
- **Live search** over apps and menus (`App / Section / Menu`). The search box stays hidden until you type.
- **Keyboard**: arrow keys and Tab / Shift+Tab move between icons, Enter opens, Esc goes back, Alt+H shows the home menu.
- **Your own order**: hold an icon until it lifts and the others wiggle, then drag it. The order is saved per user.
- Opening Odoo without a page shows the home menu instead of the first app.
- **Drop files on it**: drag files from your computer onto the home menu, and Odoo's share window asks
  which app gets them (for example CRM, Expenses, Time Off or Project, when installed).
- **Offline**: apps you have not opened yet on this device are greyed out until the connection is back.

**Navbar**
- One button switches between the home menu and the open app.
- A soft purple-to-teal gradient with the current app's icon next to its name.
- See-through on the home menu, so the background runs to the top.
- **Language switch**: with two languages or more, one click changes your language (it is saved in your preferences).

**Look**
- **Dark mode.** In **My Preferences → Appearance**, each user picks *Light*, *Dark* or *Same as the device*
  (the default: Odoo follows the phone or computer setting). The switch in the user menu changes it too.
  The choice is kept with the user, so it follows them on every device.
- Odoo purple buttons and Odoo teal links and checkboxes (as in Enterprise), softer forms, lists, cards and dialogs, and notebook tabs marked in the brand colour.
- **One font for Arabic and Latin**: IBM Plex Sans Arabic, served from your own server. It works offline.
- A login page with the home menu's background.

**Phones**
- The home menu fits small screens, and "All Apps" in the side menu opens it.
- Hold to move works with a finger, without the browser's link menu.

**Arabic and right-to-left** are supported, with Odoo's own Arabic terms.

Written from scratch on the Community web client. It uses no Enterprise code.

## Requirements

- **Odoo 20 Community only.** Enterprise has its own home menu and dark mode. The module declares
  `"excludes": ["web_enterprise"]`, so Odoo refuses to install the two together, in either order.

## Install

**With InstallOdooScript 3.3.0 or later:**

```bash
sudo odoo-manage addons --instance prod --install web_modern_ui --db mycompany
```

It backs up the database first and rolls back if the install fails.

**By hand:** see the [20.0 branch README](../README.md#install).

## Uninstall

Uninstalling leaves the database exactly as it was before the install. This is checked on every
release by comparing a snapshot of the database before the install with one after the uninstall.

One thing lives in the browser, not in the database: the dark mode choice (the `color_scheme`
cookie). Choose *Light* before you uninstall. If you forget, logging out and in again does not clear it
(the module is gone by then), but clearing the site's cookies in the browser does.

## Font licence

The module ships **IBM Plex Sans Arabic** (Copyright © 2017 IBM Corp.), licensed under the
[SIL Open Font License 1.1](static/fonts/OFL.txt). The font files are unchanged.

## Feedback

Send any note on this module to odoo@ia.sa. Please include:

- the module name: `web_modern_ui`
- the module version: `20.0.1.1.1`
- your Odoo version and edition (Community or Enterprise)

Example subject: `web_modern_ui 20.0.1.1.1 - Odoo 20 Community`

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Author

Ibrahim Aljuhani · [odoo.ia.sa/modules](https://odoo.ia.sa/en/modules/) · odoo@ia.sa
