# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The boxes of the ZATCA VAT return form and how each is read from the ledger.

The tags are the ones Odoo's l10n_sa puts on journal items (19.0 and 20.0). The signs are
ZATCA's, not those of Odoo's report definition: Odoo shows box 2 negative (formula "2(B)")
and a correction that raises the VAT due as negative (formula "14(T)"). Boxes 14 and 15 are
entered on the return itself, not read from tags.
"""

RATE = 0.15

# box: (base tag, tax tag or None, sign applied to the balance, section)
INPUT_BOXES = {
    "1": ("1(B)", "1(T)", -1, "sale"),
    "2": ("2(B)", None, -1, "sale"),
    "3": ("3(B)", None, -1, "sale"),
    "4": ("4(B)", None, -1, "sale"),
    "5": ("5(B)", None, -1, "sale"),
    "7": ("7(B)", "7(T)", 1, "purchase"),
    "8": ("8(B)", "8(T)", 1, "purchase"),
    "9": ("9(B)", "9(T)", 1, "purchase"),
    "10": ("10(B)", None, 1, "purchase"),
    "11": ("11(B)", None, 1, "purchase"),
}

# Tags Odoo uses for boxes 14 and 15 (manual entries). We do not add them to the return:
# their sign is ambiguous in Odoo; the return warns when they are used.
MANUAL_TAGS = ("14(T)", "15(T)")

# Boxes with a VAT column on the form.
VAT_BOXES = ("1", "7", "8", "9")

BOX_SELECTION = [
    ("1", "1. Standard rated sales"),
    ("2", "2. Sales to citizens (private healthcare / private education / first house)"),
    ("3", "3. Zero rated domestic sales"),
    ("4", "4. Exports"),
    ("5", "5. Exempt sales"),
    ("7", "7. Standard rated domestic purchases"),
    ("8", "8. Imports subject to VAT paid at customs"),
    ("9", "9. Imports subject to VAT accounted for through reverse charge mechanism"),
    ("10", "10. Zero rated purchases"),
    ("11", "11. Exempt purchases"),
]

# Correction threshold of article 63 of the implementing regulations (box 14): the default of
# the company setting sa_vat_correction_limit.
CORRECTION_LIMIT = 15000.0

# The checks a company can set to off / warning / blocking (Settings > Saudi VAT Return), with
# their default level. "unknown_tags" is not here: journal items in no known box mean the
# figures are incomplete, so that check always blocks.
CHECKS = [
    ("drafts", "Draft journal entries dated in the period", "warning"),
    ("import_pair", "Imports with only one of the two customs taxes", "warning"),
    ("citizen_id", "Sales to citizens without the customer's national ID", "warning"),
    ("untagged_tax", "Tax lines in no box of the return", "warning"),
    ("ledger_vat", "VAT in the books differs from the form's 15%", "warning"),
    ("correction_limit", "Corrections at or above the correction limit (box 14)", "block"),
    ("overpaid_age", "Overpaid VAT older than 5 years in the corrections", "block"),
    ("manual_14_15", "Manual journal items tagged for boxes 14 or 15", "warning"),
    ("gap", "Gap between the previous return and this one", "warning"),
    ("late_invoices", "Customer invoices of a filed period booked in this one", "warning"),
    ("stale", "Books changed after the figures were read", "warning"),
    ("b2b_vat", "Business customers without a VAT number in box 1", "warning"),
    ("credit_note_origin", "Credit notes without their original invoice", "warning"),
    ("export_sa", "Exports to a customer in Saudi Arabia or without a country", "warning"),
    ("rcm_saudi", "Reverse charge on bills of a vendor in Saudi Arabia", "warning"),
    ("government", "Standard rated invoices to government entities in box 1", "warning"),
    ("einvoice", "Invoices not yet cleared or reported to ZATCA", "warning"),
]
CHECK_SELECTION = [(code, label) for code, label, _level in CHECKS]
CHECK_DEFAULT_LEVEL = {code: level for code, _label, level in CHECKS}
LEVEL_SELECTION = [("off", "Off"), ("warning", "Warning"), ("block", "Blocking")]
# An overpaid VAT can no longer be corrected after 5 years from the end of its calendar year.
OVERPAID_YEARS = 5


def form_vat(box, amount, adjustment):
    """VAT column of an input box, as the ZATCA form computes it.

    Checked against ZATCA's worked example (simplified filing guide, 2023, p.23):
    boxes 1, 7, 8: 15% of (amount - adjustment); box 9 shows the net reverse charge:
    deductible VAT minus VAT due = -15% x adjustment.
    """
    if box in ("1", "7", "8"):
        return RATE * (amount - adjustment)
    if box == "9":
        return -RATE * adjustment
    return 0.0

# States of l10n_sa_edi's ZATCA document (20.0) that mean the invoice was cleared or reported.
PASSED_EDI_STATES = ("accepted", "warning")
