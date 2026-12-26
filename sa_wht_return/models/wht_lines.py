# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The lines of the withholding tax return and how each is read from the ledger (19.0).

They are the lines of Odoo's own report (l10n_sa.tax_report_withholding_tax). Each line has two
parts: "Gross" (the company bears the tax: a cash-basis tax on the bill, whose tagged items are in
the cash-basis entry made at payment) and "Deducted" (taken from the supplier: a withholding tax
on the payment). Both are dated at payment, as ZATCA counts the tax in the month of payment.
Signs follow Odoo's report: base = balance of the base tag, tax = - balance of the tax tag.
"""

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


def tag_name(code, part, kind):
    """part "B" (base) or "T" (tax); kind "gross" / "deducted" -> "1(B)_W_G"."""
    return f"{code}({part})_W_{KINDS[kind]}"


def parse_tag(name):
    """"1(T)_W_D" -> ("1", "T", "deducted"), or None for another tag."""
    for code in LINES:
        for kind, letter in KINDS.items():
            for part in ("B", "T"):
                if name == f"{code}({part})_W_{letter}":
                    return code, part, kind
    return None


# Days before the due date when the responsible person is reminded (system parameter
# sa_wht_return.reminder_days). The return is due on the 10th: the default leaves 5 days.
REMINDER_DAYS = 5
# Late payment fine: 1% of the unpaid tax for every 30 days of delay.
LATE_FINE_RATE = 0.01
