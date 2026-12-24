# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The lines of the withholding tax return and how each is read from the ledger (17.0).

They are the lines of ZATCA's form. In 17.0 the Saudi chart has 14 withholding taxes, each with
its own tags (e.g. "Withholding Tax 5% (Rental) (Base)"), grouped here into the 8 lines. The tax
is booked on the bill and borne by the company (the "Gross" part): 17.0 has no withholding on
payment, so the "Deducted" part stays at zero. ZATCA counts the tax in the month of payment, so
each payment counts its share of the bill, as a cash-basis tax would.
Signs: base and tax = balance of the tagged items (a refund lowers them).
"""
import re

# The lines, as a literal list so the translation tools see the labels.
LINE_SELECTION = [
    ("1", "1. Rent"),
    ("2", "2. Air tickets, air freight and maritime freight"),
    ("3", "3. Technical and consulting services and international telecommunication services"),
    ("4", "4. Dividends"),
    ("5", "5. Interest on loan, insurance and reinsurance premium"),
    ("6", "6. Royalty"),
    ("7", "7. Any other payments"),
    ("8", "8. Management fees"),
]
# code: rate %
RATES = {"1": 5.0, "2": 5.0, "3": 5.0, "4": 5.0, "5": 5.0, "6": 15.0, "7": 15.0, "8": 20.0}
LINES = [code for code, _label in LINE_SELECTION]

# The two ways of withholding.
KINDS = {"gross": "G", "deducted": "D"}
KIND_SELECTION = [("gross", "Gross (borne by the company)"), ("deducted", "Deducted from the supplier")]


# 17.0 tags, without their "+"/"-" sign and their "(Base)"/"(Tax)" suffix -> line code.
TAG_STEMS = {
    "Withholding Tax 5% (Rental)": "1",
    "Withholding Tax 5% (Tickets or Air Freight)": "2",
    "Withholding Tax 5% (Tickets or Sea Freight)": "2",
    "Withholding Tax 5% (Consulting and Technical)": "3",
    "Withholding Tax 5% (International Telecommunication)": "3",
    "Withholding Tax 5% (Distributed Profits)": "4",
    "Withholding Tax 5% (Return from Loans)": "5",
    "Withholding Tax 5% (Insurance & Reinsurance)": "5",
    "Withholding Tax 15% (Royalties)": "6",
    "Withholding Tax 15% (Paid Services from Main Branch)": "7",
    "Withholding Tax 15% (Paid Services from another branch)": "7",
    "Withholding Tax 15% (Others)": "7",
    "Withholding Tax 20% (Managerial)": "8",
}
_TAG_RE = re.compile(r"^[+-]?(?P<stem>.*?)\s?\((?P<part>Base|Tax)\)$")


def parse_tag(name):
    """"+Withholding Tax 5% (Rental) (Tax)" -> ("1", "T", "gross"), or None for another tag."""
    match = _TAG_RE.match(name or "")
    code = match and TAG_STEMS.get(match["stem"])
    return (code, match["part"][0], "gross") if code else None


# Days before the due date when the responsible person is reminded (system parameter
# sa_wht_return.reminder_days). The return is due on the 10th: the default leaves 5 days.
REMINDER_DAYS = 5
# Late payment fine: 1% of the unpaid tax for every 30 days of delay.
LATE_FINE_RATE = 0.01
