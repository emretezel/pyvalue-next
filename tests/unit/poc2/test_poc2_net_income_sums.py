"""Tests for what a report's own sums say of its net income (ADR 0155).

``pyvalue.poc2.net_income_sums``: the line the sums of an income statement
end in before the profit is divided among its owners, by period. No test
makes a request.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.net_income_sums import BottomSum, bottom_sums

type MakeEarner = Callable[..., CompanyFilings]

PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
CONTINUING: str = "us-gaap:IncomeLossFromContinuingOperations"
SOLD: str = "us-gaap:IncomeLossFromDiscontinuedOperationsNetOfTax"
AFFILIATES: str = "us-gaap:IncomeLossFromEquityMethodInvestments"
GROUP: str = "us-gaap:ProfitLoss"
OUTSIDE: str = "us-gaap:NetIncomeLossAttributableToNoncontrollingInterest"
# A company's own tag for the same, which only its printed name tells.
PARTNERS: str = "own:EarningsOfThePartners"
PARENT: str = "us-gaap:NetIncomeLoss"
PREFERRED: str = "us-gaap:PreferredStockDividendsIncomeStatementImpact"
COMMON: str = "us-gaap:NetIncomeLossAvailableToCommonStockholdersBasic"
OTHER_COMPREHENSIVE: str = "us-gaap:OtherComprehensiveIncomeLossNetOfTax"
COMPREHENSIVE: str = "us-gaap:ComprehensiveIncomeNetOfTax"

_LABELS: dict[str, str] = {
    PRETAX: "Income before income taxes",
    TAX: "Income taxes",
    CONTINUING: "Income from continuing operations",
    SOLD: "Loss of a sold business",
    AFFILIATES: "Share of the profit of affiliates",
    GROUP: "Net income",
    OUTSIDE: "Part of the outside owners",
    PARTNERS: "Net income attributable to non-controlling interests",
    PARENT: "Net income attributable to the company",
    PREFERRED: "Preferred dividends",
    COMMON: "Net income available to common shareholders",
    OTHER_COMPREHENSIVE: "Other comprehensive income",
    COMPREHENSIVE: "Comprehensive income",
}
_YEAR: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_FIRST_QUARTER: tuple[date, date] = (date(2025, 1, 1), date(2025, 3, 31))
_MILLION: int = 1_000_000
_AFTER_TAX: tuple[str, ...] = (PRETAX, f"-{TAX}")


def test_the_one_net_income_of_a_statement_is_the_line(poc2_earner: MakeEarner) -> None:
    """18 less 4 is 14, and nothing follows: the line is the figure, whatever its tag."""
    filings = poc2_earner(
        {2025: {PRETAX: (18,) * 4, TAX: (4,) * 4, PARENT: (14,) * 4}},
        labels=_LABELS,
        sums={PARENT: _AFTER_TAX},
    )

    said = bottom_sums(filings.reports[-1])

    assert said[_YEAR] == BottomSum(PARENT, 56 * _MILLION)
    # A quarterly report says it of its quarter.
    assert bottom_sums(filings.reports[0])[_FIRST_QUARTER] == BottomSum(PARENT, 14 * _MILLION)


def test_the_line_the_outside_owners_part_is_taken_off_is_the_groups(
    poc2_earner: MakeEarner,
) -> None:
    """14 for the group, of which 1 is the outside owners': the 14, not the 13."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                GROUP: (14,) * 4,
                OUTSIDE: (1,) * 4,
                PARENT: (13,) * 4,
            }
        },
        labels=_LABELS,
        sums={GROUP: _AFTER_TAX, PARENT: (GROUP, f"-{OUTSIDE}")},
    )

    assert bottom_sums(filings.reports[-1])[_YEAR] == BottomSum(GROUP, 56 * _MILLION)


def test_an_outside_owners_part_under_the_companys_own_tag_is_told_by_its_name(
    poc2_earner: MakeEarner,
) -> None:
    """The tag says nothing; the page prints 'attributable to non-controlling interests'."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                GROUP: (14,) * 4,
                PARTNERS: (1,) * 4,
                PARENT: (13,) * 4,
            }
        },
        labels=_LABELS,
        sums={GROUP: _AFTER_TAX, PARENT: (GROUP, f"-{PARTNERS}")},
    )

    assert bottom_sums(filings.reports[-1])[_YEAR].line == GROUP


def test_a_sold_business_is_in_the_line(poc2_earner: MakeEarner) -> None:
    """14 from the continuing business and a loss of 20 on the sold one: 6 below zero."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                CONTINUING: (14,) * 4,
                SOLD: (-20,) * 4,
                PARENT: (-6,) * 4,
            }
        },
        labels=_LABELS,
        sums={CONTINUING: _AFTER_TAX, PARENT: (CONTINUING, SOLD)},
    )

    assert bottom_sums(filings.reports[-1])[_YEAR] == BottomSum(PARENT, -24 * _MILLION)


