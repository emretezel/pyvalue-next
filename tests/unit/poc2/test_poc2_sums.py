"""Tests for what the readings of a report's own sums share (ADR 0146, 0148, 0153).

``pyvalue.poc2.sums``: a report's amounts by period, whether a sum adds up,
and which reports are asked of a period. No test makes a request.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.reading import DayRead, DayState
from pyvalue.poc2.sums import (
    SaidBySums,
    adds_up,
    amounts_by_period,
    income_sums,
    one_amount,
    said_by_sums,
    with_subtotals,
)

type MakeEarner = Callable[..., CompanyFilings]

PRETAX: str = "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
NET: str = "us-gaap:ProfitLoss"
CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
RECEIVABLES: str = "us-gaap:IncreaseDecreaseInAccountsReceivable"

_YEAR: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_MILLION: int = 1_000_000


def _read(filing: str, first_day: date | None = _YEAR[0]) -> DayRead:
    """A period read from one report."""
    return DayRead(_YEAR[1], DayState.READ, 1, filing=filing, first_day=first_day)


def test_two_amounts_are_one_within_what_rounding_moves() -> None:
    """Half a percent of the amount they are held against, and no more."""
    assert one_amount(1_000, 1_005, beside=1_000)
    assert not one_amount(1_000, 1_006, beside=1_000)
    assert one_amount(0, 0, beside=0) and not one_amount(0, 1, beside=0)


def test_a_sum_adds_up_where_the_amounts_come_to_its_total() -> None:
    """100 less 20 is 80; a line the period has no amount for counts as zero."""
    parts = frozenset({("pretax", 1), ("tax", -1)})

    assert adds_up("net", parts, {"net": 80, "pretax": 100, "tax": 20}, beside=100)
    assert adds_up("net", parts, {"net": 100, "pretax": 100}, beside=100)
    assert not adds_up("net", parts, {"net": 75, "pretax": 100, "tax": 20}, beside=100)


def test_a_sum_without_an_amount_for_its_total_does_not_add_up() -> None:
    """Nothing is held against a total the period does not state."""
    parts = frozenset({("pretax", 1), ("tax", -1)})

    assert not adds_up("net", parts, {"pretax": 100, "tax": 20}, beside=100)


@given(
    pretax=st.integers(min_value=-(10**9), max_value=10**9),
    tax=st.integers(min_value=-(10**9), max_value=10**9),
)
def test_a_sum_adds_up_by_its_own_arithmetic_whatever_the_amounts(pretax: int, tax: int) -> None:
    """A total made of its parts adds up, and one that is off by more than rounding does not."""
    parts = frozenset({("pretax", 1), ("tax", -1)})
    amounts = {"net": pretax - tax, "pretax": pretax, "tax": tax}
    off = {**amounts, "net": pretax - tax + abs(pretax) // 100 + 1}

    assert adds_up("net", parts, amounts, beside=pretax)
    assert not adds_up("net", parts, off, beside=pretax)


def test_the_amounts_of_a_report_are_by_period_and_by_tag(poc2_earner: MakeEarner) -> None:
    """A yearly report states its year: 400 before a tax of 80."""
    filings = poc2_earner({2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (80,) * 4}})

    of_year = amounts_by_period(filings.reports[-1])[_YEAR]

    assert of_year[PRETAX] == 400 * _MILLION and of_year[TAX] == 80 * _MILLION


def test_only_the_sums_of_the_income_statement_are_read(poc2_earner: MakeEarner) -> None:
    """A sum stands in the statement that shows its total: that of the cash flows is not read."""
    lines = {
        PRETAX: (100,) * 4,
        TAX: (20,) * 4,
        NET: (80,) * 4,
        CASH_FLOW: (75,) * 4,
        RECEIVABLES: (5,) * 4,
    }
    filings = poc2_earner(
        {2025: lines}, sums={NET: (PRETAX, f"-{TAX}"), CASH_FLOW: (NET, f"-{RECEIVABLES}")}
    )

    assert income_sums(filings.reports[-1]) == [(NET, {(PRETAX, 1), (TAX, -1)})]


def test_the_newest_report_that_states_a_period_has_the_last_word() -> None:
    """And no report older than the one the period is read from is asked."""
    said = SaidBySums(
        [("a", {_YEAR: "first"}), ("b", {_YEAR: "second"}), ("c", {}), ("d", {_YEAR: "newest"})]
    )

    assert said.of(_read("a")) == ["first", "second", "newest"]
    assert said.of(_read("b")) == ["second", "newest"]
    assert said.of(_read("d")) == ["newest"]


def test_a_period_read_from_no_known_report_is_asked_of_every_report() -> None:
    """A number quoted from a page names no report the sums know."""
    said = SaidBySums([("a", {_YEAR: "first"}), ("b", {_YEAR: "second"})])

    assert said.of(_read("")) == ["first", "second"]


def test_nothing_is_said_of_a_period_without_an_amount() -> None:
    """Such a period has no first day."""
    said = SaidBySums([("a", {_YEAR: "first"})])

    assert said.of(_read("a", first_day=None)) == []


def test_each_report_of_a_company_is_read_once_the_oldest_first(poc2_earner: MakeEarner) -> None:
    """What is read from a report stands under its filing number."""
    filings = poc2_earner({2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (80,) * 4}})
    yearly = filings.reports[-1]

    said = said_by_sums(filings, lambda report: {_YEAR: report.printed.report.form})

    assert said.of(_read(yearly.printed.report.filing)) == ["10-K"]
    assert said.of(_read(filings.reports[0].printed.report.filing)) == ["10-Q"] * 3 + ["10-K"]


def test_a_subtotal_no_line_states_is_worked_out_from_its_own_sum() -> None:
    """PACCAR's costs and expenses: 60 and 15 make the 75 that no line prints."""
    signed = {
        "costs": frozenset({("cost of sales", 1), ("research", 1)}),
        "profit": frozenset({("revenue", 1), ("costs", -1)}),
    }
    amounts = {"revenue": 115, "cost of sales": 60, "research": 15, "profit": 40}

    filled = with_subtotals(signed["profit"], amounts, signed)

    assert filled["costs"] == 75
    assert adds_up("profit", signed["profit"], filled, beside=115)
    assert not adds_up("profit", signed["profit"], amounts, beside=115)


