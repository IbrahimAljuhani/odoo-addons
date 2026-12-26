# Changelog — web_modern_ui (Odoo 20)

## 20.0.1.1.2 — 2026-12-26

### Changed
- Arabic texts (README, translation, description page) without harakat or tanween, and "Odoo" in Latin letters.
- Comments in the code say which Odoo methods the module replaces on purpose.

## 20.0.1.1.1 — 2026-12-24

### Changed
- README: a Feedback section (where to send notes, and what to include).
- Odoo 20: icons carry `role="img"` (screen readers no longer read the icon name), and the dark mode
  code uses `window` directly instead of the deprecated `browser` object.

## 20.0.1.1.0 — 2026-12-20

Ported from 19.0.1.1.0, with two additions that use what is new in Odoo 20 Community:

### Added
- **Drop files on the home menu**: Odoo's share window opens and asks which app gets them (CRM,
  Expenses, Time Off, Project or To-do, when installed). Shown only when such an app is installed.
- **Offline**: apps not opened yet on the device are greyed out and cannot be opened until the
  connection is back, as in Odoo's own app menu.

### Changed (Odoo 20)
- Rewritten for the Odoo 20 web framework (Owl 3): proxies and signal refs instead of
  useState and useRef, the new icon font, `this.` in templates.
- The Share button in the side menu is removed: Odoo 20 Community has its own.
- The Appearance field uses Odoo 20's `user_writeable` flag.

## History of the 19.0 branch

### 19.0.1.1.0 — 2026-12-20

Ported from 18.0.1.1.0: the same features, adapted to Odoo 19:
- dark mode: Odoo 19 picks the dark style sheets on the server, so the module tells the server the
  user's Appearance setting (or the device setting, through the browser cookie);
- Appearance sits in **My Preferences → Preferences**, next to the other preferences (Odoo 19 moved
  the time zone to a Calendar tab);
- on phones, the language list opens from the bottom of the screen (Odoo 19 does this for every
  list).
- language switch: Odoo 19 reloads the page without refreshing the session first, so the first page
  kept the old direction (the top bar stayed on the wrong side until a second reload). The module
  refreshes the session before the reload.

##### History of the 18.0 branch

##### 18.0.1.1.0 — 2026-12-20

###### Added
- **Appearance** in Preferences (My Profile with the Employees app): *Light*, *Dark* or *Same as the device* (the default, which
  follows the phone or computer setting). The choice is saved with the user, so it follows them on
  every device and comes back after logging in again. The user menu switch saves it too.

##### 18.0.1.0.1 — 2026-12-20

###### Changed
- The navbar apps button shows only inside an app, not on the home menu itself. Escape or the browser's Back button returns to the open app.
- The close button (✕) on the phone home menu is removed: the phone's Back button returns to the open app.

##### 18.0.1.0.0 — 2026-12-20

###### Added
- First version.
- **Home menu:**
  - full-screen, with its own address (`/odoo`) so the Back button returns to it;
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
  - the home menu layout, and "All Apps" opens it;
  - hold to move by touch;
  - a Share button in the installed app.
- Arabic translation.
- **Community only:** `excludes` web_enterprise.
