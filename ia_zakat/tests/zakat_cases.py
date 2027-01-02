# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Worked cases with known answers, shared by the Odoo tests and the offline check.

Sources (public ZATCA guides and published audited statements):
- Z*: General zakat guide 1445H, examples 16-20 (base limits, rate by days).
- G*: Guide to the main changes of the Regulation 1445H, examples 9-12 (art. 25 allocation).
- L*: FY2024 audited statements of listed companies (zakat notes), amounts as printed.
- S1: our demo scenario (_tools/demo/scenario_zakat.py), computed from a real ledger.
Each case: inputs for compute_zakat, the year, and the expected steps (exact, or to the riyal with "~").
"""
from datetime import date

Y2026 = (date(2026, 1, 1), date(2026, 12, 31))   # 365 days
Y2024 = (date(2024, 1, 1), date(2024, 12, 31))   # 366 days (leap)

CASES = [
    ("Z1 minimum limit (guide ex. 16)",
     {"equity": 20000, "noncurrent_liabilities": 30000, "noncurrent_assets": 40000, "noncurrent_deducted": 40000,
      "total_assets": 55000, "book_profit": 19000, "adjustments": 1000},
     Y2026, {}, {"base_calculated": 11000, "base_minimum": 16000, "base_maximum": 21000, "base": 16000,
                 "rule": "minimum"}),
    ("Z2 negative base, adjusted loss: no zakat (ex. 17)",
     {"equity": 30000, "noncurrent_liabilities": 20000, "noncurrent_assets": 55000, "noncurrent_deducted": 55000,
      "total_assets": 70000, "book_profit": -20000, "adjustments": 2000},
     Y2026, {}, {"base_calculated": -3000, "base": 0, "rule": "none", "zakat": 0}),
    ("Z3 base with an adjusted loss (ex. 18)",
     {"equity": 30000, "noncurrent_liabilities": 30000, "noncurrent_assets": 45000, "noncurrent_deducted": 45000,
      "total_assets": 60000, "book_profit": -22000, "adjustments": 4000},
     Y2026, {}, {"base": 19000, "base_maximum": 34000, "rule": "calculated", "zakat": 489.76}),
    ("Z4 rate of a 365-day year (ex. 19)", {}, Y2026, {}, {"rate~4": 0.025777}),
    ("Z5 rate of a first year of 426 days (ex. 20)", {}, (date(2024, 11, 1), date(2025, 12, 31)), {},
     {"rate~4": 0.030085}),
    ("G9 non-current liabilities less the share of a non-deducted asset (25/2)",
     {"noncurrent_liabilities": 6000000, "noncurrent_assets": 8000000, "noncurrent_not_deducted": 2000000,
      "noncurrent_deducted": 6000000},
     Y2026, {}, {"ncl_excluded": 1500000, "ncl_added": 4500000, "liabilities_added": 4500000}),
    ("G10 exclusion capped at the asset value (25/2), total capped at the deductions (25/4)",
     {"noncurrent_liabilities": 6000000, "noncurrent_assets": 5000000, "noncurrent_not_deducted": 1000000,
      "noncurrent_deducted": 4000000},
     Y2026, {}, {"ncl_excluded": 1000000, "ncl_added": 5000000, "liabilities_added": 4000000}),
    ("G11 current liabilities added for a deducted current asset (25/3)",
     {"current_liabilities": 8000000, "current_assets": 10000000, "current_deducted": 4000000},
     Y2026, {}, {"cl_added": 3200000, "liabilities_added": 3200000}),
    ("G12 current addition capped at the asset value (25/3)",
     {"current_liabilities": 3000000, "current_assets": 2000000, "current_deducted": 1000000},
     Y2026, {}, {"cl_added": 1000000}),
    # Luberef FY2024, SAR '000: provisions (61,935) counted with equity (art. 24); the current assets total is
    # set to the spare parts so the formula gives the printed 76,533 of current liabilities added.
    ("L1 Luberef 2024: art. 25/3 addition, minimum = adjusted profit",
     {"equity": 4397459 + 61935, "noncurrent_liabilities": 1331037, "noncurrent_assets": 4884429 + 4887,
      "noncurrent_deducted": 4884429 + 4887, "current_liabilities": 76533, "current_assets": 111378,
      "current_deducted": 111378, "total_assets": 4884429 + 4887 + 111378 + 2000000, "book_profit": 972028},
     Y2024, {}, {"base_calculated": 866270, "base": 972028, "rule": "minimum"}),
    ("L2 SAL 2024: leap-year rate 366/354",
     {"equity": 2746913, "noncurrent_assets": 1275074, "noncurrent_deducted": 1275074, "book_profit": 694477,
      "total_assets": 1275074},
     Y2024, {}, {"base": 1471839, "zakat~0": 38043}),
    ("L3 Al Wasatah 2024: Saudi share 70.4% of the base",
     {"equity": 130330720}, Y2024, {"share": 0.704}, {"base": 130330720, "zakat~0": 2371577}),
    ("S1 demo ledger (scenario zakat, zk20): maximum = calculated",
     {"equity": 1017500, "noncurrent_liabilities": 230000, "noncurrent_assets": 96000, "noncurrent_deducted": 96000,
      "total_assets": 1385500, "book_profit": 394500, "adjustments": 7500},
     Y2026, {}, {"liabilities_added": 96000, "adjusted_profit": 402000, "base": 1025000, "base_maximum": 1025000,
                 "zakat": 26421.26}),
    # Mixed ownership (phase 2): the share applies to the final base, after both limits (art. 13/4; L3).
    ("M1 demo ledger, 60% subject to zakat",
     {"equity": 1017500, "noncurrent_liabilities": 230000, "noncurrent_assets": 96000, "noncurrent_deducted": 96000,
      "total_assets": 1385500, "book_profit": 394500, "adjustments": 7500},
     Y2026, {"share": 0.6}, {"base": 1025000, "base_share": 615000, "rule": "calculated", "zakat": 15852.75}),
    ("M2 minimum limit, then half subject to zakat: the share does not change the rule",
     {"equity": 20000, "noncurrent_liabilities": 30000, "noncurrent_assets": 40000, "noncurrent_deducted": 40000,
      "total_assets": 55000, "book_profit": 19000, "adjustments": 1000},
     Y2026, {"share": 0.5}, {"base": 16000, "base_share": 8000, "rule": "minimum", "zakat": 206.21}),
    ("M3 nothing subject to zakat (wholly income tax, art. 6/1)",
     {"equity": 1017500, "noncurrent_liabilities": 230000, "noncurrent_assets": 96000, "noncurrent_deducted": 96000,
      "total_assets": 1385500, "book_profit": 394500, "adjustments": 7500},
     Y2026, {"share": 0.0}, {"base": 1025000, "base_share": 0, "zakat": 0}),
    ("M4 wholly subject to zakat: same as S1",
     {"equity": 1017500, "noncurrent_liabilities": 230000, "noncurrent_assets": 96000, "noncurrent_deducted": 96000,
      "total_assets": 1385500, "book_profit": 394500, "adjustments": 7500},
     Y2026, {"share": 1.0}, {"base_share": 1025000, "zakat": 26421.26}),
    # Investments (phase 3). The demo ledger plus two non-current investments bought from the bank (300,000):
    # a registered Saudi subsidiary (200,000) and a company in the UAE (100,000, 20% owned, base 500,000).
    ("I1 both deducted, the zakat of the foreign one paid after the limits",
     {"equity": 1017500, "noncurrent_liabilities": 230000, "noncurrent_assets": 396000, "noncurrent_deducted": 96000,
      "noncurrent_not_deducted": 300000, "total_assets": 1385500, "book_profit": 394500, "adjustments": 7500},
     Y2026, {"investments": [{"amount": 200000, "deducted": True, "zakat": 0.0},
                             {"amount": 100000, "deducted": True, "zakat": 500000 * 0.2 * 365 / 354 * 0.025}]},
     {"investment_deducted": 300000, "liabilities_added": 230000, "base": 859000, "zakat_base_amount": 22142.30,
      "investment_zakat": 2577.68, "zakat": 24719.99}),
    ("I2 the foreign one kept: apportioned by art. 25/2",
     {"equity": 1017500, "noncurrent_liabilities": 230000, "noncurrent_assets": 396000, "noncurrent_deducted": 96000,
      "noncurrent_not_deducted": 300000, "total_assets": 1385500, "book_profit": 394500, "adjustments": 7500},
     Y2026, {"investments": [{"amount": 200000, "deducted": True, "zakat": 0.0},
                             {"amount": 100000, "deducted": False, "zakat": 0.0}]},
     {"investment_deducted": 200000, "ncl_excluded": 58080.81, "base": 900919.19, "investment_zakat": 0,
      "zakat": 23222.85}),
    ("I3 no base (loss), the zakat of a paid investment is still due (guide to the changes p. 36)",
     {"equity": 30000, "noncurrent_liabilities": 20000, "noncurrent_assets": 55000, "noncurrent_deducted": 45000,
      "noncurrent_not_deducted": 10000, "total_assets": 70000, "book_profit": -20000, "adjustments": 2000},
     Y2026, {"investments": [{"amount": 10000, "deducted": True, "zakat": 1000.0}]},
     {"base": 0, "rule": "none", "zakat_base_amount": 0, "investment_zakat": 1000, "zakat": 1000}),
    ("I4 mixed ownership: the zakat of the investment follows the share (study 10/1)",
     {"equity": 1017500, "noncurrent_liabilities": 230000, "noncurrent_assets": 396000, "noncurrent_deducted": 96000,
      "noncurrent_not_deducted": 300000, "total_assets": 1385500, "book_profit": 394500, "adjustments": 7500},
     Y2026, {"share": 0.6, "investments": [{"amount": 200000, "deducted": True, "zakat": 0.0},
                                           {"amount": 100000, "deducted": True,
                                            "zakat": 500000 * 0.2 * 365 / 354 * 0.025}]},
     {"zakat_base_amount": 13285.38, "investment_zakat": 1546.61, "zakat": 14831.99}),
]

# investment_decision: (name, kwargs, (deducted, reason)), from the guide to the treatment of investments 1445H
DECISIONS = [
    ("ex. 8 Saudi subsidiary, equity method, registered", {"kind": "saudi", "registered": True},
     (True, "deducted")),
    ("ex. 19 Saudi company not registered with ZATCA", {"kind": "saudi"}, (False, "not_registered")),
    ("ex. 17 investment classified as a current asset", {"kind": "saudi", "registered": True, "current": True},
     (False, "current")),
    ("art. 42: held for trading", {"kind": "saudi", "registered": True, "trading": True}, (False, "trading")),
    ("ex. 14 financing fund licensed and registered", {"kind": "financing_fund", "registered": True},
     (True, "deducted")),
    ("ex. 9 foreign company, zakat not paid by the company", {"kind": "foreign"}, (False, "not_paid")),
    ("ex. 26 foreign company, zakat paid with a certificate", {"kind": "foreign", "pay": True}, (True, "deducted")),
    ("ex. 27 investment fund, the company pays its share", {"kind": "fund", "pay": True}, (True, "deducted")),
    ("art. 47 Saudi entity not subject to zakat, not paid", {"kind": "not_subject"}, (False, "not_paid")),
    ("art. 55 sukuk the issuer treats as capital", {"kind": "sukuk", "capital": True}, (True, "deducted")),
    ("ex. 36 sukuk treated as a debt by the issuer", {"kind": "sukuk"}, (False, "not_capital")),
    ("ex. 41 government sukuk (decision 2218)", {"kind": "gov_sukuk"}, (False, "gov_sukuk")),
    ("ex. 38 deposit or murabaha, even non-current", {"kind": "deposit"}, (False, "never")),
    ("ex. 40 derivative", {"kind": "other"}, (False, "never")),
    ("art. 56 statutory deposit, required, no return", {"kind": "statutory_deposit", "statutory": True},
     (True, "deducted")),
    ("art. 56 deposit earning a return", {"kind": "statutory_deposit"}, (False, "statutory_no")),
    # Investment zakat of the guide ex. 26: 66,322,511 x 60% x 2.5777% = 1,025,757.22
]


def check_case(compute_zakat, case):
    """[(key, expected, got)] of the differences; empty when the case passes."""
    _name, values, (date_from, date_to), kwargs, expected = case
    got = compute_zakat(values, date_from, date_to, **kwargs)
    wrong = []
    for key, want in expected.items():
        name, _, digits = key.partition("~")
        value = got[name]
        if digits:
            ok = round(value, int(digits) + (2 if name == "rate" else 0)) == round(want, int(digits) + (2 if name == "rate" else 0))
        elif isinstance(want, str):
            ok = value == want
        else:
            ok = abs(value - want) < 0.005
        if not ok:
            wrong.append((key, want, value))
    return wrong
