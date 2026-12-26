# Changelog — pos_pager_number (Odoo 17)

## 17.0.1.2.2 — 2026-12-26

### Changed
- README: a new *Uninstall* section says that an uninstall deletes the pager numbers saved on past orders, and how to export them first.
- Arabic texts without harakat or tanween, and "Odoo" in Latin letters.
- The bilingual receipt label is marked `t-translation="off"`: it prints in both languages whatever the user's language, and is no longer offered for translation.

## 17.0.1.2.1 — 2026-12-24

### Changed
- The pager button has a tooltip and a screen-reader label ("Pager Number"), and its icon is hidden
  from screen readers.
- README: a Feedback section (where to send notes, and what to include).

## 17.0.1.2.0 — 2026-12-18

First release for Odoo 17, with the same features as 18.0.1.2.0: the bell icon and
digits-only number pad, the number printed large on the receipt, clearing the
number, the Arabic translation, the app icon and the description page.

### Changed (compared with 18.0)
- **The bell is its own button component**, registered with
  `ProductScreen.addControlButton` after Customer Note (Odoo 17 has no
  `ControlButtons` template to extend). On small screens it is in the "More" dialog.
- **The number pad is a small subclass of Odoo 17's `NumberPopup`** (opened with
  the `popup` service): digits only (no +10/+20, minus or decimal point), and
  "Confirm" is allowed on an empty pad so the number can be cleared.
- **The order carries the number by hand:** Odoo 17 saves POS orders as JSON, so
  `Order` (`init_from_JSON` / `export_as_JSON`) and `pos.order`
  (`_order_fields` / `_export_for_ui`) map the `pager_number` field both ways.
