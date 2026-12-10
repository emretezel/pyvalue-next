"""A figure's rows of one fiscal year, made from what each report states (ADR 0050, 0055, 0063).

The convention of the statement tables is in-period rows that never overlap.
Reports state something else: a quarterly report the quarter and the year to
date, a cash-flow statement the year to date only, a yearly report the year,
and every report the same periods of the year before. This module turns what
they state into rows, for any source.

The steps, in the words of ADR 0055:

1. Each report gives year-to-date figures: those it prints, and those it
   gives as a difference. A third-quarter report's nine months less its
   third quarter is a first half.
2. For each, the newest report's figure is taken, unless the newer figure
   differs from an older one only within the coarser rounding of the two:
   then the more exact one stays (the author's answer of 2026-12-07). Of two
   equal figures, one a report prints and one it gives as a difference, the
   printed one stays: it is the same figure, and it names one fact.
3. Consecutive year-to-date figures make the rows. Two reports that put one
   cut a few days apart (a quarter ending on Saturday 1 April, written 31
   March by a later report) give one cut: the newer report's day.
4. Where a newer report restates a stretch without splitting it, the older
   split inside it goes, and the stretch is one longer row (the author's
   Option A). A stretch is restated when the newer report's figure for it
   differs, beyond rounding, from an older report's.
5. A row is `stated` where a report prints exactly its period with the row's
   amount; otherwise `subtracted`.
6. Where the figure cannot be negative, a row that is a negative difference
   no larger than the rounding of the two amounts it is made from is zero:
   about nothing happened in the period, and the minus is the rounding
   (ADR 0063). The two amounts are two years to date, or for a year's first
   row a year to date and the period it ends with.

A line a report leaves out gives no year-to-date figure there, so the row
around it is longer: it is never read as zero (ADR 0055). A balance-sheet
figure is simpler: on each day, the newest report's figure, with the same
rule for rounding.

Author: Emre Tezel
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from pyvalue.db import FoundAs

_DAY: timedelta = timedelta(days=1)

# How close two days must be to be one cut between periods. A quarter is about
# 91 days; two reports that put its end apart do so by a few days.
_NEAR: timedelta = timedelta(days=15)


@dataclass(frozen=True, slots=True)
class Stated:
    """One report's statement of a figure, for a period or on a day.

    Attributes:
        rank: How new the report is: a larger rank is a newer report.
        first_day: The first day of the period; None for a balance.
        last_day: The last day of the period, or the day of the balance.
        value: The amount; None where the report states it but the checks
            left it out, so that no older statement takes its place.
        currency: The amount's currency, or `shares`.
        rounding: The coarser rounding of the facts it rests on, in whole
            units; 1 for an exact figure.
        found_as: How the report gave it: `stated`, `sign_corrected` or
            `sum_of_parts`.
        facts: The facts it rests on.
    """

    rank: int
    first_day: date | None
    last_day: date
    value: int | None
    currency: str
    rounding: int
    found_as: FoundAs
    facts: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Row:
    """One row of a figure, for a period or on a day.

    Attributes:
        first_day: The first day of the period; None for a balance.
        last_day: The last day of the period, or the day of the balance.
        value: The amount.
        currency: The currency.
        found_as: How the amount was found.
        facts: The facts it rests on.
    """

    first_day: date | None
    last_day: date
    value: int
    currency: str
    found_as: FoundAs
    facts: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Restated:
    """A period or day whose newest statement is not its first.

    Attributes:
        first_day: The first day of the period; None for a balance.
        last_day: Its last day, or the day.
        first: The amount the oldest report stated.
        newest: The amount taken.
        currency: The currency.
    """

    first_day: date | None
    last_day: date
    first: int
    newest: int
    currency: str


@dataclass(frozen=True, slots=True)
class _Point:
    """A year to date one report gives: printed, or as a difference of two printed figures."""

    rank: int
    last_day: date
    value: int | None
    currency: str
    rounding: int
    printed: bool
    found_as: FoundAs
    facts: tuple[int, ...]


def _same(one: int, other: int, rounding: int) -> bool:
    """Say whether two amounts are the same figure within a rounding."""
    return abs(one - other) <= rounding


def _points(stated: Sequence[Stated], first_day: date) -> list[_Point]:
    """Return every year to date the reports give, printed or as a difference."""
    points: list[_Point] = []
    by_report: dict[int, list[Stated]] = {}
    for each in stated:
        by_report.setdefault(each.rank, []).append(each)
    for rank, statements in by_report.items():
        to_date = {each.last_day: each for each in statements if each.first_day == first_day}
        for each in to_date.values():
            points.append(
                _Point(
                    rank,
                    each.last_day,
                    each.value,
                    each.currency,
                    each.rounding,
                    True,
                    each.found_as,
                    each.facts,
                )
            )
        for each in statements:
            whole = to_date.get(each.last_day)
            if each.first_day is None or each.first_day <= first_day or whole is None:
                continue
            # The year to date less the period it ends with is the year to
            # date of the day before that period.
            if each.currency != whole.currency:
                continue
            value = None if whole.value is None or each.value is None else whole.value - each.value
            points.append(
                _Point(
                    rank,
                    each.first_day - _DAY,
                    value,
                    whole.currency,
                    max(whole.rounding, each.rounding),
                    False,
                    FoundAs.SUBTRACTED,
                    whole.facts + each.facts,
                )
            )
    return points


def _choose(candidates: Sequence[_Point]) -> _Point:
    """Choose the year to date of one day among the reports that give it (steps 2 and 4)."""
    newest_rank = max(each.rank for each in candidates)
    newest = [each for each in candidates if each.rank == newest_rank]
    # A report giving one day twice, printed and as a difference, means it
    # printed: its printed figure is the one it states.
    best = min(newest, key=lambda each: (not each.printed, each.rounding))
    if best.value is None:
        return best
    same = [
        each
        for each in candidates
        if each.value is not None
        and _same(each.value, best.value, max(each.rounding, best.rounding))
        and each.currency == best.currency
    ]
    # Among the statements of the same figure: the most exact, a printed one
    # before a difference, the newest.
    return min(same, key=lambda each: (each.rounding, not each.printed, -each.rank))


def _restated(chosen: _Point, candidates: Sequence[_Point]) -> bool:
    """Say whether the chosen figure of a day changes what an older report gave, beyond rounding."""
    if chosen.value is None:
        return False
    return any(
        each.rank < chosen.rank
        and each.value is not None
        and not _same(each.value, chosen.value, max(each.rounding, chosen.rounding))
        for each in candidates
    )


def flow_rows(
    stated: Sequence[Stated],
    first_day: date,
    last_day: date | None,
    *,
    never_negative: bool = False,
) -> tuple[tuple[Row, ...], tuple[Restated, ...]]:
    """Make a flow figure's rows of one fiscal year.

    Args:
        stated: Every report's statement of the figure for a period inside
            the year: years to date from its first day, and shorter periods.
        first_day: The year's first day.
        last_day: The year's last day; None for the running year.
        never_negative: Whether the figure cannot be negative by its meaning,
            as an amount paid. A negative difference within the rounding of
            the two amounts it is made from is then zero (step 6).

    Returns:
        The rows, in order, and the periods a later report restated by more
        than its rounding.
    """
    inside = [
        each
        for each in stated
        if each.first_day is not None
        and each.first_day >= first_day
        and (last_day is None or each.last_day <= last_day)
    ]
    by_day: dict[date, list[_Point]] = {}
    for point in _points(inside, first_day):
        by_day.setdefault(point.last_day, []).append(point)
    # The chosen figure of each day, where it has an amount.
    known: dict[date, tuple[_Point, int]] = {}
    for day, points in by_day.items():
        point = _choose(points)
        if point.value is not None:
            known[day] = (point, point.value)
    if not known:
        return (), ()
    # A year's rows are in one currency: that of its newest year to date.
    currency = known[max(known)][0].currency
    days = _cuts(
        sorted(day for day, (point, _) in known.items() if point.currency == currency),
        first_day,
        {day: point.rank for day, (point, _) in known.items()},
    )

    # Step 4, from the newest day back: a day whose figure a newer report
    # restated without giving the days inside it drops those days.
    kept: list[date] = []
    restater: int | None = None
    for day in reversed(days):
        point, _ = known[day]
        if restater is not None:
            if not any(each.rank == restater for each in by_day[day]):
                continue
            restater = None
        kept.append(day)
        if _restated(point, by_day[day]):
            restater = point.rank
    kept.reverse()

    rows: list[Row] = []
    before: tuple[_Point, int] | None = None
    for day in kept:
        point, to_date = known[day]
        start = first_day if before is None else before[0].last_day + _DAY
        if before is None:
            # A year's first row is a year to date itself: a difference only
            # where a report gives it as one, nine months less a quarter.
            value, rounding, difference = to_date, point.rounding, not point.printed
        else:
            value = to_date - before[1]
            rounding, difference = max(point.rounding, before[0].rounding), True
        if never_negative and difference and -rounding <= value < 0:
            # Step 6. CVS's buybacks of 2023 are 2,013 million for nine months
            # and 2,012 for the year, each rounded to a million: the fourth
            # quarter is nothing, not -1. A larger negative is left as it is,
            # and reported: there the two amounts are not the same figure.
            # The year to date itself is kept for the row after this one.
            value = 0
        printed = [
            each
            for each in inside
            if each.first_day == start and each.last_day == day and each.value == value
        ]
        if printed:
            exact = max(printed, key=lambda each: each.rank)
            rows.append(Row(start, day, value, currency, exact.found_as, exact.facts))
        else:
            facts = point.facts + (() if before is None else before[0].facts)
            rows.append(Row(start, day, value, currency, FoundAs.SUBTRACTED, facts))
        before = (point, to_date)

    restated = [
        Restated(first_day, day, oldest, known[day][1], currency)
        for day in days
        if (oldest := _oldest(by_day[day], currency)) is not None and oldest != known[day][1]
    ]
    return tuple(rows), tuple(restated)


def _cuts(days: Sequence[date], first_day: date, ranks: dict[date, int]) -> list[date]:
    """Keep one day of each cut between periods: the newer report's.

    Two reports can put one quarter's end on two days a few days apart: a
    company whose quarters end on a Saturday, 1 April, and a later report
    that writes 31 March. They are one cut, and the newer report's day
    stands. A day within ``_NEAR`` of the year's first day is no cut at all.
    """
    kept: list[date] = []
    for day in days:
        if day - first_day < _NEAR:
            continue
        if kept and day - kept[-1] < _NEAR:
            if ranks[day] > ranks[kept[-1]]:
                kept[-1] = day
            continue
        kept.append(day)
    return kept


def _oldest(points: Iterable[_Point], currency: str) -> int | None:
    """Return the amount the oldest report gave, in a currency, or None where none did."""
    known = [each for each in points if each.value is not None and each.currency == currency]
    if not known:
        return None
    return min(known, key=lambda each: each.rank).value


def balance_rows(stated: Sequence[Stated]) -> tuple[tuple[Row, ...], tuple[Restated, ...]]:
    """Make a balance-sheet figure's rows: on each day, the newest report's figure.

    A figure within the coarser rounding of an older, more exact one is the
    same figure, and the more exact stays. A day whose newest statement the
    checks left out has no row.

    Returns:
        The rows, in the order of their days, and the days a later report
        restated by more than its rounding.
    """
    by_day: dict[date, list[_Point]] = {}
    for each in stated:
        by_day.setdefault(each.last_day, []).append(
            _Point(
                each.rank,
                each.last_day,
                each.value,
                each.currency,
                each.rounding,
                True,
                each.found_as,
                each.facts,
            )
        )
    rows: list[Row] = []
    restated: list[Restated] = []
    for day in sorted(by_day):
        point = _choose(by_day[day])
        if point.value is None:
            continue
        rows.append(Row(None, day, point.value, point.currency, point.found_as, point.facts))
        oldest = _oldest(by_day[day], point.currency)
        if oldest is not None and oldest != point.value:
            restated.append(Restated(None, day, oldest, point.value, point.currency))
    return tuple(rows), tuple(restated)