def test_a_share_of_affiliates_added_after_the_tax_is_in_the_line(
    poc2_earner: MakeEarner,
) -> None:
    """Deere's form: 14 after tax and 2 from affiliates make 16, of which 1 is the outsiders'."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                CONTINUING: (14,) * 4,
                AFFILIATES: (2,) * 4,
                GROUP: (16,) * 4,
                OUTSIDE: (1,) * 4,
                PARENT: (15,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            CONTINUING: _AFTER_TAX,
            GROUP: (CONTINUING, AFFILIATES),
            PARENT: (GROUP, f"-{OUTSIDE}"),
        },
    )

    assert bottom_sums(filings.reports[-1])[_YEAR] == BottomSum(GROUP, 64 * _MILLION)


def test_preferred_dividends_are_not_taken_off(poc2_earner: MakeEarner) -> None:
    """14 of net income, of which 2 go to the preferred shares: the 14, not the 12."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                PARENT: (14,) * 4,
                PREFERRED: (2,) * 4,
                COMMON: (12,) * 4,
            }
        },
        labels=_LABELS,
        sums={PARENT: _AFTER_TAX, COMMON: (PARENT, f"-{PREFERRED}")},
    )

    assert bottom_sums(filings.reports[-1])[_YEAR] == BottomSum(PARENT, 56 * _MILLION)


def test_a_statement_that_tags_its_only_line_as_available_to_common_ends_there(
    poc2_earner: MakeEarner,
) -> None:
    """Monster Beverage's form: the tax is taken off straight into that tag."""
    filings = poc2_earner(
        {2025: {PRETAX: (18,) * 4, TAX: (4,) * 4, COMMON: (14,) * 4}},
        labels=_LABELS,
        sums={COMMON: _AFTER_TAX},
    )

    assert bottom_sums(filings.reports[-1])[_YEAR] == BottomSum(COMMON, 56 * _MILLION)


def test_the_comprehensive_income_is_no_part_of_the_way(poc2_earner: MakeEarner) -> None:
    """14 and 3 past the income statement make 17, which is no profit of the period."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                PARENT: (14,) * 4,
                OTHER_COMPREHENSIVE: (3,) * 4,
                COMPREHENSIVE: (17,) * 4,
            }
        },
        labels=_LABELS,
        sums={PARENT: _AFTER_TAX, COMPREHENSIVE: (PARENT, OTHER_COMPREHENSIVE)},
    )

    assert bottom_sums(filings.reports[-1])[_YEAR] == BottomSum(PARENT, 56 * _MILLION)


def test_a_sum_the_amounts_do_not_add_up_by_says_nothing(poc2_earner: MakeEarner) -> None:
    """14 and a loss of 20 are not 5: the way stops being believed, and nothing is said."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                CONTINUING: (14,) * 4,
                SOLD: (-20,) * 4,
                PARENT: (5,) * 4,
            }
        },
        labels=_LABELS,
        sums={CONTINUING: _AFTER_TAX, PARENT: (CONTINUING, SOLD)},
    )

    assert all(bottom_sums(report) == {} for report in filings.reports)


def test_a_tax_and_an_owners_part_taken_off_in_one_sum_say_nothing(
    poc2_earner: MakeEarner,
) -> None:
    """No line of such a statement is the group's profit: 18 less 4 less 1 is the parent's 13."""
    filings = poc2_earner(
        {2025: {PRETAX: (18,) * 4, TAX: (4,) * 4, OUTSIDE: (1,) * 4, PARENT: (13,) * 4}},
        labels=_LABELS,
        sums={PARENT: (PRETAX, f"-{TAX}", f"-{OUTSIDE}")},
    )

    assert all(bottom_sums(report) == {} for report in filings.reports)


def test_a_profit_added_into_two_sums_says_nothing(poc2_earner: MakeEarner) -> None:
    """The way parts in two, and code does not choose between them."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                CONTINUING: (14,) * 4,
                SOLD: (-20,) * 4,
                AFFILIATES: (2,) * 4,
                GROUP: (16,) * 4,
                PARENT: (-6,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            CONTINUING: _AFTER_TAX,
            GROUP: (CONTINUING, AFFILIATES),
            PARENT: (CONTINUING, SOLD),
        },
    )

    assert all(bottom_sums(report) == {} for report in filings.reports)
