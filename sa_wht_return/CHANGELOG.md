# Changelog — sa_wht_return (Odoo 18)

## 18.0.1.1.1 — 2027-01-02

### Changed
- **The PDF has only the ZATCA form** and the schedules of the types that apply: it is the document kept with the filing. Odoo's 8 lines left it, because they read as a second return.
- The *Odoo Lines* tab is now *Reconciliation with Odoo*, after *Payments*, with a line saying it is the same payments grouped as Odoo's withholding tax report, not a second return. In the Excel file its sheet moves after *Payments* with the same note.
- The store page uses colours that read in light and dark themes.

### Added
- A check when the ZATCA form's total tax differs from the total of Odoo's withholding tax report (they come from the same entries and must agree; rounding differences of a halala per row are ignored).

## 18.0.1.1.0 — 2026-12-26

### Added
- **The ZATCA form:** a new first tab with the 13 types of payment of the ZATCA e-service, in its order, with *Applies*, the total payment and the withholding amount, then the monthly total, the late payment fine (an estimate) and the total due.
- **Schedules:** the magnifier on a row of the form lists its payments, the schedule the portal asks you to attach. The PDF and the Excel file have them too.
- **SADAD bill number** on a filed return, next to the ZATCA reference.
- README: a new *Uninstall* section says what an uninstall deletes and to export filed returns first.

### Changed
- The supplier's *Withholding tax type* now lists the 13 types of the form (it listed Odoo's 8 lines). On upgrade each old value becomes the first type of its line (line 2 becomes air freight, line 3 technical or consulting services, line 5 loan returns, line 7 any other payments): check the suppliers of those lines. The row of a payment comes from its tax, not from this type.
- The docs said Odoo 18 has 14 withholding taxes: it has 13, one per type of the form.
- Odoo's 8 lines move to their own tab, *Odoo Lines*. The PDF starts with the ZATCA form; the Excel file starts with the *ZATCA Form* and *Schedules* sheets.
- The late fine is now shown on the return, not only in the checks.
- Arabic texts without tanween.

### Existing returns
- Returns made with 1.0.0, filed ones included, get their ZATCA form from their payments annex and the taxes of their bills on upgrade. Their figures are not read again from the books.

## 18.0.1.0.0 — 2026-12-24

### Added
- First version, ported from 19.0.1.0.0 with the same form, annex, checks, states, files and reminders.

### Differences from 19.0
- Odoo 18 books the withholding tax on the bill: the return counts each bill in the month of its payments, pro rata, instead of reading cash-basis entries.
- The 14 withholding taxes of the 18.0 Saudi chart and their tags are grouped into the 8 lines.
- No withholding on payment in 18.0: the "deducted from the supplier" part stays at zero and is hidden.
- Depends on `l10n_sa` only; the menu is under Accounting > Reporting.
