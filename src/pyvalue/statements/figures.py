"""The figures pyvalue keeps of a company's financial statements, under pyvalue's names.

A source gives a company's statements in its own words: a regulator's tags,
or the lines a report prints. This module is the common ground: the 45
figures of ADR 0048, ADR 0076 and ADR 0085, each with one meaning, the same
for every source. Forty-two are figures of the three statements, stored in
``statement_figure``; three are share counts, stored in ``share_count``
(ADR 0052). The lists here are the lists of the schema's constraints, and a
test holds the two together.

The amounts are whole units of the currency the company reports in, and
nothing is converted. Which reported fact is which figure is the mapping
file's work (ADR 0049), never this module's.

Author: Emre Tezel
"""

from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType


class Statement(StrEnum):
    """One of the three financial statements."""

    INCOME = "income"
    CASH_FLOW = "cash_flow"
    BALANCE_SHEET = "balance_sheet"


class Figure(StrEnum):
    """One of the 45 figures of ADR 0048, ADR 0076 and ADR 0085, named as in the database.

    The meaning of each is written in ``docs/metric-inputs.md``.
    """

    # Income statement.
    REVENUE = "revenue"
    COST_OF_REVENUE = "cost_of_revenue"
    GROSS_PROFIT = "gross_profit"
    OPERATING_INCOME = "operating_income"
    EBIT = "ebit"
    INTEREST_EXPENSE = "interest_expense"
    INTEREST_INCOME = "interest_income"
    NET_INTEREST_EXPENSE = "net_interest_expense"
    # The one net line between the operating line and pretax income, positive
    # where it adds to profit (ADR 0076). The debt-service gate reads it where
    # a company prints no interest line at all.
    NONOPERATING_INCOME = "nonoperating_income"
    PRETAX_INCOME = "pretax_income"
    INCOME_TAX = "income_tax"
    NET_INCOME = "net_income"
    NET_INCOME_TO_PARENT = "net_income_to_parent"
    # Cash-flow statement.
    OPERATING_CASH_FLOW = "operating_cash_flow"
    DEPRECIATION_AMORTIZATION = "depreciation_amortization"
    CAPITAL_EXPENDITURE = "capital_expenditure"
    INTANGIBLE_PURCHASES = "intangible_purchases"
    DIVIDENDS_PAID = "dividends_paid"
    SHARE_REPURCHASES = "share_repurchases"
    SHARE_ISSUANCE = "share_issuance"
    STOCK_BASED_COMPENSATION = "stock_based_compensation"
    # The money a business tied up in its operating assets and liabilities in
    # a period, as the cash-flow statement's changes in them give it: positive
    # where it tied more up (ADR 0085). Owner earnings subtract it.
    WORKING_CAPITAL_ADDED = "working_capital_added"
    # Balance sheet.
    TOTAL_ASSETS = "total_assets"
    CURRENT_ASSETS = "current_assets"
    CASH = "cash"
    SHORT_TERM_INVESTMENTS = "short_term_investments"
    LONG_TERM_MARKETABLE_SECURITIES = "long_term_marketable_securities"
    GOODWILL = "goodwill"
    OTHER_INTANGIBLE_ASSETS = "other_intangible_assets"
    CURRENT_LIABILITIES = "current_liabilities"
    SHORT_TERM_DEBT = "short_term_debt"
    LONG_TERM_DEBT = "long_term_debt"
    TOTAL_DEBT = "total_debt"
    FINANCE_LEASE_LIABILITIES = "finance_lease_liabilities"
    OPERATING_LEASE_LIABILITIES = "operating_lease_liabilities"
    TOTAL_LIABILITIES = "total_liabilities"
    EQUITY = "equity"
    MINORITY_INTEREST = "minority_interest"
    PREFERRED_STOCK = "preferred_stock"
    # Read only by the rules of the second pass (ADR 0049).
    TOTAL_EQUITY = "total_equity"
    LIABILITIES_AND_EQUITY = "liabilities_and_equity"
    TEMPORARY_EQUITY = "temporary_equity"
    # Share counts.
    SHARES_OUTSTANDING = "shares_outstanding"
    SHARES_OUTSTANDING_COVER = "shares_outstanding_cover"
    DILUTED_SHARES_AVERAGE = "diluted_shares_average"