def test_a_subtotal_is_worked_out_however_deep_and_with_its_signs() -> None:
    """Costs are 60 and other costs, which are 20 less an income of 5."""
    signed = {
        "other": frozenset({("interest", 1), ("income", -1)}),
        "costs": frozenset({("cost of sales", 1), ("other", 1)}),
        "profit": frozenset({("revenue", 1), ("costs", -1)}),
    }
    amounts = {"revenue": 115, "cost of sales": 60, "interest": 20, "income": 5, "profit": 40}

    assert with_subtotals(signed["profit"], amounts, signed)["costs"] == 75


def test_a_part_no_sum_makes_up_stays_without_an_amount() -> None:
    """Nothing is made up for a line whose own parts state nothing either."""
    signed = {
        "costs": frozenset({("cost of sales", 1)}),
        "profit": frozenset({("revenue", 1), ("costs", -1), ("tax", -1)}),
    }

    filled = with_subtotals(signed["profit"], {"revenue": 115, "profit": 40}, signed)

    assert filled == {"revenue": 115, "profit": 40}


def test_sums_that_name_each_other_are_worked_out_once() -> None:
    """A report's sums may run in a ring: it is walked once, and nothing is made up."""
    signed = {
        "one": frozenset({("other", 1)}),
        "other": frozenset({("one", 1)}),
        "total": frozenset({("one", 1)}),
    }

    assert with_subtotals(signed["total"], {"total": 1}, signed) == {"total": 1}
