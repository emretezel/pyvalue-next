"""The share counts of a company's reports, put on one basis (ADR 0169).

A share count is kept as a report states it (ADR 0052), and two things make
the counts of one company's reports differ by more than the shares it issued
or bought back:

- **A split.** After a split of two for one every later report counts twice
  the shares. A report states its own year and the two before it, so the two
  years before a split are stated again on the new basis, and the years
  before those never are.
- **A fault of scale.** A report may state 205 million shares as 205: the
  number of the page, without the page's "in millions".

Both are told the same way, from the reports themselves: a later report
states an earlier period again, and the two counts give a ratio. Where every
such ratio of one report is one number, that number is what the report's
basis differs by. Where they are not one number, the report did something
else (a new accounting rule, a year stated again without a business), and
code does not guess it: the agent is asked.

**The arithmetic is exact.** A ratio is a fraction of two whole counts. A
count is printed in millions with one decimal, so the ratio of two printed
counts is a split's ratio only nearly: it is taken as the plain ratio it is
within half a percent of, such as 3/2.

Nothing here knows of a report, a tag or an answer: the rule is handed
counts and gives factors.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from statistics import median

# How far from 1 a ratio may be for two reports to stand on one basis: a
# later report states a count again a little off for many reasons that are
# no split, and the smallest split there is, a dividend of a few percent
# paid in shares, moves every count by more.
SAME: Fraction = Fraction(2, 100)

# How far the ratios of one report may be from each other to be one number.
# Two counts printed in millions with one decimal give a ratio that is off
# by a twentieth of a percent at a company with a hundred million shares.
ONE_NUMBER: Fraction = Fraction(5, 1000)

# What a fault of scale is a power of: a page prints its counts in thousands
# or in millions.
_THOUSAND: Fraction = Fraction(1000)

# The largest ratio a split alone is taken to have. No company splits its
# shares two hundred for one; a ratio beyond it holds a fault of scale.
_MOST_OF_A_SPLIT: Fraction = Fraction(200)

# The largest denominator of a plain ratio: five for four and twenty-one for
# twenty (a dividend of five percent in shares) are such ratios.
_PLAINEST: int = 20


@dataclass(frozen=True, slots=True)
class Counted:
    """What one report states a share count to be, for one period.

    Attributes:
        report: The report's place among the company's, the oldest first.
        first_day: The first day of the period.
        last_day: Its last day.
        shares: The number of shares the report states.
    """

    report: int
    first_day: date
    last_day: date
    shares: int


@dataclass(frozen=True, slots=True)
class Split:
    """A change of basis: the first report that counts the shares another way.

    Attributes:
        report: The report's place among the company's.
        ratio: How many shares it counts for each one the reports before it
            count: 2 after a split of two for one.
    """

    report: int
    ratio: Fraction


@dataclass(frozen=True, slots=True)
class Unclear:
    """A report that states earlier periods again at ratios that are not one number.

    Attributes:
        report: The report's place among the company's.
        lowest: The lowest of its ratios to what earlier reports stated.
        highest: The highest of them.
    """

    report: int
    lowest: Fraction
    highest: Fraction


@dataclass(frozen=True, slots=True)
class Basis:
    """What each report's counts are multiplied by to stand on one basis.

    The basis is that of the company's newest report, at the largest scale
    any of its reports states the count at: a fault of scale is a page's
    number typed without the page's thousands or millions, which states too
    few shares.

    Attributes:
        factors: The factor of each report that states a count, by the
            report's place.
        splits: The changes of basis found, the oldest first.
        off_scale: The reports whose counts are off in scale, each with the
            power of a thousand its counts are multiplied by.
        unclear: The reports whose ratios are not one number. No factor is
            taken from them.
    """

    factors: Mapping[int, Fraction] = field(default_factory=dict)
    splits: tuple[Split, ...] = ()
    off_scale: Mapping[int, int] = field(default_factory=dict)
    unclear: tuple[Unclear, ...] = ()

    def factor(self, report: int) -> Fraction:
        """Return what a report's counts are multiplied by; 1 for a report that states none."""
        return self.factors.get(report, Fraction(1))

    def on_it(self, report: int, shares: int) -> int:
        """Return a report's count on the one basis, as a whole number of shares."""
        return round(shares * self.factor(report))


