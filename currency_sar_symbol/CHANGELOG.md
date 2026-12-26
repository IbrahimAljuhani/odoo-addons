# Changelog — currency_sar_symbol (Odoo 17)

## 17.0.1.0.2 — 2026-12-26

### Changed
- README: a new *Uninstall* section ("SR" comes back; nothing is deleted).
- Arabic texts without harakat or tanween, and "Odoo" in Latin letters.

## 17.0.1.0.1 — 2026-12-24

### Changed
- README: a Feedback section (where to send notes, and what to include).

## 17.0.1.0.0 — 2026-12-20

### Added
- The SAR currency symbol becomes the Saudi Riyal sign (U+20C1) on install, and "SR" again on uninstall.
- A one-glyph font built from SAMA's official design, added with `unicode-range` to Odoo's fallback font family (backend, website, portal, Point of Sale) and to every company report font (PDF reports).
