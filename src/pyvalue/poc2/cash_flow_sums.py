"""What a report's own sums say of its operating cash flow (ADR 0157).

A cash-flow statement ends in the change in its cash, and says in a sum of
its own what that change is added up from: the cash from operating
activities, from investing and from financing, and mostly the effect of
exchange rates. The operating line of that sum is the figure, and the sum
tells it where no list of tags can: Deere tags its one operating total as
that of continuing operations in seven reports, and a subtotal before the
changes in working capital is no part of the sum.

A company that sold a business may print that business's cash apart: S&P
Global adds its change in cash up from the cash of its continuing operations
and that of its discontinued ones, each a sum of sections of its own. The
operating part of each belongs to the figure (the author's choice of
2026-12-31: as printed, with a sold business in it). So the figure is every
operating line the change in cash is added up from, straight or through
such a sum.

Code says nothing where it is not sure: a wrong line named here would refuse
a right answer. How a sum is believed is in ``sums``.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from pyvalue.poc.filings import Report, label_of, statement_labels
from pyvalue.poc2.sums import Parts, Period, adds_up, amounts_by_period, statement_sums
from pyvalue.sources.sec import StatementKind

# How a line of a section's cash is told, in its printed name or its tag.
_OPERATING: tuple[str, ...] = ("operating activities", "operatingactivities")
_ANOTHER_SECTION: tuple[str, ...] = (
    "investing activities",
    "investingactivities",
    "financing activities",
    "financingactivities",
)
# What speaks of operating activities and is no cash of the section: the
# lines that lead from the net income to it.
_ON_THE_WAY: tuple[str, ...] = ("adjust", "reconcil")


@dataclass(frozen=True, slots=True)
class OperatingSum:
    """One period of a report, by the sum its change in cash is added up from.

    Attributes:
        lines: The tags of the operating lines the sum adds: mostly one; the
            continuing and the sold business where they are added apart.
        amount: What the report states for them together.
    """

    lines: frozenset[str]
    amount: int


# What a report's sums say of each period its cash-flow statement shows.
type OperatingSums = Mapping[Period, OperatingSum]


class _UnsureError(Exception):
    """The sums of a period do not tell its operating lines."""


def _under(
    tag: str,
    sums: Mapping[str, Parts],
    section: Callable[[str], bool | None],
    amounts: Mapping[str, int],
    above: frozenset[str],
) -> tuple[frozenset[str], bool]:
    """Follow the sums of one period down from a line to the sections it is added up from.

    A line of a section is not looked into: what makes up the cash of
    operating activities is no cash of a section itself.

    Args:
        tag: The line.
        sums: The sums of the cash-flow statement, by their total.
        section: Whether a line is the cash of operating activities (True),
            of investing or financing (False), or of no section (None).
        amounts: The period's amounts, by tag.
        above: The sums already followed on the way here.

    Returns:
        The operating lines under the line, and whether a line of another
        section is under it too.

    Raises:
        _UnsureError: If a sum on the way takes an operating line away, or the
            company's own amounts do not add up by a sum that adds one.
    """
    kind = section(tag)
    if kind is not None:
        return (frozenset({tag}) if kind else frozenset()), not kind
    parts = sums.get(tag)
    if parts is None or tag in above or tag not in amounts:
        return frozenset(), False
    operating: set[str] = set()
    another = False
    for part, weight in parts:
        found, other = _under(part, sums, section, amounts, above | {tag})
        if found and weight < 0:
            raise _UnsureError
        operating.update(found)
        another = another or other
    if operating and not adds_up(tag, parts, amounts, beside=amounts[tag]):
        raise _UnsureError
    return frozenset(operating), another


def _lines_of(
    roots: Sequence[str],
    sums: Mapping[str, Parts],
    section: Callable[[str], bool | None],
    amounts: Mapping[str, int],
) -> frozenset[str] | None:
    """Name the operating lines the change in cash of one period is added up from.

    Args:
        roots: The totals of the cash-flow statement's sums that no other of
            its sums adds.
        sums: The sums of the cash-flow statement, by their total.
        section: Whether a line is the cash of a section (``_under``).
        amounts: The period's amounts, by tag.

    Returns:
        The operating lines the period states an amount for, under the one
        sum that adds an operating line and a line of another section: a
        change in cash. None where no sum or more than one does, or the
        sums do not tell (``_UnsureError``).
    """
    told: list[frozenset[str]] = []
    for root in roots:
        try:
            operating, another = _under(root, sums, section, amounts, frozenset())
        except _UnsureError:
            return None
        if operating and another:
            told.append(operating)
    if len(told) != 1:
        return None
    stated = frozenset(tag for tag in told[0] if tag in amounts)
    return stated or None


def operating_sums(report: Report) -> OperatingSums:
    """Say which operating lines a report's change in cash is added up from, by period.

    The sums of the cash-flow statement are followed down from each total
    that no other of them adds. The one under which a line of operating
    activities and a line of investing or financing stand is the change in
    the company's cash; its operating lines are the figure.

    A sum is believed only where the company's own amounts add up by it
    (``sums.adds_up``).
    """
    labels = statement_labels(report, StatementKind.CASH_FLOW)

    def section(tag: str) -> bool | None:
        text = f"{labels.get(tag) or label_of(report, tag)} {tag}".lower()
        if any(word in text for word in _ON_THE_WAY):
            return None
        if any(word in text for word in _OPERATING):
            return True
        return False if any(word in text for word in _ANOTHER_SECTION) else None

    sums = dict(statement_sums(report, StatementKind.CASH_FLOW))
    added = {tag for parts in sums.values() for tag, _ in parts}
    roots = [total for total in sums if total not in added]

    said: dict[Period, OperatingSum] = {}
    for period, amounts in amounts_by_period(report).items():
        lines = _lines_of(roots, sums, section, amounts)
        if lines is not None:
            said[period] = OperatingSum(lines, sum(amounts[tag] for tag in lines))
    return said
