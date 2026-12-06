"""The figures pyvalue keeps of a company's financial statements, under pyvalue's names.

A source gives a company's income statement, cash-flow statement and balance
sheet in its own words: a regulator's tags, or the lines a report prints.
This module is the common ground: the three statements and the 28 figures
the QARP screen reads. Each figure is a column of the statement tables
(ADR 0029), and a test holds the two together.

The amounts are whole units of the currency the company reports in, and
nothing is converted. Which reported fact is which figure is decided where a
source is read (ADR 0041), never here.

Author: Emre Tezel
"""

from collections.abc import Mapping
from enum import Enum
from types import MappingProxyType


class Statement(Enum):
    """One of the three financial statements. The value is its table (ADR 0029)."""

    INCOME = "income_statement"
    CASH_FLOW = "cash_flow_statement"
    BALANCE_SHEET = "balance_sheet"


class Figure(Enum):
    """One figure of a statement. The value is its column (ADR 0029)."""

    # Income statement.
    REVENUE = "revenue"
    COST_OF_REVENUE = "cost_of_revenue"
    GROSS_PROFIT = "gross_profit"
    OPERATING_INCOME = "operating_income"
    PRETAX_INCOME = "pretax_income"
    INCOME_TAX = "income_tax"
    NET_INCOME = "net_income"
    INTEREST_EXPENSE = "interest_expense"
    # Cash-flow statement.
    OPERATING_CASH_FLOW = "operating_cash_flow"
    CAPITAL_EXPENDITURE = "capital_expenditure"
    DEPRECIATION_AMORTIZATION = "depreciation_amortization"
    DIVIDENDS_PAID = "dividends_paid"
    NET_SHARE_SALES = "net_share_sales"
    # Balance sheet.
    TOTAL_ASSETS = "total_assets"
    TOTAL_LIABILITIES = "total_liabilities"
    EQUITY = "equity"
    MINORITY_INTEREST = "minority_interest"
    CASH = "cash"
    SHORT_TERM_INVESTMENTS = "short_term_investments"
    CASH_AND_SHORT_TERM_INVESTMENTS = "cash_and_short_term_investments"
    SHORT_TERM_DEBT = "short_term_debt"
    LONG_TERM_DEBT = "long_term_debt"
    TOTAL_DEBT_STATED = "total_debt_stated"
    LEASE_OBLIGATIONS = "lease_obligations"
    CURRENT_ASSETS = "current_assets"
    CURRENT_LIABILITIES = "current_liabilities"
    NONCURRENT_LIABILITIES = "noncurrent_liabilities"
    SHARES_OUTSTANDING = "shares_outstanding"


# The figures of each statement, in the order of the table's columns.
FIGURES: Mapping[Statement, tuple[Figure, ...]] = MappingProxyType(
    {
        Statement.INCOME: (
            Figure.REVENUE,
            Figure.COST_OF_REVENUE,
            Figure.GROSS_PROFIT,
            Figure.OPERATING_INCOME,
            Figure.PRETAX_INCOME,
            Figure.INCOME_TAX,
            Figure.NET_INCOME,
            Figure.INTEREST_EXPENSE,
        ),
        Statement.CASH_FLOW: (
            Figure.OPERATING_CASH_FLOW,
            Figure.CAPITAL_EXPENDITURE,
            Figure.DEPRECIATION_AMORTIZATION,
            Figure.DIVIDENDS_PAID,
            Figure.NET_SHARE_SALES,
        ),
        Statement.BALANCE_SHEET: (
            Figure.TOTAL_ASSETS,
            Figure.TOTAL_LIABILITIES,
            Figure.EQUITY,
            Figure.MINORITY_INTEREST,
            Figure.CASH,
            Figure.SHORT_TERM_INVESTMENTS,
            Figure.CASH_AND_SHORT_TERM_INVESTMENTS,
            Figure.SHORT_TERM_DEBT,
            Figure.LONG_TERM_DEBT,
            Figure.TOTAL_DEBT_STATED,
            Figure.LEASE_OBLIGATIONS,
            Figure.CURRENT_ASSETS,
            Figure.CURRENT_LIABILITIES,
            Figure.NONCURRENT_LIABILITIES,
            Figure.SHARES_OUTSTANDING,
        ),
    }
)
