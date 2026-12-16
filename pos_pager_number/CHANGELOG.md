# Changelog — pos_pager_number (Odoo 18)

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
