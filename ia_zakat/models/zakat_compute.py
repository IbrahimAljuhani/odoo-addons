# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The zakat base of a taxpayer keeping accounts, as the Zakat Collection Regulation (1445H) sets it.

Plain functions, no database: the return model feeds them the amounts read from the books (and the
accountant's manual lines), and the tests feed them the worked examples of the official guides.
Every amount is in the company currency. Articles are those of the Implementing Regulation 1445H.
"""
from decimal import ROUND_HALF_UP, Decimal

HIJRI_DAYS = 354
BASE_RATE = 0.025

# rules that decided the final base, shown on the return with their article
RULE_CALCULATED = "calculated"
RULE_MINIMUM = "minimum"      # art. 27
RULE_MAXIMUM = "maximum"      # art. 28
RULE_NONE = "none"            # art. 27/3: negative base and no adjusted profit


def zakat_rate(date_from, date_to, hijri=False):
    """Zakat rate as a fraction (art. 15/2): 2.5% for a Hijri year, else 2.5% x actual days / 354.

    Never rounded here: a 366-day year gives 0.02584746 (published 2024 statements match it to the
    riyal), rounding it to 2.5777% moves the zakat by a few halalas on large bases."""
    if hijri:
        return BASE_RATE
    days = (date_to - date_from).days + 1
    return BASE_RATE * days / HIJRI_DAYS


def round_halala(amount):
    """Half up to the halala, as a person rounds a printed amount (Python's round() is half even)."""
    return float(Decimal(repr(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _ratio(part, whole):
    return part / whole if whole else 0.0


def allocate_liabilities(v):
    """Liabilities added to the base (art. 25). Returns a dict of the steps.

    - Non-current liabilities are added, less their share that finances non-current assets NOT
      deducted: (non-deducted non-current assets / total non-current assets) x non-current
      liabilities, at most the value of those assets (25/2; guide of 1445 changes, examples 9-10).
    - Current liabilities are not added, except their share that finances current assets that ARE
      deducted: (deducted current assets / total current assets) x current liabilities, at most the
      value of those assets (25/3; examples 11-12).
    - Together, at most the total of the deducted assets (25/4).
    """
    ncl = v.get("noncurrent_liabilities", 0.0)
    nc_total = v.get("noncurrent_assets", 0.0)
    nc_kept = v.get("noncurrent_not_deducted", 0.0)
    excluded = min(_ratio(nc_kept, nc_total) * ncl, nc_kept) if ncl > 0 else 0.0
    ncl_added = ncl - excluded

    cl = v.get("current_liabilities", 0.0)
    ca_total = v.get("current_assets", 0.0)
    ca_deducted = v.get("current_deducted", 0.0)
    cl_added = min(_ratio(ca_deducted, ca_total) * cl, ca_deducted) if cl > 0 and ca_deducted > 0 else 0.0

    deducted = v.get("noncurrent_deducted", 0.0) + ca_deducted
    added = ncl_added + cl_added
    capped = max(min(added, deducted), 0.0) if added > 0 else added
    return {
        "ncl_excluded": excluded,
        "ncl_added": ncl_added,
        "cl_added": cl_added,
        "deducted_total": deducted,
        "liabilities_added": capped,
        "liabilities_capped": added - capped,
    }


def compute_base(v):
    """The zakat base and its steps (arts. 23-28).

    Keys of `v` (all optional, 0 when missing):
      equity                     equity and its equivalents at year end (art. 23/1, 24, 30)
      noncurrent_liabilities     non-current liabilities at year end (art. 23/2, 29)
      noncurrent_assets          total non-current assets
      noncurrent_deducted        non-current assets deducted (art. 26, 31-52)
      noncurrent_not_deducted    non-current assets kept in the base (receivables, debt investments...)
      current_assets             total current assets
      current_deducted           current assets deducted (spare parts not for sale, art. 25/3)
      current_liabilities        total current liabilities
      total_assets               total assets (for the minimum limit)
      book_profit                net profit of the year per the books
      adjustments                adjustments of the profit (zakat and tax charged, disallowed costs...)
    """
    steps = allocate_liabilities(v)
    equity = v.get("equity", 0.0)
    adjustments = v.get("adjustments", 0.0)
    adjusted = v.get("book_profit", 0.0) + adjustments
    deducted = steps["deducted_total"]
    calculated = equity + steps["liabilities_added"] + adjustments - deducted
    not_deducted = v.get("total_assets", 0.0) - deducted
    minimum = min(not_deducted + adjustments, adjusted)
    maximum = equity + adjustments

    base, rule = calculated, RULE_CALCULATED
    if adjusted > 0 and calculated < adjusted:
        base, rule = minimum, RULE_MINIMUM
    if base > maximum:
        base, rule = maximum, RULE_MAXIMUM
    if base <= 0:
        base, rule = 0.0, RULE_NONE
    steps.update({
        "equity": equity,
        "adjustments": adjustments,
        "adjusted_profit": adjusted,
        "base_calculated": calculated,
        "assets_not_deducted": not_deducted,
        "base_minimum": minimum,
        "base_maximum": maximum,
        "base": base,
        "rule": rule,
    })
    return steps


# Investments (arts. 26, 42-47, 55-56, 77; ZATCA guide to the treatment of investments, 1445H)
# kinds whose zakat the company may pay itself to deduct them (arts. 44, 47, 77)
PAY_KINDS = ("foreign", "fund", "not_subject")
INVESTMENT_KINDS = ("saudi", "financing_fund", "foreign", "fund", "not_subject", "sukuk", "gov_sukuk", "deposit",
                    "statutory_deposit", "other")
# reasons, in the order they are tested
REASON_CURRENT = "current"              # art. 42/3/c, 43/a: a current asset is never deducted
REASON_TRADING = "trading"              # art. 42/1
REASON_NEVER = "never"                  # deposits and murabahas, derivatives, currencies (guide p. 113, 118-119)
REASON_GOV_SUKUK = "gov_sukuk"          # decision 2218: the state bears their zakat by refund
REASON_NOT_REGISTERED = "not_registered"  # art. 43/c, 45/2
REASON_NOT_CAPITAL = "not_capital"      # art. 55
REASON_STATUTORY = "statutory_no"       # art. 56
REASON_NOT_PAID = "not_paid"            # art. 44/3, 47/b, 77
REASON_DEDUCTED = "deducted"


def investment_decision(kind, current=False, trading=False, registered=False, capital=False, statutory=False,
                        pay=False):
    """(deducted, reason) of one investment, from the answers of the accountant."""
    if current:
        return False, REASON_CURRENT
    if kind in ("deposit", "other"):
        return False, REASON_NEVER
    if kind == "gov_sukuk":
        return False, REASON_GOV_SUKUK
    if kind == "statutory_deposit":
        # not an investment: art. 56 has its own two conditions, the trading test does not apply
        return (True, REASON_DEDUCTED) if statutory else (False, REASON_STATUTORY)
    if trading:
        return False, REASON_TRADING
    if kind in ("saudi", "financing_fund") and not registered:
        return False, REASON_NOT_REGISTERED
    if kind == "sukuk" and not capital:
        return False, REASON_NOT_CAPITAL
    if kind in PAY_KINDS and not pay:
        return False, REASON_NOT_PAID
    return True, REASON_DEDUCTED


def investment_zakat(investee_base, ownership, rate):
    """The company's share of the zakat of an investee it pays itself (guide ex. 26):
    base of the investee x ownership x rate. `ownership` is a fraction."""
    return max(investee_base, 0.0) * ownership * rate


def compute_zakat(v, date_from, date_to, hijri=False, share=1.0, investments=()):
    """Base, rate and zakat, rounded to the halala once, at the end. `share` = the part of the
    capital subject to zakat (1.0 for a wholly Saudi company).

    `investments`: non-current investments decided by the accountant, each {"amount", "deducted", "zakat"}.
    A deducted one moves its amount from the assets not deducted to the deducted ones (arts. 43-47); the one
    kept stays, so art. 25/2 apportions it. The zakat the company pays for its investments is added after the
    limits of the base, even when there is no base (guide to the return items p. 72; guide to the changes
    p. 36), and follows the share subject to zakat like the base (study of phase 3, 10/1)."""
    moved = sum(i["amount"] for i in investments if i["deducted"])
    if moved:
        v = dict(v)
        v["noncurrent_deducted"] = v.get("noncurrent_deducted", 0.0) + moved
        v["noncurrent_not_deducted"] = v.get("noncurrent_not_deducted", 0.0) - moved
    steps = compute_base(v)
    rate = zakat_rate(date_from, date_to, hijri)
    paid = sum(i["zakat"] for i in investments if i["deducted"])
    steps.update({
        "rate": rate,
        "share": share,
        "investment_deducted": moved,
        # the share applies to the final base, after both limits (art. 13/4)
        "base_share": round_halala(steps["base"] * share),
        "zakat_base_amount": round_halala(steps["base"] * share * rate),
        "investment_zakat": round_halala(paid * share),
        "zakat": round_halala(steps["base"] * share * rate + paid * share),
    })
    return steps