def _thousands(ratio: Fraction) -> int:
    """Say which power of a thousand a ratio holds beyond what a split can be."""
    power = 0
    while ratio > _MOST_OF_A_SPLIT:
        ratio /= _THOUSAND
        power += 1
    while ratio * _MOST_OF_A_SPLIT < 1:
        ratio *= _THOUSAND
        power -= 1
    return power


def _plain(ratio: Fraction) -> Fraction | None:
    """Return the plain ratio a ratio is within half a percent of; None where it is near none."""
    near = ratio.limit_denominator(_PLAINEST)
    if near > 0 and abs(near / ratio - 1) <= ONE_NUMBER:
        return near
    return None


def _step(ratios: Sequence[Fraction]) -> tuple[Fraction, int] | None:
    """Say what one report's ratios make of its basis: a split's ratio and a power of a thousand.

    Args:
        ratios: For each period the report states that an earlier report
            stated too, the report's count over the earlier one, both held
            against the basis the reports stand on so far.

    Returns:
        (1, 0) where the report stands on that basis. None where its ratios
        are not one number, or where its one ratio is no plain one: a single
        period stated again a few percent off is no split.
    """
    same = (Fraction(1), 0)
    if all(abs(ratio - 1) <= SAME for ratio in ratios):
        return same
    middle = median(ratios)
    if any(abs(ratio / middle - 1) > ONE_NUMBER for ratio in ratios):
        return None
    power = _thousands(middle)
    rest = middle / _THOUSAND**power
    if abs(rest - 1) <= SAME:
        # A fault of scale alone; or, with no power, ratios that are one
        # number a hair beyond the limit: the same basis.
        return (Fraction(1), power)
    plain = _plain(rest)
    if plain is None and len(ratios) < 2:
        return None
    return (rest if plain is None else plain, power)


def basis_of(counts: Sequence[Counted]) -> Basis:
    """Work out what puts the counts of a company's reports on one basis.

    The reports are walked from the oldest to the newest. Each period a
    report states that an earlier report stated too gives a ratio, taken
    against the newest earlier statement of the period.

    Args:
        counts: What each report states, for each period it states. A count
            of zero or below says nothing, and is passed over.

    Returns:
        The factor of each report, and what was found.
    """
    by_report: dict[int, dict[tuple[date, date], int]] = {}
    for each in counts:
        if each.shares > 0:
            by_report.setdefault(each.report, {})[(each.first_day, each.last_day)] = each.shares
    # Each report's basis, in units of the oldest report's: how many shares
    # it counts for one of those, and the power of a thousand of its scale.
    ratio_of: dict[int, Fraction] = {}
    power_of: dict[int, int] = {}
    # The newest report so far that states each period.
    stated_by: dict[tuple[date, date], int] = {}
    splits: list[Split] = []
    unclear: list[Unclear] = []
    ratio, power = Fraction(1), 0
    for report in sorted(by_report):
        ratios: list[Fraction] = []
        for period, shares in by_report[report].items():
            earlier = stated_by.get(period)
            if earlier is None:
                continue
            # The earlier report's count, moved from its own basis to the
            # basis the reports stand on so far.
            moved = (
                by_report[earlier][period]
                * (ratio / ratio_of[earlier])
                * _THOUSAND ** (power - power_of[earlier])
            )
            ratios.append(Fraction(shares) / moved)
        step = _step(ratios)
        if step is None:
            unclear.append(Unclear(report, min(ratios), max(ratios)))
        else:
            if step[0] != 1:
                splits.append(Split(report, step[0]))
            ratio *= step[0]
            power += step[1]
        ratio_of[report], power_of[report] = ratio, power
        for period in by_report[report]:
            stated_by[period] = report
    if not by_report:
        return Basis()
    # The largest scale is right. How many reports stand on each side says
    # nothing: every report of McDonald's since 2024 states its count a
    # million times too small, and in some years they will be most of its
    # reports. A growth of the count is the same at either scale.
    right = max(power_of.values())
    return Basis(
        factors={
            report: (ratio / ratio_of[report]) * _THOUSAND ** (right - power_of[report])
            for report in by_report
        },
        splits=tuple(splits),
        off_scale={
            report: right - power_of[report] for report in by_report if power_of[report] != right
        },
        unclear=tuple(unclear),
    )
