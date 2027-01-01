"""Tests for a share count read in shares, for the periods a report states it for (ADR 0168).

``pyvalue.poc2.stated_periods`` reads a company's reports again in shares,
and picks for every wanted period the newest statement of that very period.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.db import FoundAs
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc2.reading import years_of
from pyvalue.poc2.stated_periods import counted_for, in_shares, periods_as_stated
from pyvalue.sources.xbrl import SHARES
from pyvalue.statements.load.years import Year
from pyvalue.statements.periods import Stated

DILUTED: str = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"
REVENUE: str = "us-gaap:Revenues"
NET_INCOME: str = "us-gaap:NetIncomeLoss"

type MakeCounter = Callable[..., CompanyFilings]
type MakeReport = Callable[..., Report]
type MakeFilings = Callable[[list[Report]], CompanyFilings]

_YEAR: Year = Year(date(2025, 1, 1), date(2025, 12, 31))
_QUARTERS: tuple[date, ...] = (
    date(2025, 3, 31),
    date(2025, 6, 30),
    date(2025, 9, 30),
    date(2025, 12, 31),
)


def _stated(rank: int, first: date, last: date, shares: int) -> Stated:
    return Stated(rank, first, last, shares, SHARES, 1, FoundAs.STATED, (rank,))


def test_a_quarter_and_a_year_are_what_a_report_states_for_that_very_period() -> None:
    """Three months are a quarter; six and nine months are passed over; no fourth quarter."""
    statements = [
        _stated(1, date(2025, 1, 1), date(2025, 3, 31), 103),
        _stated(2, date(2025, 4, 1), date(2025, 6, 30), 104),
        _stated(2, date(2025, 1, 1), date(2025, 6, 30), 999),
        _stated(3, date(2025, 7, 1), date(2025, 9, 30), 105),
        _stated(3, date(2025, 1, 1), date(2025, 9, 30), 999),
        _stated(4, date(2025, 1, 1), date(2025, 12, 31), 106),
    ]

    found = periods_as_stated(statements, [_YEAR], _QUARTERS)

    assert {day: each.value for day, each in found.quarters.items()} == {
        date(2025, 3, 31): 103,
        date(2025, 6, 30): 104,
        date(2025, 9, 30): 105,
    }
    assert {day: each.value for day, each in found.years.items()} == {date(2025, 12, 31): 106}
    assert found.inside == {date(2025, 12, 31)}
    assert found.wanted[date(2025, 6, 30)] == (date(2025, 4, 1), date(2025, 6, 30))
    assert found.wanted[date(2025, 12, 31)] == (date(2025, 10, 1), date(2025, 12, 31))


def test_the_newest_report_has_the_last_word_on_a_period() -> None:
    """A later report states the first quarter again, a day apart at its end."""
    statements = [
        _stated(1, date(2025, 1, 1), date(2025, 3, 31), 103),
        _stated(5, date(2025, 1, 1), date(2025, 3, 30), 206),
    ]

    found = periods_as_stated(statements, [_YEAR], _QUARTERS)

    assert found.quarters[date(2025, 3, 31)].value == 206


def test_a_year_without_quarterly_reports_has_no_quarter() -> None:
    """Its one wanted day is the year's last: the year's average is not a quarter's."""
    statements = [_stated(1, date(2025, 1, 1), date(2025, 12, 31), 106)]

    found = periods_as_stated(statements, [_YEAR], [date(2025, 12, 31)])

    assert not found.quarters
    assert found.inside == {date(2025, 12, 31)}
    assert found.years[date(2025, 12, 31)].value == 106


def test_a_quarter_no_report_states_is_no_fourth_quarter() -> None:
    """The second quarter of a year is not inside anything: it is missing."""
    statements = [_stated(1, date(2025, 1, 1), date(2025, 3, 31), 103)]

    found = periods_as_stated(statements, [_YEAR], _QUARTERS)

    assert set(found.quarters) == {date(2025, 3, 31)}
    assert found.inside == {date(2025, 12, 31)}


def test_the_running_year_has_quarters_and_no_year() -> None:
    """A year no yearly report has closed."""
    running = Year(date(2026, 1, 1), None)
    statements = [_stated(1, date(2026, 1, 1), date(2026, 3, 31), 107)]

    found = periods_as_stated(statements, [running], [date(2026, 3, 31)])

    assert found.quarters[date(2026, 3, 31)].value == 107
    assert not found.years and not found.inside


def test_a_statement_without_a_count_is_passed_over() -> None:
    """A period the checks left out says nothing."""
    empty = Stated(1, date(2025, 1, 1), date(2025, 3, 31), None, SHARES, 1, FoundAs.STATED, (1,))

    assert not periods_as_stated([empty], [_YEAR], _QUARTERS).quarters


def test_reports_read_in_shares_hold_counts_and_no_money(poc2_counter: MakeCounter) -> None:
    """The same reports, in the same order, with what they count in shares."""
    million = 1_000_000
    filings = poc2_counter({2025: {DILUTED: (103 * million,) * 4}})

    counted = in_shares(filings, years_of(filings))

    assert len(counted.reports) == len(filings.reports)
    for money, shares in zip(filings.reports, counted.reports, strict=True):
        assert money.unit is None and shares.unit == SHARES
        assert shares.printed is money.printed and shares.view.currency == "USD"
        assert {fact.unit for fact in money.facts.values()} == {"USD"}
        assert {fact.unit for fact in shares.facts.values()} == {SHARES}
        assert {fact.tag for fact in shares.facts.values()} == {DILUTED}
    # Some report counts the shares of the first quarter, and none those of
    # the fourth or of a stretch no report states.
    assert counted_for(counted, date(2025, 1, 1), date(2025, 3, 31))
    assert not counted_for(counted, date(2025, 10, 1), date(2025, 12, 31))
    assert not counted_for(counted, date(2025, 2, 1), date(2025, 4, 30))


def test_a_quarter_s_column_tagged_as_a_year_is_left_out_of_the_counts(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """Told by the money lines, which a count has too few of (ADR 0096).

    The report of the first quarter of 2026 tags its column of the first
    quarter of 2025 for the whole year 2025 too. The year's count is the
    yearly report's, not that quarter's.
    """
    year = (date(2025, 1, 1), date(2025, 12, 31))
    quarter = (date(2025, 1, 1), date(2025, 3, 31))
    money = {f"us-gaap:Line{number}": 10 + number for number in range(12)}
    yearly = poc_report(
        "10-K",
        date(2026, 2, 1),
        {year: {tag: amount * 4 for tag, amount in money.items()}},
        counts={year: {DILUTED: 400}},
    )
    quarterly = poc_report(
        "10-Q",
        date(2026, 5, 1),
        {
            (date(2026, 1, 1), date(2026, 3, 31)): money,
            quarter: money,
            # The same column again, as the year.
            year: money,
        },
        counts={
            (date(2026, 1, 1), date(2026, 3, 31)): {DILUTED: 410},
            quarter: {DILUTED: 390},
            year: {DILUTED: 390},
        },
    )
    filings = poc_filings([yearly, quarterly])

    counted = in_shares(filings, years_of(filings))

    newest = counted.reports[-1]
    assert (DILUTED.lower(), *year) not in {
        (key[0].lower(), key[1], key[2]) for key in newest.facts
    }
    assert any((key[1], key[2]) == quarter for key in newest.facts)
    assert any((key[1], key[2]) == year for key in counted.reports[0].facts)
