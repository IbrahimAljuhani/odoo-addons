# Changelog — pos_pager_number (Odoo 18)

## 18.0.1.2.2 — 2026-12-26

### Changed
- README: a new *Uninstall* section says that an uninstall deletes the pager numbers saved on past orders, and how to export them first.
- Arabic texts without harakat or tanween, and "Odoo" in Latin letters.
- The bilingual receipt label is marked `t-translation="off"`: it prints in both languages whatever the user's language, and is no longer offered for translation.

## 18.0.1.2.1 — 2026-12-24

### Changed
- The pager button has a tooltip and a screen-reader label ("Pager Number"), and its icon is hidden
  from screen readers.
- README: a Feedback section (where to send notes, and what to include).

## 18.0.1.2.0 — 2026-12-18

### Added
- **Arabic translation** (`i18n/ar.po`) and the template (`i18n/pos_pager_number.pot`):
  the number pad title, the field label and its help follow the user's language.
- **App icon** (`static/description/icon.png`) and a **description page**
  (`static/description/index.html`, English and Arabic) shown in Apps.

### Fixed
- **Clearing the number did not work.** Deleting the shown number with Backspace and
  pressing Ok kept the old number on the order (and on the bell). Odoo's number buffer starts
  empty, so Backspace on the shown value returns `null`, which was treated like Discard.
  Now only Discard/close keeps the number; Ok with an empty pad clears it.

### Changed
- The number pad shows one title in the user's language ("Pager Number" or
  "رقم جهاز النداء") instead of an English title plus a fixed Arabic subtitle.
- License header added to `control_buttons.xml`.
- New screenshots of the bell (empty and with a number) and of the number pad.

## 18.0.1.1.0 — 2026-12-16

Published in [odoo-addons](https://github.com/IbrahimAljuhani/odoo-addons).

### Changed
- **Depends on `point_of_sale` only.** The dependency on `l10n_sa_pos` was removed: it
  installed the Saudi localization in every database that installed this module.
- **The receipt block is now placed inside `div.pos-receipt-contact`** (at its end)
  instead of after it. `l10n_gcc_pos` inserts the "Simplified Tax Invoice" title after
  that div, so the pager number stays above the title whatever order the modules load
  in. Before, only the dependency guaranteed that order.
- Manifest: maintainer, website and support contact added.

## 18.0.1.0.0 — 2026-08-02

### Added
- Bell icon in the POS cashier control buttons, next to the note button. It opens
  Odoo's own number pad (`NumberPopup`, digits only) to enter the pager number.
- `pager_number` field on `pos.order`, set from the cashier screen.
- Pager number block on the receipt (label in Arabic and English, value in 40px bold),
  printed only when a number was entered.

### Implementation notes
- The block was inserted after `div.pos-receipt-contact` of
  `point_of_sale.ReceiptHeader`, a node of the base template. `l10n_gcc_pos` inserts
  its "Simplified Tax Invoice" title after the same node; the `l10n_sa_pos` dependency
  made this module's block load later, so it landed above the title.
- `point_of_sale.ReceiptHeader` receives `props.data.headerData`, built by
  `PosStore.getReceiptHeaderData(order)`, not the object from
  `order.export_for_printing()`. The pager number is therefore added in
  `getReceiptHeaderData()`.
