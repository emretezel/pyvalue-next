"""Tests for what a report's own sums say of its income tax (ADR 0146, 0148).

``pyvalue.poc2.tax_sums``: the line the tax is taken from and the line taken
off, by period, read from the one sum. No test makes a request.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.tax_sums import one_amount, tax_sums

type MakeEarner = Callable[..., CompanyFilings]

PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
CURRENT: str = "us-gaap:CurrentIncomeTaxExpenseBenefit"
DEFERRED: str = "us-gaap:DeferredIncomeTaxExpenseBenefit"
NET: str = "us-gaap:ProfitLoss"

_LABELS: dict[str, str] = {
    PRETAX: "Income before income taxes",
    TAX: "(Provision for) benefit from taxes",
    CURRENT: "Current income taxes",
    DEFERRED: "Deferred income taxes",
    NET: "Net income",
}
_YEAR: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_MILLION: int = 1_000_000


def test_one_sum_tells_the_line_before_the_tax_and_the_line_taken_off(
    poc2_earner: MakeEarner,
) -> None:
    """100 less 20 is 80: the 100 is the pretax income, the 20 the tax, whatever it is called."""
    filings = poc2_earner(
        {2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (80,) * 4}},
        labels=_LABELS,
        sums={NET: (PRETAX, f"-{TAX}")},
    )

    of_year = tax_sums(filings.reports[-1])[_YEAR]

    assert of_year.before == {PRETAX: 400 * _MILLION}
    assert of_year.tax == {TAX: 80 * _MILLION} and of_year.taken_off == 80 * _MILLION


def test_a_period_without_a_tax_line_has_a_tax_of_zero_by_the_sum(
    poc2_earner: MakeEarner,
) -> None:
    """Revolution Medicines in 2018: a loss of 100 before tax, and a net loss of 100."""
    filings = poc2_earner(
        {2025: {PRETAX: (-100,) * 4, NET: (-100,) * 4}},
        labels=_LABELS,
        sums={NET: (PRETAX, f"-{TAX}")},
    )

    of_year = tax_sums(filings.reports[-1])[_YEAR]

    assert of_year.before == {PRETAX: -400 * _MILLION}
    assert of_year.tax == {} and of_year.taken_off == 0


def test_a_sum_the_amounts_do_not_add_up_by_says_nothing(poc2_earner: MakeEarner) -> None:
    """A subsidiary's sum under the company's tags: 100 less 20 is not 75."""
    filings = poc2_earner(
        {2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (75,) * 4}},
        labels=_LABELS,
        sums={NET: (PRETAX, f"-{TAX}")},
    )

    assert all(tax_sums(report) == {} for report in filings.reports)


def test_a_current_and_a_deferred_tax_printed_apart_are_both_taken_off(
    poc2_earner: MakeEarner,
) -> None:
    """12 and 8 are together the tax of 20."""
    filings = poc2_earner(
        {2025: {PRETAX: (100,) * 4, CURRENT: (12,) * 4, DEFERRED: (8,) * 4, NET: (80,) * 4}},
        labels=_LABELS,
        sums={NET: (PRETAX, f"-{CURRENT}", f"-{DEFERRED}")},
    )

    of_year = tax_sums(filings.reports[-1])[_YEAR]

    assert set(of_year.tax) == {CURRENT, DEFERRED} and of_year.taken_off == 80 * _MILLION


def test_two_amounts_are_one_within_what_rounding_moves() -> None:
    """Half a percent of the amount they are held against, and no more."""
    assert one_amount(1_000, 1_005, beside=1_000)
    assert not one_amount(1_000, 1_006, beside=1_000)
    assert one_amount(0, 0, beside=0) and not one_amount(0, 1, beside=0)
