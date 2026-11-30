"""Which interim dates of a statement fit a fiscal year (ADR 0034).

A provider's interim list does not say how long a row is or which quarter it
is. The first thing that can be known is the spacing of the dates: a year
that holds four dates about three months apart, the last on the year end, has
quarters; one that holds two dates about six months apart has halves. A year
whose dates are anything else (a quarter missing, a stray row) is not read:
which row covers what cannot be told. A looser walk over the dates, as for the
fiscal years, was measured and refused: with one quarter missing it takes a
three-month quarter for a half-year.

The running year, after the latest fiscal year, has no year end yet. Its
dates must go on with the latest year's spacing from that year's end.

Nothing here looks at an amount: how the figures of the rows add up to the
year is ``interim_build``. The module reads no file, no database and no clock.

Author: Emre Tezel
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from enum import Enum
from types import MappingProxyType


class Cadence(Enum):
    """How often a company's interim rows of one statement come in a year.

    The value is the number of months between two rows.
    """

    QUARTERS = 3
    HALVES = 6

    @property
    def per_year(self) -> int:
        """How many rows a year has: four quarters or two halves."""
        return 12 // self.value

    def spaced(self, days: int) -> bool:
        """Say whether two dates ``days`` apart are one step of this cadence.

        A quarter is 80 to 100 days, which covers 13-week quarters and calendar
        quarters alike; a half-year is 170 to 195 days. The spans do not
        overlap, so a date can never be read as both.
        """
        low, high = _SPACING[self]
        return low <= days <= high


# The span of days between two dates one step apart, by cadence.
_SPACING: Mapping[Cadence, tuple[int, int]] = MappingProxyType(
    {
        Cadence.QUARTERS: (80, 100),
        Cadence.HALVES: (170, 195),
    }
)


@dataclass(frozen=True, slots=True)
class Grid:
    """The interim dates of one statement in one year, and their cadence.

    Attributes:
        cadence: Quarters or halves.
        dates: The dates, oldest first. For a finished year there are as many
            as the cadence has in a year, and the last is the year end. For the
            running year there are one to that many, all after the latest year
            end.
    """

    cadence: Cadence
    dates: tuple[date, ...]


def within(start: date, end: date, dates: Iterable[date]) -> tuple[date, ...]:
    """Return the dates after ``start`` and up to and including ``end``, oldest first.

    Args:
        start: The end of the year before.
        end: The end of the year.
        dates: A statement's interim dates.
    """
    return tuple(sorted(each for each in set(dates) if start < each <= end))


def _steps(start: date, dates: tuple[date, ...]) -> list[int]:
    """Return the days from ``start`` to the first date and between each two after it."""
    points = (start, *dates)
    return [(later - earlier).days for earlier, later in zip(points, points[1:], strict=False)]


def year_grid(year_before: date, year_end: date, dates: Iterable[date]) -> Grid | None:
    """Return the grid of a finished fiscal year's interim dates, or ``None``.

    Args:
        year_before: The end of the year before.
        year_end: The end of the year.
        dates: The statement's interim dates; those outside the year are not
            looked at.

    Returns:
        Quarters when the year holds four dates, each 80 to 100 days after the
        one before (the first after the end of the year before), the last on
        the year end; halves for two dates 170 to 195 days apart. ``None``
        for anything else, an empty year included: the caller tells a year
        without interim rows from one with irregular dates.
    """
    inside = within(year_before, year_end, dates)
    if not inside or inside[-1] != year_end:
        return None
    steps = _steps(year_before, inside)
    for cadence in Cadence:
        if len(inside) == cadence.per_year and all(cadence.spaced(step) for step in steps):
            return Grid(cadence=cadence, dates=inside)
    return None


def running_grid(cadence: Cadence, year_end: date, dates: Iterable[date]) -> Grid | None:
    """Return the grid of the running year's interim dates, or ``None``.

    The running year is the one after the latest fiscal year. Its rows are
    read as the latest year's were, so their dates must go on with its
    cadence.

    Args:
        cadence: The cadence of the latest fiscal year's interim rows.
        year_end: The end of the latest fiscal year.
        dates: The statement's interim dates; those up to the year end are not
            looked at.

    Returns:
        The dates after the year end when each is one step of the cadence
        after the one before (the first after the year end) and there are no
        more than a year holds. ``None`` when they do not, or when there is no
        such date.
    """
    after = tuple(sorted(each for each in set(dates) if each > year_end))
    if not after or len(after) > cadence.per_year:
        return None
    if not all(cadence.spaced(step) for step in _steps(year_end, after)):
        return None
    return Grid(cadence=cadence, dates=after)
