# Changelog — ia_zakat (Odoo 18)

## 18.0.1.0.0 — 2027-01-02

### Added
- First version.
- Mixed ownership: the partners and shareholders of the company with their shares, the ownership at the end of
  the year on each return (art. 13/4), and the zakat on the share subject to zakat after both limits.
- Investments: the tab «Investments» with the questions of art. 42-47, 55-56 and 77 for each kind, the
  deduction or the apportionment (art. 25/2), the zakat the company pays for an investment outside the Kingdom,
  a fund or an entity not subject to zakat, added after the limits, the total with the other choice, and the
  investments of the previous return.
- The worksheet in PDF and Excel: the lines, the computation with its articles, the ownership and the
  investments.

### Port
- Ported from 20.0.1.0.0: the access rights use `ir.model.access.csv` and company record rules (Odoo 18 and 19 have no `ir.access`), and the menu sits directly under Reporting (Odoo 18 has no Taxes & Fiscal section).
