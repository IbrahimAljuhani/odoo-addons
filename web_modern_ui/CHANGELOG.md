# Changelog — web_modern_ui (Odoo 17)

## 17.0.1.1.2 — 2026-12-26

### Changed
- Arabic texts (README, translation, description page) without harakat or tanween, and "Odoo" in Latin letters.
- Comments in the code say which Odoo methods the module replaces on purpose.

## 17.0.1.1.1 — 2026-12-24

### Changed
- README: a Feedback section (where to send notes, and what to include).

## 17.0.1.1.0 — 2026-12-20

### Added
- **Appearance** in Preferences (My Profile with the Employees app): *Light*, *Dark* or *Same as the
  device* (the default, which follows the phone or computer setting). The choice is saved with the
  user, so it follows them on every device and comes back after logging in again. The user menu
  switch saves it too. Same as 18.0.1.1.0.

## 17.0.1.0.0 — 2026-12-20

Ported from 18.0.1.0.0: the same features, rewritten for the Odoo 17 web client:
- the home menu address is `/web#action=menu` (Odoo 17 keeps the page in the `#` part of the address);
- on phones the apps button in the navbar opens the home menu (Odoo 17 has no apps side menu);
- holding an app icon to move it takes the same time with a mouse and a finger (300 ms);
- apps without an icon show a plain apps icon.
- the navbar apps button shows only inside an app, not on the home menu itself; Escape or the browser's Back button returns to the open app (there is no close button).

### Features (as in 18.0.1.0.0)

#### Added
- First version.
- **Home menu:**
  - full-screen, with its own place in the browser history, so the Back button returns to it;
  - live search over apps and menus, hidden until you type;
  - keyboard: arrows, Tab / Shift+Tab, Enter, Esc, Alt+H;
  - hold an icon to lift it, then drag it to reorder; the order is saved per user.
- **Navbar:**
  - a home toggle;
  - a soft gradient, with the current app's icon;
  - see-through on the home menu;
  - a language switch when two languages or more are active.
- **Dark mode** in the user menu. It is cleared on logout.
- **Look:**
  - Odoo purple buttons, Odoo teal links and checkboxes;
  - softer forms, lists, cards and dialogs;
  - brand-coloured notebook tabs;
  - dark-mode tags;
  - a matching login page.
- **Font:** IBM Plex Sans Arabic (SIL OFL 1.1), served locally, for Arabic and Latin.
- **Phones:**
  - the home menu layout, and the navbar apps button opens it;
  - hold to move by touch;
  - a Share button in the installed app.
- Arabic translation.
- **Community only:** `excludes` web_enterprise.
