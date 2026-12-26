# Changelog — pos_pager_number (Odoo 19)

## 19.0.1.2.2 — 2026-12-26

### Changed
- README: a new *Uninstall* section says that an uninstall deletes the pager numbers saved on past orders, and how to export them first.
- Arabic texts without harakat or tanween, and "Odoo" in Latin letters.
- The bilingual receipt label is marked `t-translation="off"`: it prints in both languages whatever the user's language, and is no longer offered for translation.

## 19.0.1.2.1 — 2026-12-24

### Changed
- The pager button has a tooltip and a screen-reader label ("Pager Number"), and its icon is hidden
  from screen readers.
- README: a Feedback section (where to send notes, and what to include).

## 19.0.1.2.0 — 2026-12-18

First release for Odoo 19, ported from 18.0.1.2.0 with the same features: the bell
icon and digits-only number pad, the number printed large on the receipt, clearing
the number, the Arabic translation, the app icon and the description page.

### Changed (compared with 18.0)
- The bell sits after Odoo 19's "Note" button (`InternalNoteButton`).
- Imports follow Odoo 19's new paths (`app/components/...`, `app/utils/...`).
- The receipt reads the number from the order itself: Odoo 19's receipt header gets
  the order, so the `PosStore.getReceiptHeaderData` patch of 18.0 is no longer needed.
- `t-out` instead of `t-esc`, and no `/** @odoo-module */` header (both follow
  current Odoo practice).
