"""Whether a row of the agent is kept: tried in memory, and judged by the check (ADR 0068).

Nobody approves a row. Code tries it: the company is loaded and checked
again with the row, and the two checks are compared. A row is kept when all
of this holds:

1. **Every tag is in the company's filings**, with an amount in a period a
   statement shows: for the company as a whole, or for the part of it the
   row names (ADR 0070). A tag the agent remembers from elsewhere is refused
   before anything is loaded.
2. **The case's problems are gone.**
3. **No problem is new** among those about what the screen reads, anywhere
   in the company and whatever figure it is about.
4. **No amount is lost** that a fiscal year or the newest period had before,
   of any figure, unless a row of the answer says that figure is not printed
   for that period. A cost of revenue that turns out to be the cost of
   equipment takes gross profit with it; the answer has to say so, in a row
   of its own, or it is refused.

The same function is the agent's tool for trying a row before it answers, so
what it is shown is exactly what it will be judged by.

What this cannot do is said in ADR 0068: it can show that a row is wrong
more often than that it is right. "Not printed" and "right as loaded" settle
a problem on the agent's word, and are listed for reading.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.cases import Case, Difference, difference
from pyvalue.poc.checks import Problem
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import PlainMapping, Term, breakdown_key, tag_key
from pyvalue.poc.output import Checked
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pipeline import checked
from pyvalue.poc.screen import TEN_YEARS
from pyvalue.statements.figures import Figure

# What a period is called where an amount is compared.
_YEAR: str = "fiscal year"
_NEWEST: str = "newest period"


@dataclass(frozen=True, slots=True)
class Change:
    """An amount a row changed, for a fiscal year or the newest period.

    Attributes:
        figure: The figure.
        period: `fiscal year`, or `newest period` for the trailing twelve
            months and the newest balance sheet.
        last_day: The last day of the period.
        before: The amount without the row; None where there was none.
        after: The amount with it; None where there is none.
    """

    figure: Figure
    period: str
    last_day: date
    before: int | None
    after: int | None


@dataclass(frozen=True, slots=True)
class Trial:
    """What trying an answer gave.

    Attributes:
        kept: Whether code keeps the rows.
        refusals: Where it does not, each reason in words; empty where it
            does.
        changes: The amounts the rows change.
        difference: The problems that went, came and stay, in the company.
        after: The company loaded and checked with the rows; None where a
            row was refused before anything was loaded.
    """

    kept: bool
    refusals: tuple[str, ...]
    changes: tuple[Change, ...]
    difference: Difference
    after: Checked | None


def unknown_tags(filings: CompanyFilings, rows: Sequence[AgentRow]) -> tuple[Term, ...]:
    """Return the tags of some rows that no report of the company gives an amount for.

    An amount counts where it is in the report's currency, in a period or
    on a day a statement shows, and for what the row reads the tag for: the
    company as a whole (``filings.Report.facts``), or the part of it the row
    names (``filings.Report.parts``).
    """
    whole = {key for report in filings.reports for key, _, _ in report.facts}
    parts = {(key, part) for report in filings.reports for key, part, _, _ in report.parts}

    def known(term: Term) -> bool:
        if term.breakdown is None:
            return tag_key(term.tag) in whole
        return (tag_key(term.tag), breakdown_key(term.breakdown)) in parts

    return tuple(dict.fromkeys(term for row in rows for term in row.terms if not known(term)))


def _amounts(state: Checked) -> dict[tuple[Figure, str, date], int]:
    """A company's amounts for what the screen reads: ten fiscal years and the newest period."""
    loaded = state.loaded
    found: dict[tuple[Figure, str, date], int] = {}
    for figure in loaded.rows:
        for year in loaded.closed[-TEN_YEARS:]:
            amount = loaded.in_year(figure, year)
            if amount is not None and year.last_day is not None:
                found[(figure, _YEAR, year.last_day)] = amount.value
        newest = loaded.trailing(figure)
        if newest is not None:
            found[(figure, _NEWEST, newest.rows[-1].last_day)] = newest.value
    return found


def _words(problem: Problem) -> str:
    """A problem in a few words, for a reason."""
    return f"{problem.figure.value} {problem.kind.value} for the period to {problem.last_day}"


def try_rows(
    filings: CompanyFilings,
    mapping: PlainMapping,
    kept: Sequence[AgentRow],
    case: Case,
    proposed: Sequence[AgentRow],
    before: Checked | None = None,
) -> Trial:
    """Try an answer to a case, and say whether code keeps it.

    Args:
        filings: The company and its reports.
        mapping: The plain mapping.
        kept: The rows already kept for the company.
        case: The case the answer is for.
        proposed: The rows of the answer.
        before: The company loaded and checked with ``kept``, where the
            caller has it; it is made here otherwise.

    Returns:
        Whether the rows are kept, why not, and what they change.
    """
    was = before if before is not None else checked(filings, mapping, kept)
    unknown = unknown_tags(filings, proposed)
    if unknown:
        name = filings.company.name
        not_there = tuple(
            f"{term.tag} has no amount for the company as a whole in any report of {name}"
            if term.breakdown is None
            else f"{term.tag} has no amount for the part {term.breakdown} in any report of {name}"
            for term in unknown
        )
        return Trial(False, not_there, (), Difference((), (), was.problems), None)

    now = checked(filings, mapping, (*kept, *proposed))
    changed = difference(was.problems, now.problems)
    amounts_before, amounts_after = _amounts(was), _amounts(now)
    changes = tuple(
        Change(figure, period, last_day, amounts_before.get(key), amounts_after.get(key))
        for key in sorted({*amounts_before, *amounts_after}, key=lambda k: (k[0].value, k[2], k[1]))
        for figure, period, last_day in (key,)
        if amounts_before.get(key) != amounts_after.get(key)
    )

    refusals: list[str] = []
    still = {problem.key for problem in now.problems}
    refusals.extend(
        f"still there: {_words(problem)}" for problem in case.problems if problem.key in still
    )
    refusals.extend(f"new: {_words(problem)}" for problem in changed.new if problem.asked)
    for change in changes:
        said = any(
            row.figure is change.figure
            and row.kind is RowKind.NOT_PRINTED
            and row.covers(change.last_day)
            for row in proposed
        )
        if change.after is None and not said:
            refusals.append(
                f"lost: {change.figure.value} of {change.before} for the {change.period} to "
                f"{change.last_day}; an amount may go only where a row says the figure is not "
                "printed for that period"
            )
    return Trial(not refusals, tuple(refusals), changes, changed, now)