# The figures of each statement, in the order of ADR 0048; ADR 0076 and ADR 0085
# added one each.
FIGURES: Mapping[Statement, tuple[Figure, ...]] = MappingProxyType(
    {
        Statement.INCOME: (
            Figure.REVENUE,
            Figure.COST_OF_REVENUE,
            Figure.GROSS_PROFIT,
            Figure.OPERATING_INCOME,
            Figure.EBIT,
            Figure.INTEREST_EXPENSE,
            Figure.INTEREST_INCOME,
            Figure.NET_INTEREST_EXPENSE,
            Figure.NONOPERATING_INCOME,
            Figure.PRETAX_INCOME,
            Figure.INCOME_TAX,
            Figure.NET_INCOME,
            Figure.NET_INCOME_TO_PARENT,
        ),
        Statement.CASH_FLOW: (
            Figure.OPERATING_CASH_FLOW,
            Figure.DEPRECIATION_AMORTIZATION,
            Figure.CAPITAL_EXPENDITURE,
            Figure.INTANGIBLE_PURCHASES,
            Figure.DIVIDENDS_PAID,
            Figure.SHARE_REPURCHASES,
            Figure.SHARE_ISSUANCE,
            Figure.STOCK_BASED_COMPENSATION,
            Figure.WORKING_CAPITAL_ADDED,
        ),
        Statement.BALANCE_SHEET: (
            Figure.TOTAL_ASSETS,
            Figure.CURRENT_ASSETS,
            Figure.CASH,
            Figure.SHORT_TERM_INVESTMENTS,
            Figure.LONG_TERM_MARKETABLE_SECURITIES,
            Figure.GOODWILL,
            Figure.OTHER_INTANGIBLE_ASSETS,
            Figure.CURRENT_LIABILITIES,
            Figure.SHORT_TERM_DEBT,
            Figure.LONG_TERM_DEBT,
            Figure.TOTAL_DEBT,
            Figure.FINANCE_LEASE_LIABILITIES,
            Figure.OPERATING_LEASE_LIABILITIES,
            Figure.TOTAL_LIABILITIES,
            Figure.EQUITY,
            Figure.MINORITY_INTEREST,
            Figure.PREFERRED_STOCK,
            Figure.TOTAL_EQUITY,
            Figure.LIABILITIES_AND_EQUITY,
            Figure.TEMPORARY_EQUITY,
        ),
    }
)

# The 41 figures of the three statements: the names `statement_figure` takes.
STATEMENT_FIGURES: frozenset[Figure] = frozenset(
    figure for figures in FIGURES.values() for figure in figures
)

# The figures that are the state on one day, not the flow of a period. Their
# rows have no first day (ADR 0052).
BALANCE_SHEET_FIGURES: frozenset[Figure] = frozenset(FIGURES[Statement.BALANCE_SHEET])

# The three share counts: the names `share_count` takes (ADR 0052).
SHARE_COUNTS: frozenset[Figure] = frozenset(
    {Figure.SHARES_OUTSTANDING, Figure.SHARES_OUTSTANDING_COVER, Figure.DILUTED_SHARES_AVERAGE}
)

# The figures that cannot be negative, because each is an amount paid,
# charged or held (ADR 0052). A negative one is left out and reported
# (ADR 0053), and only these may have a sign row in the mapping file
# (ADR 0049). The schema refuses a negative one unless it was made by
# subtraction.
NEVER_NEGATIVE: frozenset[Figure] = frozenset(
    {
        Figure.COST_OF_REVENUE,
        Figure.INTEREST_EXPENSE,
        Figure.CAPITAL_EXPENDITURE,
        Figure.INTANGIBLE_PURCHASES,
        Figure.DEPRECIATION_AMORTIZATION,
        Figure.DIVIDENDS_PAID,
        Figure.SHARE_REPURCHASES,
        Figure.SHARE_ISSUANCE,
        Figure.CURRENT_ASSETS,
        Figure.CASH,
        Figure.SHORT_TERM_INVESTMENTS,
        Figure.LONG_TERM_MARKETABLE_SECURITIES,
        Figure.GOODWILL,
        Figure.OTHER_INTANGIBLE_ASSETS,
        Figure.CURRENT_LIABILITIES,
        Figure.SHORT_TERM_DEBT,
        Figure.LONG_TERM_DEBT,
        Figure.TOTAL_DEBT,
        Figure.FINANCE_LEASE_LIABILITIES,
        Figure.OPERATING_LEASE_LIABILITIES,
        Figure.TOTAL_LIABILITIES,
        Figure.PREFERRED_STOCK,
    }
)

# The figures that must be above zero: a company has assets (ADR 0052).
ABOVE_ZERO: frozenset[Figure] = frozenset({Figure.TOTAL_ASSETS, Figure.LIABILITIES_AND_EQUITY})
