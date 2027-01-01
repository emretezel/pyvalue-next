"""The lines a period is read from, and a line that stands beside them (ADR 0161, 0165).

Two figures of the income statement are printed on more than one line at
some companies: the interest of a lending arm beside the rest's, the cost of
the drugs a health insurer sells beside what it pays for its members' care.
Each is asked about a line of the statement that the answer leaves out, and
each holds the sign of a named line against the report's own sums. What the
two checks share is here, so that neither figure has a copy:

- a wanted period with the lines it is read from and the lines the answer
  names for it;
- whether a line of the statement stands beside those, or is one of them
  under another tag, by another part, or inside a sum;
- the lines an answer names;
- the sign each line has in the income before tax, by every report's sums.

What a second line is called, and what is asked about it, is each figure's
own (``interest_expense_doubts``, ``cost_of_revenue_doubts``).

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.poc2.flows import FlowLine, PeriodsRead
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.sums import signs_under
from pyvalue.poc2.tax_sums import taxed_sums

# What names a line: what its tag is matched by, and what its part of the
# company is matched by, None for the company as a whole.
type Key = tuple[str, str | None]


def key_of(tag: str, breakdown: str | None) -> Key:
    """Return what names a line, from its tag and its part as a report or an answer writes them."""
    return tag_key(tag), None if breakdown is None else breakdown_key(breakdown)


@dataclass(frozen=True, slots=True)
class PeriodRead:
    """One wanted period that an answer reads from tagged lines.

    Attributes:
        each: The period, as the answer gives it.
        years: Whether it is a fiscal year.
        keys: The lines it is read from.
        named: The lines the answer names for it: those of the line of the
            answer that holds on its last day. One of them may not be read,
            where the report the period is read from states another.
        on_statement: Whether a line it is read from stands on a statement
            of the figure's kind, in whichever report.
    """

    each: DayRead
    years: bool
    keys: frozenset[Key]
    named: frozenset[Key]
    on_statement: bool

    @property
    def amounts(self) -> set[int]:
        """The amounts of the lines read, whatever their sign."""
        return {abs(part.value) for part in self.each.parts if part.tag and part.value is not None}


def every_period(read: PeriodsRead) -> list[tuple[DayRead, bool]]:
    """Return every wanted period, each with whether it is a fiscal year."""
    return [*((each, True) for each in read.years), *((each, False) for each in read.quarters)]


def periods_read(lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer) -> list[PeriodRead]:
    """Return the wanted periods an answer reads from tagged lines, each with what it reads.

    Where a line stands is told by the line, over all the reports: a later
    report may state in a note what an earlier one printed on its income
    statement, and the period is still read from the statement's line.

    Args:
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    on_statement = {(line.key, line.part_key) for line in lines if line.on_sheet}
    found: list[PeriodRead] = []
    for each, years in every_period(read):
        keys = frozenset(key_of(part.tag, part.breakdown) for part in each.parts if part.tag)
        if each.state is not DayState.READ or not keys:
            continue
        row = answer.row_for(each.day)
        named = frozenset(
            key_of(term.tag, term.breakdown) for term in (() if row is None else row.terms)
        )
        found.append(PeriodRead(each, years, keys, named, bool(keys & on_statement)))
    return found


def stated_in(line: FlowLine, day: date, years: bool) -> int:
    """Return what the reports state for a line in a period; zero where they state nothing.

    Args:
        line: The line.
        day: The period's last day.
        years: Whether the period is a fiscal year.
    """
    stated = (line.by_year if years else line.by_day).get(day)
    return 0 if stated is None else stated.value


def stands_beside(line: FlowLine, period: PeriodRead, holds: Mapping[str, Set[str]]) -> bool:
    """Say whether a line is a second line beside those a period reads.

    It is none where the answer names it for the period, where it is the
    whole of a line whose parts are read or a part of one read whole, where
    its part of the company is read under another tag, and where a report's
    own sum adds it into a line that is read or a line that is read into it.

    Args:
        line: A line of a statement that can be the figure by its name.
        period: The period, with the lines it is read from.
        holds: For every sum of a report, the lines added into it, however
            deep (``doubts.held_by_sums``).
    """
    if (line.key, line.part_key) in period.keys | period.named:
        return False
    whole = {key for key, part in period.keys if part is None}
    by_part = {key for key, part in period.keys if part is not None}
    if line.key in (by_part if line.part is None else whole):
        return False
    if line.part_key is not None and line.part_key in {part for _, part in period.keys}:
        return False
    return not any(
        line.key in holds.get(key, ()) or key in holds.get(line.key, ()) for key in whole | by_part
    )


def lines_named(lines: Sequence[FlowLine], answer: Answer) -> list[FlowLine]:
    """Return the lines an answer names, of the company or of a part of it, in a fixed order.

    Args:
        lines: Every line the agent is shown in a list.
        answer: The answer.
    """
    by_key = {(line.key, line.part_key): line for line in lines}
    named = sorted(
        {key_of(term.tag, term.breakdown) for row in answer.rows for term in row.terms},
        key=lambda key: (key[0], key[1] or ""),
    )
    return [by_key[key] for key in named if key in by_key]


def signs_to_pretax(filings: CompanyFilings) -> dict[str, set[int]]:
    """Return the sign each line has in the income before tax, by every report's own sums.

    The income before tax of a report is the line its own sum takes the
    income tax from (``tax_sums.taxed_sums``). A line the reports take away
    there is a cost or an expense; one they add is an income.

    Returns:
        For each line, by what its tag is matched by, the signs the reports
        give it: one sign where they agree.
    """
    found: dict[str, set[int]] = {}
    for report in filings.reports:
        for taxed in taxed_sums(report):
            for pretax in taxed.before:
                for key, sign in signs_under(report, pretax).items():
                    found.setdefault(key, set()).add(sign)
    return found
