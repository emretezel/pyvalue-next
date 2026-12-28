"""Parts of a company, as its reports state a line for them (ADR 0140).

A report may state a line for a part of the company: Ford its debt payable
within one year for its car business and for Ford Credit. A part is written
as an axis and a member, `us-gaap:StatementBusinessSegmentsAxis=
f:FordCreditMember`, or several joined by `|` (ADR 0051). An answer names a
line for a part by that text.

This module tells parts apart and looks them up, so that the doubts can ask
what a reader of the page would: is a part counted beside a part of itself,
does the report state the line for another part too, does a part state more
than the line as a whole. It judges nothing itself.

Author: Emre Tezel
"""

from collections.abc import Sequence
from datetime import date

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term, breakdown_key, tag_key
from pyvalue.poc2.lines import Amounts
from pyvalue.sources.xbrl import Fact


def pairs(part: str) -> frozenset[str]:
    """Return what a part names, each axis with its member, as the parts are matched."""
    return frozenset(breakdown_key(part).split("|"))


def _axes(part: str) -> frozenset[str]:
    """Return the axes a part names."""
    return frozenset(pair.partition("=")[0] for pair in pairs(part))


def is_part_of(part: str, whole: str) -> bool:
    """Say whether a part is a part of another part: it names all the other names, and more.

    The car business's unsecured debt, by segment and by kind of debt, is a
    part of the car business's debt, by segment. Added to it, it counts
    twice.
    """
    return pairs(whole) < pairs(part)


def of_one_kind(part: str, other: str) -> bool:
    """Say whether two parts are of the same kind: the same axes, with another member.

    The car business and Ford Credit, both by segment. A report that states
    a line for one usually states it for the other, and the line as a whole
    is the two together.
    """
    return _axes(part) == _axes(other) and pairs(part) != pairs(other)


def amounts_on(filings: CompanyFilings, term: Term, days: Sequence[date]) -> dict[date, int]:
    """Return what the reports state for one line an answer names, on each of some days.

    The amount is the one the load would read (``lines.Amounts``). A day no
    report states the line for is left out.

    Args:
        filings: The company and its reports, the oldest first.
        term: The line: a tag, for the company as a whole or for a part.
        days: The days to look on.
    """
    key = tag_key(term.tag)
    part = None if term.breakdown is None else breakdown_key(term.breakdown)
    amounts = Amounts[str]()
    for report in filings.reports:
        for day in days:
            fact = (
                report.facts.get((key, None, day))
                if part is None
                else report.parts.get((key, part, None, day))
            )
            if fact is not None:
                amounts.put(key, day, fact.value, report)
    return {day: stated.value for day, stated in amounts.of(key).items()}


def by_tag_and_day(report: Report) -> dict[tuple[str, date], tuple[Fact, ...]]:
    """Return the balances one report states for parts of the company, by tag and day.

    Each tag by what it is matched by (``mapping.tag_key``).
    """
    found: dict[tuple[str, date], list[Fact]] = {}
    for (key, _, first_day, day), fact in report.parts.items():
        if first_day is None and fact.breakdown is not None:
            found.setdefault((key, day), []).append(fact)
    return {place: tuple(facts) for place, facts in found.items()}
