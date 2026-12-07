"""A company's fiscal years, read from its yearly reports' figures (ADR 0050, ADR 0055).

The cover page's fiscal year is a check, not the source: it is wrong in a few
reports and means the year before in many more (ADR 0050). So the years come
from the periods the yearly reports' income and cash-flow statements cover:

- each yearly report's own year, the latest period its statements cover,
  which may be short: a transition report's year is a year of its own;
- its comparative years, where they are 12 months long, give or take a week,
  and overlap no other year. A stub of a few months in a comparative column
  is not a year.

A period that overlaps a year without matching it is reported, and gives no
year. The newer report's year is taken first, so it is the older one that
is reported. The running year starts the day after the last year ended,
where a quarterly report states a period after it.

Author: Emre Tezel
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

# How long a comparative year may be, in days counted with both ends: twelve
# months, give or take a week. A 52-week year is 364 days, a 53-week one 371.
_SHORTEST_YEAR: int = 358
_LONGEST_YEAR: int = 373


@dataclass(frozen=True, slots=True)
class Year:
    """One fiscal year.

    Attributes:
        first_day: Its first day.
        last_day: Its last day; None for the running year.
    """

    first_day: date
    last_day: date | None


@dataclass(frozen=True, slots=True)
class YearlyPeriods:
    """What one yearly report says about its years.

    Attributes:
        rank: How new the report is: a larger rank is newer.
        own_year: The latest period its statements cover, the longest of
            those; None where it covers none.
        periods: Every period its income and cash-flow statements show.
    """

    rank: int
    own_year: tuple[date, date] | None
    periods: frozenset[tuple[date, date]]


def _days(period: tuple[date, date]) -> int:
    """How many days a period has, counting both ends."""
    return (period[1] - period[0]).days + 1


def _overlap(one: tuple[date, date], other: tuple[date, date]) -> bool:
    """Say whether two periods share a day."""
    return one[0] <= other[1] and other[0] <= one[1]


def fiscal_years(
    yearly: Sequence[YearlyPeriods], quarterly_ends: Iterable[date]
) -> tuple[tuple[Year, ...], tuple[tuple[date, date], ...]]:
    """Work out a company's fiscal years.

    Args:
        yearly: What each yearly report says about its years.
        quarterly_ends: The last days of the periods its quarterly reports
            state, which may open a running year.

    Returns:
        The years in order, the running year last; and the periods that
        overlap a year without matching it.
    """
    newest_first = sorted(yearly, key=lambda each: -each.rank)
    years: list[tuple[date, date]] = []
    differ: list[tuple[date, date]] = []

    def add(period: tuple[date, date]) -> None:
        if period in years:
            return
        if any(_overlap(period, year) for year in years):
            if period not in differ:
                differ.append(period)
            return
        years.append(period)

    for report in newest_first:
        if report.own_year is not None:
            add(report.own_year)
    for report in newest_first:
        for period in sorted(report.periods, reverse=True):
            if period != report.own_year and _SHORTEST_YEAR <= _days(period) <= _LONGEST_YEAR:
                add(period)

    ordered = [Year(first, last) for first, last in sorted(years)]
    if years:
        last_day = max(last for _, last in years)
        if any(end > last_day for end in quarterly_ends):
            ordered.append(Year(last_day + timedelta(days=1), None))
    return tuple(ordered), tuple(sorted(differ))
