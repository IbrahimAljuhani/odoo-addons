# Changelog — sa_vat_return (Odoo 18)

## 18.0.1.2.3 — 2027-01-02

### Fixed
- **Lock taxes of this period:** an accounting manager who is not a Settings administrator got "You are not
  allowed to modify Company". The button now checks the accounting manager right, then sets the tax lock
  date as Odoo's own lock date tool does. Other users are refused with a clear message.
  In Odoo 17 and 18 it also failed for a user without an email address; the note it writes is now a log note, which sends no email.
- **Settings for accounting managers:** Odoo's Settings page opens only for Settings administrators, so the
  group *Saudi VAT Return: manage settings* gave an accountant nothing. A new window, *Accounting →
  Configuration → Saudi VAT Return Settings*, shows the same settings and buttons to every accounting
  manager; members of the group change them, the others see them read-only. Changes are logged as before.
- **Negative amounts setting:** the option `-1,200.00` showed as `1,200.00-` on Arabic screens.
- **Correction limit:** a negative limit is refused; the help says that zero means no limit.

### Changed
- **Checks before filing:** the e-invoicing check says "Does not apply" and cannot be changed when the
  e-invoicing module (`l10n_sa_edi`) is not installed.
- **Return form:** the magnifier is hidden on boxes with no amount and no VAT in the books.

## 18.0.1.2.2 — 2026-12-26

### Fixed
- **Late invoices check:** it named vendor bills of a filed period booked later as an error of that return.
  Input VAT may be deducted in a later period, up to 5 years after the year of the supply (ZATCA input tax
  deduction guide, 9.2), so only customer invoices and credit notes are named now. Its message shows the
  company's correction limit instead of a fixed SAR 15,000.
- **PDF:** the period dates read in the wrong order in Arabic.
- **Search by name:** any text other than a year listed every return; the name is now compared as you read it
  ("April", the Arabic month name, "2026").
- **Excel working paper:** the *Checks* sheet of a filed return said there was nothing to report; it now says
  that checks are not run on a filed return.

### Security
- **Excel working paper:** a name or reason starting with `=` (a partner called `=HYPERLINK(...)`) was written
  as a formula that runs when the file is opened. All text is now written as text.

### Changed
- Deleting a filed return or the corrections of a reviewed return is refused through `@api.ondelete`, Odoo's
  recommended way (same messages).
- Arabic texts without tanween.
- README: a new *Uninstall* section says what an uninstall deletes and to export filed returns first.

## 18.0.1.2.1 — 2026-12-23

### Fixed
- **Multi-company isolation.** A user who works only in another company could read the lines of a return
  (its box amounts) and add a correction to it, through the API, and could get another company's settings
  through *Copy for an AI assistant*. Lines, corrections and the AI export now follow the user's allowed
  companies, like the return itself. Found by a security review with Odoo's own `odoo-security` skill.

## 18.0.1.2.0 — 2026-12-23

### Added
- **Settings → Invoicing/Accounting → Saudi VAT Return**, per company:
  - **Check levels:** each of the 17 checks before filing can be *Off*, a *Warning* or *Blocking*. The defaults are the levels of 1.1. The check on VAT tags the module does not know always blocks: the figures would be incomplete.
  - **Correction limit** of box 14 (SAR 15,000 by default) and whether it applies to each direction (default) or to the net of underpaid and overpaid corrections.
  - **VAT credit carried forward (box 15):** from the previous return (default, as in 1.1) or entered by hand.
  - **Negative amounts** in the PDF and the Excel file: `-1,200.00` (default) or `(1,200.00)`.
- **Group *Saudi VAT Return / Manage settings*:** only its members change these settings; others see them read-only. The administrator is a member after install.
- **Change log:** every change of a setting or a check level is logged with who, when, the value before and after, and the reason.
- **Reason required** to make a check weaker (blocking to warning, or to off).
- **Restore defaults:** one button sets the settings and the check levels back to their defaults (logged).
- **Copy for an AI assistant:** the company's settings, check levels, reasons and recent changes as text to paste into ChatGPT, Claude or another assistant, with links to the guide and its plain-text version. No amounts, customer names, user names or VAT numbers.
- **Settings guide:** a link to the guide on odoo.ia.sa (Arabic or English, after the user's language), and a help icon on each setting.
- **Feedback** section in the README and the app description: how to send a note by email (module name, module version, Odoo version and edition).
- Arabic name of the scheduled action, and the translation template `i18n/sa_vat_return.pot`.

### Changed
- The correction messages, and the note above the corrections of a return, show the company's limit and how it applies instead of SAR 15,000.
- English labels of the limit option shortened to *Per direction* / *Net*, so they fit the field.
- The label of box 14 in the PDF shows the company's correction limit (SAR ±15,000 by default) instead of a fixed SAR ±15,000.

No data migration: existing companies get the defaults, which keep the behaviour of 1.1.

### Changed from 19.0
- The group *Manage settings* sits in its own category *Saudi VAT Return* under Accounting on the user form: Odoo 18 has no `res.groups.privilege`.
- The unique check level per company is an `_sql_constraints` entry (Odoo 18 has no `models.Constraint`).
- *Can manage the settings* also depends on the company, so Odoo 18's first onchange of the settings form computes it; otherwise the settings opened read-only for everyone.

## 18.0.1.1.0 — 2026-12-22

### Added
- **Export to Excel:** a working paper with the return, the journal items of every box, a sales register and a purchase register (one row per document), the corrections of box 14 and the checks. Right-to-left in Arabic.
- **Reminders:** a *Responsible* person on each return, reminded by an activity 10 days before the due date (system parameter `sa_vat_return.reminder_days`). Once a period has ended, the next draft return is created after the company's last one, while it can still be filed on time (no back-dated returns). Filing closes the reminder. Existing returns get their creator as responsible. Archive the scheduled action *Saudi VAT Return: next return and reminders* to turn both off.
- **New checks (warnings):**
  - the books changed after the figures were read;
  - business customers without a VAT number in box 1;
  - credit notes without their original invoice;
  - exports to a customer in Saudi Arabia or without a country;
  - reverse charge on a Saudi vendor;
  - invoices not yet cleared or reported to ZATCA, when `l10n_sa_edi` is installed.
- **Government entities:** a customer tag *Government entity (procurement law)*. The return warns when such a customer's standard rated sales are in box 1. Since 1 November 2021 they have their own field on the ZATCA form, and their VAT is due on the payment order or the payment.

### Requires
- The Python package `xlsxwriter`. It is part of Odoo's standard requirements.

## 18.0.1.0.0 — 2026-12-22

### Added
- First version for Odoo 18, ported from 19.0.1.0.0 with the same features.

### Changed from 19.0
- Tax tags: Odoo 18's `l10n_sa` names them in full ("1. Standard Rates 15% (Base)"), in a "+" and a "-" tag. Each journal item is counted as Odoo 18's tax report does: balance x (-1 for the "-" tag) x (-1 when the item has `tax_tag_invert`).
- Box 2 stays at zero: Odoo 18 has no tax for sales to citizens; healthcare and education at 0% are in box 3.
- Boxes 14 and 15 have no tax tag in Odoo 18, so the warning about tagged entries is not needed.
- Customs imports use one 15% tax for both the base and the VAT (box 8).
- SQL constraints are written as `_sql_constraints` (`models.Constraint` is new in 19).
- Menu: directly under *Accounting → Reporting*. Odoo 18 has no *Taxes & Fiscal* menu, and *Statement Reports* is shown only with "Show Full Accounting Features", which Community users usually do not have.
