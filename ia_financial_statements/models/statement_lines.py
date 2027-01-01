# Copyright 2027 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""The lines of the five statements.

The line codes are the element names of a published reporting template (the small-company set:
statement of financial position by current/non-current, profit or loss by function, other
comprehensive income net of tax, indirect cash flows, changes in equity), without their prefix.
They are data, never shown as a translated word: the labels are English here and translated in
i18n like every other string.

Kinds:
- "title": a heading, no amount;
- "line": an amount taken from the mapped accounts (`side` says which side is shown positive);
- "total": a sum of other codes of the same statement, each with + or -;
- "calc": an amount computed by the engine (cash flows, non-controlling shares).
"""
from odoo.tools.translate import LazyTranslate

_lt = LazyTranslate(__name__)

CODE_PREFIX = "mci-sas_"
# codes that are ours, not the template's: the template code to show instead ("" = none)
TEMPLATE_CODE = {
    "CashAndCashEquivalentsBeginning": "CashAndCashEquivalents",
    "CashAndCashEquivalentsEnd": "CashAndCashEquivalents",
    "OtherComprehensiveIncomeAbstract": "",
}


def template_code(code):
    code = TEMPLATE_CODE.get(code, code)
    return CODE_PREFIX + code if code else ""

BALANCE_SHEET = [
    ("AssetsAbstract", "title", _lt("Assets"), None),
    ("CurrentAssetsAbstract", "title", _lt("Current assets"), None),
    ("CashAndBankBalances", "line", _lt("Cash and cash equivalents"), "debit"),
    ("CurrentAmountReceivablesFromCustomers", "line", _lt("Amounts due from customers"), "debit"),
    ("CurrentAdvancePaymentsToVendors", "line", _lt("Advance payments to vendors"), "debit"),
    ("InventoriesCurrent", "line", _lt("Inventories"), "debit"),
    ("CurrentFinancialAssetsAtFairValueThroughProfitOrLoss", "line",
     _lt("Investments at fair value through profit or loss"), "debit"),
    ("OtherCurrentAssets", "line", _lt("Other current assets"), "debit"),
    ("CurrentAssets", "total", _lt("Total current assets"),
     "+CashAndBankBalances +CurrentAmountReceivablesFromCustomers +CurrentAdvancePaymentsToVendors "
     "+InventoriesCurrent +CurrentFinancialAssetsAtFairValueThroughProfitOrLoss +OtherCurrentAssets"),
    ("NonCurrentAssetsAbstract", "title", _lt("Non-current assets"), None),
    ("PropertyPlantAndEquipment", "line", _lt("Property, plant and equipment"), "debit"),
    ("IntangibleAssetsOtherThanGoodwill", "line", _lt("Intangible assets other than goodwill"), "debit"),
    ("InvestmentProperties", "line", _lt("Investment properties"), "debit"),
    ("InvestmentAccountedForUsingEquityMethod", "line", _lt("Investments accounted for using the equity method"),
     "debit"),
    ("NonCurrentReceivables", "line", _lt("Non-current receivables"), "debit"),
    ("OtherNonCurrentAssets", "line", _lt("Other non-current assets"), "debit"),
    ("NonCurrentAssets", "total", _lt("Total non-current assets"),
     "+PropertyPlantAndEquipment +IntangibleAssetsOtherThanGoodwill +InvestmentProperties "
     "+InvestmentAccountedForUsingEquityMethod +NonCurrentReceivables +OtherNonCurrentAssets"),
    ("Assets", "total", _lt("Total assets"), "+CurrentAssets +NonCurrentAssets"),
    ("LiabilitiesAndEquityAbstract", "title", _lt("Equity and liabilities"), None),
    ("LiabilitiesAbstract", "title", _lt("Liabilities"), None),
    ("CurrentLiabilitiesAbstract", "title", _lt("Current liabilities"), None),
    ("DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueCurrent", "line",
     _lt("Debt securities, term loans, borrowings and sukuk issued, current"), "credit"),
    ("CurrentAmountPayablesToSuppliersAndVendors", "line", _lt("Amounts due to suppliers and vendors"), "credit"),
    ("ZakatPayable", "line", _lt("Zakat payable"), "credit"),
    ("TaxPayable", "line", _lt("Taxes payable"), "credit"),
    ("OtherCurrentLiabilities", "line", _lt("Other current liabilities"), "credit"),
    ("CurrentLiabilities", "total", _lt("Total current liabilities"),
     "+DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueCurrent +CurrentAmountPayablesToSuppliersAndVendors "
     "+ZakatPayable +TaxPayable +OtherCurrentLiabilities"),
    ("NonCurrentLiabilitiesAbstract", "title", _lt("Non-current liabilities"), None),
    ("DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueNonCurrent", "line",
     _lt("Debt securities, term loans, borrowings and sukuk issued, non-current"), "credit"),
    ("ProvisionsForEmployeeBenefitsNonCurrent", "line", _lt("Employee benefit obligations"), "credit"),
    ("DeferredTaxLiabilities", "line", _lt("Deferred tax liabilities"), "credit"),
    ("OtherNonCurrentLiabilities", "line", _lt("Other non-current liabilities"), "credit"),
    ("NonCurrentLiabilities", "total", _lt("Total non-current liabilities"),
     "+DebtSecuritiesTermLoansBorrowingsAndSukuksInIssueNonCurrent +ProvisionsForEmployeeBenefitsNonCurrent "
     "+DeferredTaxLiabilities +OtherNonCurrentLiabilities"),
    ("Liabilities", "total", _lt("Total liabilities"), "+CurrentLiabilities +NonCurrentLiabilities"),
    ("EquityAbstract", "title", _lt("Equity"), None),
    ("Capital", "line", _lt("Capital"), "credit"),
    ("RetainedEarningsAccumulatedLosses", "line", _lt("Retained earnings (accumulated losses)"), "credit"),
    ("StatutoryReserve", "line", _lt("Statutory reserve"), "credit"),
    ("OtherComponentsOfEquity", "line", _lt("Other components of equity"), "credit"),
    ("EquityAttributableToOwnersOfParent", "total", _lt("Equity attributable to owners of the parent"),
     "+Capital +RetainedEarningsAccumulatedLosses +StatutoryReserve +OtherComponentsOfEquity"),
    ("NonControllingInterests", "line", _lt("Non-controlling interests"), "credit"),
    ("Equity", "total", _lt("Total equity"), "+EquityAttributableToOwnersOfParent +NonControllingInterests"),
    ("LiabilitiesAndEquity", "total", _lt("Total equity and liabilities"), "+Liabilities +Equity"),
]

PROFIT_LOSS = [
    ("SalesRevenue", "line", _lt("Sales / revenue"), "credit"),
    ("CostOfSales", "line", _lt("Cost of sales"), "debit"),
    ("GrossProfitLoss", "total", _lt("Gross profit (loss)"), "+SalesRevenue -CostOfSales"),
    ("GainsLossesOnDisposalsOfInvestments", "line", _lt("Gains (losses) on disposals of investments"), "credit"),
    ("GainsLossesOnDisposalsOfInvestmentProperties", "line",
     _lt("Gains (losses) on disposals of investment properties"), "credit"),
    ("ShareOfProfitLossOfAssociatesAccountedForUsingEquityMethod", "line",
     _lt("Share of profit (loss) of associates"), "credit"),
    ("OtherIncome", "line", _lt("Other income"), "credit"),
    ("RevenueAndOperatingIncome", "total", _lt("Profit before expenses"),
     "+GrossProfitLoss +GainsLossesOnDisposalsOfInvestments +GainsLossesOnDisposalsOfInvestmentProperties "
     "+ShareOfProfitLossOfAssociatesAccountedForUsingEquityMethod +OtherIncome"),
    ("OperatingExpensesAbstract", "title", _lt("Expenses"), None),
    ("SellingAndDistributionExpenses", "line", _lt("Selling and distribution expenses"), "debit"),
    ("GeneralAndAdministrativeExpenses", "line", _lt("General and administrative expenses"), "debit"),
    ("FinanceCosts", "line", _lt("Finance costs"), "debit"),
    ("OtherExpenseByFunction", "line", _lt("Other expenses"), "debit"),
    ("OperatingExpenses", "total", _lt("Total expenses"),
     "+SellingAndDistributionExpenses +GeneralAndAdministrativeExpenses +FinanceCosts +OtherExpenseByFunction"),
    ("ProfitLossBeforeZakatAndIncomeTax", "total", _lt("Profit (loss) before zakat and income tax"),
     "+RevenueAndOperatingIncome -OperatingExpenses"),
    ("ZakatExpenses", "line", _lt("Zakat"), "debit"),
    ("IncomeTaxExpenses", "line", _lt("Income tax"), "debit"),
    ("ProfitLoss", "total", _lt("Profit (loss) for the period"),
     "+ProfitLossBeforeZakatAndIncomeTax -ZakatExpenses -IncomeTaxExpenses"),
    ("ProfitLossAttributableToNonControllingInterests", "calc",
     _lt("Profit (loss) attributable to non-controlling interests"), None),
    ("ProfitLossAttributableToOwnersOfParent", "total", _lt("Profit (loss) attributable to owners of the parent"),
     "+ProfitLoss -ProfitLossAttributableToNonControllingInterests"),
]

COMPREHENSIVE_INCOME = [
    ("ProfitLoss", "calc", _lt("Profit (loss) for the period"), None),
    ("OtherComprehensiveIncomeAbstract", "title", _lt("Other comprehensive income"), None),
    ("OtherComprehensiveIncomeNetOfTaxGainsLossesOnRemeasurementsOfDefinedBenefitPlans", "line",
     _lt("Gains (losses) on remeasurements of defined benefit plans"), "credit"),
    ("OtherComprehensiveIncomeNetOfTaxGainOnTheRevaluationOfLandAndBuildings", "line",
     _lt("Gains (losses) on revaluation of property, plant and equipment"), "credit"),
    ("ComprehensiveIncome", "total", _lt("Total comprehensive income for the period"),
     "+ProfitLoss +OtherComprehensiveIncomeNetOfTaxGainsLossesOnRemeasurementsOfDefinedBenefitPlans "
     "+OtherComprehensiveIncomeNetOfTaxGainOnTheRevaluationOfLandAndBuildings"),
    ("ComprehensiveIncomeAttributableToNonControllingInterests", "calc",
     _lt("Comprehensive income attributable to non-controlling interests"), None),
    ("ComprehensiveIncomeAttributableToOwnersOfParent", "total",
     _lt("Comprehensive income attributable to owners of the parent"),
     "+ComprehensiveIncome -ComprehensiveIncomeAttributableToNonControllingInterests"),
]

CASH_FLOWS = [
    ("ProfitLoss", "calc", _lt("Profit (loss) for the period"), None),
    ("AdjustmentsForNonCashIncomeAndExpensesAbstract", "title", _lt("Adjustments for non-cash income and expenses"),
     None),
    ("AdjustmentsForDepreciationOfPropertyPlantAndEquipment", "calc",
     _lt("Depreciation of property, plant and equipment"), None),
    ("AdjustmentsForImpairmentLoss", "calc", _lt("Impairment loss"), None),
    ("AdjustmentsForAmortisationOfIntangibles", "calc", _lt("Amortisation of intangible assets"), None),
    ("AdjustmentsForGainLossOnSaleOfPropertyPlantAndEquipment", "calc",
     _lt("(Gain) loss on sale of property, plant and equipment"), None),
    ("OtherAdjustmentsForNonCashItems", "calc", _lt("Other non-cash items"), None),
    ("AdjustmentsForWorkingCapitalChangesAbstract", "title", _lt("Changes in working capital"), None),
    ("AdjustmentsForDecreaseIncreaseInTradeAndOtherReceivables", "calc",
     _lt("(Increase) decrease in trade and other receivables"), None),
    ("AdjustmentsForDecreaseIncreaseInInventories", "calc", _lt("(Increase) decrease in inventories"), None),
    ("AdjustmentsForIncreaseDecreaseInTradeAndOtherPayables", "calc",
     _lt("Increase (decrease) in trade and other payables"), None),
    ("CashFlowsFromUsedInOperatingActivities", "total", _lt("Net cash from (used in) operating activities"),
     "+ProfitLoss +AdjustmentsForDepreciationOfPropertyPlantAndEquipment +AdjustmentsForImpairmentLoss "
     "+AdjustmentsForAmortisationOfIntangibles +AdjustmentsForGainLossOnSaleOfPropertyPlantAndEquipment "
     "+OtherAdjustmentsForNonCashItems +AdjustmentsForDecreaseIncreaseInTradeAndOtherReceivables "
     "+AdjustmentsForDecreaseIncreaseInInventories +AdjustmentsForIncreaseDecreaseInTradeAndOtherPayables"),
    ("ProceedsFromSalesOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities", "calc",
     _lt("Proceeds from sale of property, plant and equipment"), None),
    ("PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities", "calc",
     _lt("Purchase of property, plant and equipment"), None),
    ("OtherInflowsOutflowsOfCashClassifiedAsInvestingActivities", "calc",
     _lt("Other inflows (outflows) of cash, investing activities"), None),
    ("CashFlowsFromUsedInInvestingActivities", "total", _lt("Net cash from (used in) investing activities"),
     "+ProceedsFromSalesOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities "
     "+PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities "
     "+OtherInflowsOutflowsOfCashClassifiedAsInvestingActivities"),
    ("ProceedsFromIssuingShares", "calc", _lt("Proceeds from issuing shares"), None),
    ("ProceedsFromDebtSecuritiesTermLoansBorrowingsSukuksAndMurabahasClassifiedAsFinancingActivities", "calc",
     _lt("Proceeds from debt securities, loans, sukuk and murabaha"), None),
    ("RepaymentOfDebtSecuritiesTermLoansBorrowingsSukuksAndMurabahasClassifiedAsFinancingActivities", "calc",
     _lt("Repayment of debt securities, loans, sukuk and murabaha"), None),
    ("DividendsPaidToEquityHoldersOfParentClassifiedAsFinancingActivities", "calc", _lt("Dividends paid"), None),
    ("OtherInflowsOutflowsOfCashClassifiedAsFinancingActivities", "calc",
     _lt("Other inflows (outflows) of cash, financing activities"), None),
    ("CashFlowsFromUsedInFinancingActivities", "total", _lt("Net cash from (used in) financing activities"),
     "+ProceedsFromIssuingShares "
     "+ProceedsFromDebtSecuritiesTermLoansBorrowingsSukuksAndMurabahasClassifiedAsFinancingActivities "
     "+RepaymentOfDebtSecuritiesTermLoansBorrowingsSukuksAndMurabahasClassifiedAsFinancingActivities "
     "+DividendsPaidToEquityHoldersOfParentClassifiedAsFinancingActivities "
     "+OtherInflowsOutflowsOfCashClassifiedAsFinancingActivities"),
    ("IncreaseDecreaseInCashAndCashEquivalents", "total", _lt("Net increase (decrease) in cash and cash equivalents"),
     "+CashFlowsFromUsedInOperatingActivities +CashFlowsFromUsedInInvestingActivities "
     "+CashFlowsFromUsedInFinancingActivities"),
    ("CashAndCashEquivalentsBeginning", "calc", _lt("Cash and cash equivalents at the beginning of the period"),
     None),
    ("CashAndCashEquivalentsEnd", "total", _lt("Cash and cash equivalents at the end of the period"),
     "+CashAndCashEquivalentsBeginning +IncreaseDecreaseInCashAndCashEquivalents"),
]

# The changes in equity are a table: one column per equity line, one row per movement.
EQUITY_COLUMNS = [
    ("Capital", _lt("Capital")),
    ("RetainedEarningsAccumulatedLosses", _lt("Retained earnings (accumulated losses)")),
    ("StatutoryReserve", _lt("Statutory reserve")),
    ("OtherComponentsOfEquity", _lt("Other components of equity")),
    ("EquityAttributableToOwnersOfParent", _lt("Equity attributable to owners of the parent")),
    ("NonControllingInterests", _lt("Non-controlling interests")),
    ("Equity", _lt("Total equity")),
]
EQUITY_ROWS = [
    ("opening", _lt("Equity at the beginning of the period")),
    ("profit", _lt("Profit (loss) for the period")),
    ("oci", _lt("Other comprehensive income")),
    ("comprehensive", _lt("Total comprehensive income for the period")),
    ("reserve", _lt("Transfer to (from) the statutory reserve")),
    ("dividends", _lt("Dividends")),
    ("other", _lt("Other changes in equity")),
    ("change", _lt("Total increase (decrease) in equity")),
    ("closing", _lt("Equity at the end of the period")),
]

STATEMENTS = {
    "balance_sheet": (_lt("Statement of Financial Position"), BALANCE_SHEET),
    "profit_loss": (_lt("Statement of Profit or Loss"), PROFIT_LOSS),
    "comprehensive_income": (_lt("Statement of Other Comprehensive Income"), COMPREHENSIVE_INCOME),
    "cash_flows": (_lt("Statement of Cash Flows"), CASH_FLOWS),
    "equity": (_lt("Statement of Changes in Equity"), None),
}

# A mapping target that is not a line of its own: dividends declared, shown inside retained earnings.
DIVIDENDS = "DividendsDeclared"
OCI_LINES = ("OtherComprehensiveIncomeNetOfTaxGainsLossesOnRemeasurementsOfDefinedBenefitPlans",
             "OtherComprehensiveIncomeNetOfTaxGainOnTheRevaluationOfLandAndBuildings")
BS_LINES = tuple(c for c, k, _l, _s in BALANCE_SHEET if k == "line")
PL_LINES = tuple(c for c, k, _l, _s in PROFIT_LOSS if k == "line")
# balance sheet accounts may go to a balance sheet line, an OCI line or dividends; income and expense
# accounts only to a profit or loss line
BS_TARGETS = BS_LINES + OCI_LINES + (DIVIDENDS,)
PL_TARGETS = PL_LINES


def map_selection():
    """(code, label) of every line an account can be mapped to, for the mapping model."""
    out = [(c, lbl) for c, k, lbl, _s in BALANCE_SHEET if k == "line"]
    out += [(c, lbl) for c, k, lbl, _s in COMPREHENSIVE_INCOME if k == "line"]
    out.append((DIVIDENDS, _lt("Dividends declared (in retained earnings)")))
    out += [(c, lbl) for c, k, lbl, _s in PROFIT_LOSS if k == "line"]
    return out


# Fallback when an account has no mapping of its own and no default: its account type.
# `sure` types land where they belong; the others are listed in the checks for the accountant.
TYPE_FALLBACK = {
    "asset_cash": ("CashAndBankBalances", True),
    "asset_receivable": ("CurrentAmountReceivablesFromCustomers", True),
    "asset_current": ("OtherCurrentAssets", False),
    "asset_prepayments": ("OtherCurrentAssets", False),
    "asset_non_current": ("OtherNonCurrentAssets", False),
    "asset_fixed": ("PropertyPlantAndEquipment", True),
    "liability_payable": ("CurrentAmountPayablesToSuppliersAndVendors", True),
    "liability_credit_card": ("OtherCurrentLiabilities", True),
    "liability_current": ("OtherCurrentLiabilities", False),
    "liability_non_current": ("OtherNonCurrentLiabilities", False),
    "equity": ("OtherComponentsOfEquity", False),
    "equity_unaffected": ("RetainedEarningsAccumulatedLosses", True),
    "income": ("SalesRevenue", False),
    "income_other": ("OtherIncome", True),
    "expense": ("GeneralAndAdministrativeExpenses", False),
    # depreciation has its own place, under other expenses, not inside G&A (common filing mistakes list)
    "expense_depreciation": ("OtherExpenseByFunction", True),
    "expense_direct_cost": ("CostOfSales", True),
}
