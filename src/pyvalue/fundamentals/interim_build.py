"""How a statement's interim rows of a year are built, and how long each value is (ADR 0034).

The provider never says how many months an interim value covers. What can be
known is how the values of a finished year relate to the year: they add up to
it, they build up to it, or two of them make it. Each of these is a **build**,
and each build tells the length of every value:

| Build | The values against the year | Quarters | Halves |
|---|---|---|---|
| Parts | They add up to it | 3, 3, 3, 3 | 6, 6 |
| Year to date | They build up to it (*) | 3, 6, 9, (12) | 6, (12) |
| Halves inside quarters | The 2nd plus the 4th equal it | (–), 6, (–), 6 | |

(*) None is smaller in size than the one before, and the last equals it.

A length in brackets is not stored: a 12-month value is the year itself, and
the first and third rows of a half-year reporter are made up by the provider
(half of the next row), not reported by the company.

A figure fits a build when its values do what the build says, within the
tolerance of ADR 0030 (``differ``). A year to date must build up. Measured on
2026-11-30, most series whose last value equals the year fall on the way
(depreciation 3,585 of 4,428), which a running total of a figure that cannot
be negative never does: those are quarters with the year written into the
last row, and reading them as year to date would turn a quarter into nine
months.

A statement's rows of a year have one length each, so the statement gets one
build: the one most of its figures fit on their own. A figure that does not
fit it is still stored by it, with a warning (``pyvalue.fundamentals.interim``):
a mismatch does not say whether the quarters or the year are wrong.

What is stored of a figure's values of a year is a **reading**: for each row,
the value and its length, or nothing. A build gives the reading of the values
as reported. A rule of ADR 0035 (``pyvalue.fundamentals.rules``) gives its own
for a figure that fits no build, such as a half-year written into the second
row.

The module is pure: it takes whole amounts and returns answers.

Author: Emre Tezel
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType

from pyvalue.fundamentals.checks import differ
from pyvalue.fundamentals.interim_grid import Cadence


class Build(Enum):
    """How a year's interim values of one figure relate to the year.

    The order is the order of preference when a vote is tied: parts is what
    an interim row is in nine years out of ten.
    """

    PARTS = "parts"
    YEAR_TO_DATE = "year_to_date"
    HALVES_INSIDE_QUARTERS = "halves_inside_quarters"


# The months each value of a year covers, by cadence and build, position by
# position. ``None`` is a value that is not stored. The running year reads
# the same tuple by position, so it never stores a 12-month value either.
_MONTHS: Mapping[tuple[Cadence, Build], tuple[int | None, ...]] = MappingProxyType(
    {
        (Cadence.QUARTERS, Build.PARTS): (3, 3, 3, 3),
        (Cadence.QUARTERS, Build.YEAR_TO_DATE): (3, 6, 9, None),
        (Cadence.QUARTERS, Build.HALVES_INSIDE_QUARTERS): (None, 6, None, 6),
        (Cadence.HALVES, Build.PARTS): (6, 6),
        (Cadence.HALVES, Build.YEAR_TO_DATE): (6, None),
    }
)


def fitting_builds(
    cadence: Cadence, year: int | None, values: Sequence[int | None]
) -> frozenset[Build]:
    """Return every build a figure's interim values of a finished year fit.

    Several builds fit when the first values sum to about nothing, as for a
    dividend paid once a year: then 0, 0, 0, 5 adds up to 5 and also builds
    up to it. The statement's build decides between them.

    A year to date fits only when no value is smaller in size than the one
    before it. A running total of a figure that cannot be negative never
    falls, and one of a buyback grows more negative; a series that falls is
    quarters with the year written into the last row.

    Args:
        cadence: The cadence of the year's interim rows.
        year: The year's figure as reported, in whole units, or ``None``
            when the year does not give it.
        values: The figure in each interim row of the year, oldest first,
            or ``None`` where a row does not give it.

    Returns:
        The builds that fit. None fit when the year or a row lacks the
        figure: nothing can be proven then.
    """
    if year is None or len(values) != cadence.per_year:
        return frozenset()
    known = [value for value in values if value is not None]
    if len(known) != len(values):
        return frozenset()
    fits: set[Build] = set()
    if not differ(sum(known), year):
        fits.add(Build.PARTS)
    builds_up = all(
        abs(earlier) <= abs(later) for earlier, later in zip(known, known[1:], strict=False)
    )
    if builds_up and not differ(known[-1], year):
        fits.add(Build.YEAR_TO_DATE)
    if cadence is Cadence.QUARTERS and not differ(known[1] + known[3], year):
        fits.add(Build.HALVES_INSIDE_QUARTERS)
    return frozenset(fits)


def statement_build(fits: Iterable[frozenset[Build]]) -> Build | None:
    """Return the build of a statement's interim rows of a year, from its figures' fits.

    Each figure that exactly one build fits is a vote for that build; the
    build with most votes wins. A tie, no vote at all included, goes to the
    first build in the order of ``Build`` that some figure fits.

    Args:
        fits: For each figure the statement's interim rows report, the builds
            its values fit.

    Returns:
        The build, or ``None`` when no figure fits any: the length of the
        rows is then not known.
    """
    every = list(fits)
    fitted = {build for each in every for build in each}
    if not fitted:
        return None
    votes = Counter(next(iter(each)) for each in every if len(each) == 1)
    order = list(Build)
    return max(fitted, key=lambda build: (votes[build], -order.index(build)))


def stored_months(cadence: Cadence, build: Build) -> tuple[int | None, ...]:
    """Return the months each interim value of a year covers, by position.

    Args:
        cadence: Quarters or halves.
        build: How the values are built.

    Returns:
        One entry per row of a year, ``None`` where the value is not stored.

    Raises:
        ValueError: For halves inside quarters with a cadence of halves,
            which ``fitting_builds`` never gives.
    """
    months = _MONTHS.get((cadence, build))
    if months is None:
        raise ValueError(f"no {build.value} build for {cadence.name.lower()}")
    return months


@dataclass(frozen=True, slots=True)
class Reading:
    """How one figure's interim values of a year are stored.

    A build reads the values as reported, each with the length of its
    position (``build_reading``). A rule of ADR 0035 reads them its own way:
    it may store a value with another length, leave one out, or set one. A
    correction of ADR 0036 then sets or empties a value of a given length.

    Attributes:
        stored: For each interim row, oldest first, the months and the value
            stored, or ``None`` where nothing is stored. The running year may
            have fewer rows than a year.
        fixed: The positions whose value a rule or a correction set against
            what the provider reports: a sign a rule restored, a zero for a
            quarter in which nothing was paid, a value read in the company's
            report. A check never undoes a rule or a correction (ADR 0035,
            ADR 0036), so it does not empty them.
    """

    stored: tuple[tuple[int, int] | None, ...]
    fixed: frozenset[int] = frozenset()


def build_reading(cadence: Cadence, build: Build, values: Sequence[int | None]) -> Reading:
    """Return the reading of a figure's interim values by a build.

    Args:
        cadence: Quarters or halves.
        build: How the values are built.
        values: The figure in each interim row, oldest first, or ``None``
            where a row does not give it. The running year may have fewer.

    Returns:
        Each value with the months of its position; nothing where the build
        does not store the position or the row does not give the figure.
    """
    return Reading(
        stored=tuple(
            None if length is None or value is None else (length, value)
            for length, value in zip(stored_months(cadence, build), values, strict=False)
        )
    )
