# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The lines of the withholding tax return and how each is read from the ledger (20.0).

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
