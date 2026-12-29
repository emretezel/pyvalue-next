"""One basis for an amount worked out of two reports (ADR 0147).

No report states a fourth quarter: it is the year less its first nine
months, each read from the newest report that states it. A company that
sells a business restates what it reported, a report at a time, so the two
amounts may be on two bases:

- S&P Global's report of September 2026 restated the nine months of 2025
  without a business it sold, 4,268 million for 4,596, when no report had
  restated the year yet, 6,227. The last quarter of 2025 came to 1,959, with
  nine months of that business in it. It was 1,631.
- Intuit's report for fiscal 2019 restated the year 2017, 1,390 million for
  1,367, and no report restated its nine months, 1,377. The last quarter
  came to 13, where it was a loss of 10.

Such a stretch is taken as its first report states it (the author's choice,
2026-12-29). What tells it: the newer of the two reports gives its stretch
another amount than an older report did, and every report gives the other
stretch one amount. Two stretches that were both restated are on the new
basis both, and are left alone.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Source
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.sources.xbrl import Fact

# How far two reports' amounts for one period may be apart, as a share, and
# still be one amount: a report may round to millions what another printed
# in tenths of them. A restatement moves more.
RESTATED_BY: float = 0.005

# A line as a report is asked for it: what its tag is matched by, what its
# part of the company is matched by, and whether it is added or taken away.
type _Way = tuple[tuple[str, str | None, int], ...]

# The periods of each report that say nothing, by the report's place: a
# quarter's column a quarterly report tagged as a year (ADR 0096).
type Silent = Sequence[frozenset[tuple[date, date]]]


@dataclass(frozen=True, slots=True)
class Read:
    """One line of a stretch.

    Attributes:
        source: Where its amount comes from: a fact of a report, or a number
            quoted from one of its pages.
        weight: 1 where the figure adds the line, -1 where it takes it away.
    """

    source: Source
    weight: int


@dataclass(frozen=True, slots=True)
class Stretch:
    """A period one report states, as an answer reads it there.

    Attributes:
        report: The report's place among the company's, the oldest first.
        first_day: The first day of the period.
        last_day: Its last day.
        lines: The lines read for it.
    """

    report: int
    first_day: date
    last_day: date
    lines: tuple[Read, ...]

    @property
    def amount(self) -> int | None:
        """What the lines come to; None where one is a number quoted from a page."""
        facts = [(line.weight, line.source.fact) for line in self.lines]
        if any(fact is None for _, fact in facts):
            return None
        return sum(weight * fact.value for weight, fact in facts if fact is not None)


def _way(stretch: Stretch) -> _Way:
    """Return how a stretch is read, so that another report can be asked the same."""
    return tuple(
        sorted(
            (
                (
                    tag_key(line.source.fact.tag),
                    None
                    if line.source.fact.breakdown is None
                    else breakdown_key(line.source.fact.breakdown),
                    line.weight,
                )
                for line in stretch.lines
                if line.source.fact is not None
            ),
            # A stretch may read one tag for the company as a whole and for
            # a part of it, where the reports changed between the two: Yum!
            # Brands' income tax. The line of the whole comes first.
            key=lambda each: (each[0], each[1] or "", each[2]),
        )
    )


def _stated(report: Report, way: _Way, first_day: date, last_day: date) -> tuple[Fact, ...] | None:
    """Return a report's facts for a period, read one way; None where it lacks a line of it."""
    facts: list[Fact] = []
    for tag, part, _ in way:
        fact = (
            report.facts.get((tag, first_day, last_day))
            if part is None
            else report.parts.get((tag, part, first_day, last_day))
        )
        if fact is None:
            return None
        facts.append(fact)
    return tuple(facts)


def _history(
    filings: CompanyFilings, silent: Silent, ways: Sequence[_Way], stretch: Stretch
) -> list[Stretch]:
    """Return what every report states for a stretch's period, the oldest report first.

    Each report is asked every way a stretch of the amount is read. So a tag
    that changed between the two stretches hides nothing: Intuit's year is
    under one tag in the report that restated it, and under the tag of its
    nine months in the reports before.
    """
    period = (stretch.first_day, stretch.last_day)
    found: list[Stretch] = []
    for place, report in enumerate(filings.reports):
        if period in silent[place]:
            continue
        for way in ways:
            facts = _stated(report, way, *period)
            if facts is not None:
                lines = tuple(
                    Read(Source(place, fact), weight)
                    for fact, (_, _, weight) in zip(facts, way, strict=True)
                )
                found.append(Stretch(place, *period, lines))
    return found


def _one_amount(stated: int | None, read: int) -> bool:
    """Say whether a report's amount is the one read, within what rounding moves."""
    return stated is not None and abs(stated - read) <= RESTATED_BY * abs(read)


def on_one_basis(
    filings: CompanyFilings, silent: Silent, stretches: Sequence[Stretch]
) -> tuple[Stretch, ...] | None:
    """Return the stretches of an amount on one basis; None where they are on one already.

    Args:
        filings: The company and its reports, the oldest first.
        silent: The periods of each report that say nothing.
        stretches: The stretches the amount is worked out of, each as the
            newest report that states it has it.

    Returns:
        The stretches in the same order, one or more of them as its first
        report states it; None where nothing is to change.
    """
    amounts = [stretch.amount for stretch in stretches]
    if len(stretches) < 2 or any(amount is None for amount in amounts):
        return None
    # The ways in the order of the stretches, each once.
    ways = list(dict.fromkeys(_way(stretch) for stretch in stretches))
    histories = [_history(filings, silent, ways, stretch) for stretch in stretches]
    # A stretch every report gives one amount was never restated: it is as
    # first reported.
    never = [
        amount is not None and all(_one_amount(each.amount, amount) for each in history)
        for amount, history in zip(amounts, histories, strict=True)
    ]
    found = list(stretches)
    for place, (newer, amount, history) in enumerate(
        zip(stretches, amounts, histories, strict=True)
    ):
        before = [each for each in history if each.report < newer.report]
        if amount is None or all(_one_amount(each.amount, amount) for each in before):
            continue
        # Restated by its report. It mixes with a stretch of the same months
        # that an older report gives, and no report restated.
        mixes = any(
            never[other]
            and older.report < newer.report
            and older.first_day <= newer.last_day
            and newer.first_day <= older.last_day
            for other, older in enumerate(stretches)
        )
        # Its first report is the oldest, which ``before`` begins with.
        if mixes and not _one_amount(before[0].amount, amount):
            found[place] = before[0]
    return None if found == list(stretches) else tuple(found)
