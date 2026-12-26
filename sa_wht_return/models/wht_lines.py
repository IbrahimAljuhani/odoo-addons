# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The lines of the withholding tax return and how each is read from the ledger (18.0).

They are the 8 lines of Odoo's withholding report; the ZATCA form has 13 types of payment. In
18.0 the Saudi chart has 13 withholding taxes, one per type of the form, each with its own tags
(e.g. "Withholding Tax 5% (Rental) (Base)"): the tag gives the type, the type gives the line. The tax
is booked on the bill and borne by the company (the "Gross" part): 18.0 has no withholding on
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

# The form of the ZATCA e-service, in its order: 13 types of payment. Odoo's lines group some of
# them (line 2 = air + maritime freight, 3 = technical or consulting + international telephone,
# 5 = loan returns + insurance, 7 = head office + related company + other payments).
PORTAL_SELECTION = [
    ("rent", "Rent"),
    ("royalty", "Royalty"),
    ("management", "Management fees"),
    ("air", "Air tickets or air freight"),
    ("sea", "Tickets or maritime freight"),
    ("telecom", "International telephone services"),
    ("head_office", "Services paid to the head office"),
    ("related", "Services paid to a related company"),
    ("dividends", "Dividends"),
    ("technical", "Technical or consulting services"),
    ("loan", "Loan returns"),
    ("insurance", "Insurance or reinsurance premium"),
    ("other", "Any other payments"),
]
PORTAL_TYPES = [code for code, _label in PORTAL_SELECTION]
# portal type: Odoo line
PORTAL_LINE = {
    "rent": "1", "royalty": "6", "management": "8", "air": "2", "sea": "2", "telecom": "3",
    "head_office": "7", "related": "7", "dividends": "4", "technical": "3", "loan": "5",
    "insurance": "5", "other": "7",
}
# Odoo line: the portal type used when nothing says which of its types a payment is. Also how the
# supplier types of 1.0.0 (the 8 line codes) are read since 1.1.0.
LINE_DEFAULT_PORTAL = {
    "1": "rent", "2": "air", "3": "technical", "4": "dividends", "5": "loan", "6": "royalty",
    "7": "other", "8": "management",
}


def portal_rate(portal_type):
    return RATES[PORTAL_LINE[portal_type]]


def portal_type_for(supplier_type, code):
    """The row of the ZATCA form for a payment on Odoo line `code`: the supplier's type when it
    belongs to that line, else the line's default."""
    if supplier_type and PORTAL_LINE.get(supplier_type) == code:
        return supplier_type
    return LINE_DEFAULT_PORTAL.get(code)


# The two ways of withholding.
KINDS = {"gross": "G", "deducted": "D"}
KIND_SELECTION = [("gross", "Gross (borne by the company)"), ("deducted", "Deducted from the supplier")]


# 18.0 tags, without their "+"/"-" sign and their "(Base)"/"(Tax)" suffix -> type of the ZATCA form.
# "another branch" is the form's "services paid to a related company" (our reading: the form has no
# other row for services from a branch that is not the head office).
TAG_STEMS = {
    "Withholding Tax 5% (Rental)": "rent",
    "Withholding Tax 5% (Tickets or Air Freight)": "air",
    "Withholding Tax 5% (Tickets or Sea Freight)": "sea",
    "Withholding Tax 5% (Consulting and Technical)": "technical",
    "Withholding Tax 5% (International Telecommunication)": "telecom",
    "Withholding Tax 5% (Distributed Profits)": "dividends",
    "Withholding Tax 5% (Return from Loans)": "loan",
    "Withholding Tax 5% (Insurance & Reinsurance)": "insurance",
    "Withholding Tax 15% (Royalties)": "royalty",
    "Withholding Tax 15% (Paid Services from Main Branch)": "head_office",
    "Withholding Tax 15% (Paid Services from another branch)": "related",
    "Withholding Tax 15% (Others)": "other",
    "Withholding Tax 20% (Managerial)": "management",
}
_TAG_RE = re.compile(r"^[+-]?(?P<stem>.*?)\s?\((?P<part>Base|Tax)\)$")


def tag_portal_type(name):
    """"+Withholding Tax 5% (Rental) (Tax)" -> "rent", or None for another tag."""
    match = _TAG_RE.match(name or "")
    return match and TAG_STEMS.get(match["stem"]) or None


def parse_tag(name):
    """"+Withholding Tax 5% (Rental) (Tax)" -> ("1", "T", "gross"), or None for another tag."""
    ptype = tag_portal_type(name)
    return (PORTAL_LINE[ptype], _TAG_RE.match(name)["part"][0], "gross") if ptype else None


# Days before the due date when the responsible person is reminded (system parameter
# sa_wht_return.reminder_days). The return is due on the 10th: the default leaves 5 days.
REMINDER_DAYS = 5
# Late payment fine: 1% of the unpaid tax for every 30 days of delay.
LATE_FINE_RATE = 0.01
