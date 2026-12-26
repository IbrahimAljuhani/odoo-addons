# Changelog — pos_pager_number (Odoo 20)

## 20.0.1.2.2 — 2026-12-26

### Changed
- README: a new *Uninstall* section says that an uninstall deletes the pager numbers saved on past orders, and how to export them first.
- Arabic texts without harakat or tanween, and "Odoo" in Latin letters.

## 20.0.1.2.1 — 2026-12-24

### Changed
- The pager button has a tooltip and a screen-reader label ("Pager Number"), and its icon is hidden
  from screen readers.
- README: a Feedback section (where to send notes, and what to include).

## 20.0.1.2.0 — 2026-12-18

First release for Odoo 20, ported from 19.0.1.2.0 with the same features: the bell
icon and digits-only number pad, the number printed large on the receipt, clearing
the number, the Arabic translation, the app icon and the description page.

### Changed (compared with 19.0)
- **The receipt is a server template in Odoo 20** (`point_of_sale.pos_order_receipt_header`),
  used both by the POS and by the backend. The pager number is now added by
  `receipt/pos_order_receipt.xml` (a data file), right after the "Served by" line
  and above the Saudi/GCC "Simplified Tax Invoice" title. Its sizes are inline,
  since the receipt page has its own styles.
- The old browser-side receipt override is removed.
- The bell follows Odoo 20's cashier bar: an `oi` Material Symbols icon (`notifications`)
  instead of Font Awesome (no longer in the POS), the bar's `btn-secondary` style, and
  `this.` in the template (Owl 3).
