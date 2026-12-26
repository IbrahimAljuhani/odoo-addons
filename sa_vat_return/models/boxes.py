# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The boxes of the ZATCA VAT return form and how each is read from the ledger.

The tags are the ones Odoo's l10n_sa puts on journal items in 17.0 and 18.0: long names such as
"1. Standard Rates 15% (Base)", each in a "+" and a "-" tag. As in Odoo's own tax report, a
journal item counts balance x (-1 if its tag is the "-" one) x (-1 if the item has
tax_tag_invert): sales and purchases both come out positive, so no extra sign is needed here.
17.0 and 18.0 have no tag for boxes 14 and 15 and no tax for box 2 (citizens): box 2 stays at
zero unless a user-made tax carries its tag.
"""
import re

RATE = 0.15

# box: (base tag, tax tag or None, sign applied to the signed balance, section)
INPUT_BOXES = {
    "1": ("1. Standard Rates 15% (Base)", "1. Standard Rates 15% (Tax)", 1, "sale"),
    "2": ("2. Special Sales to Locals (Base)", None, 1, "sale"),
    "3": ("3. Local Sales Subject to 0% (Base)", None, 1, "sale"),
    "4": ("4. Export Sales (Base)", None, 1, "sale"),
    "5": ("5. Exempt Sales (Base)", None, 1, "sale"),
    "7": ("7. Standard rated 15% Purchases (Base)", "7. Standard rated 15% Purchases (Tax)", 1, "purchase"),
    "8": ("8. Taxable Imports 15% Paid to Customs (Base)", "8. Taxable Imports 15% Paid to Customs (Tax)", 1, "purchase"),
    "9": ("9. Imports subject to reverse charge mechanism (Base)",
          "9. Imports subject to reverse charge mechanism (Tax)", 1, "purchase"),
    "10": ("10. Zero Rated Purchases (Base)", None, 1, "purchase"),
    "11": ("11. Exempt Purchases (Base)", None, 1, "purchase"),
}

# No tag for boxes 14 and 15 in 17.0 / 18.0.
MANUAL_TAGS = ()

# Tags of Odoo's report that never hold an amount: the VAT of the 0% and exempt boxes.
UNUSED_TAGS = (
    "2. Special Sales to Locals (Tax)", "3. Local Sales Subject to 0% (Tax)", "4. Export Sales (Tax)",
    "5. Exempt Sales (Tax)", "10. Zero Rated Purchases (Tax)", "11. Exempt Purchases (Tax)",
)

# A tag of the VAT return (not of the withholding report), without its +/- sign.
VAT_TAG = re.compile(r"^\d+\. .+ \((Base|Tax)\)$")
# Withholding taxes (another report) are named so in their tags.
WITHHOLDING_MARK = "Withholding"


def tag_formula(tag):
    """The report formula a tag belongs to: its name without the leading +/-."""
    return (tag.name or "")[1:]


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
