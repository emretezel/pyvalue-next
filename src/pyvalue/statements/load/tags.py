"""One report's tags into figures and share counts (ADR 0049, ADR 0053, ADR 0055, ADR 0056).

Which tag of a report gives each figure, for each period the report states,
by the rows of the mapping file that apply to its company; then the checks
of one figure. The newer report wins later, when a company's reports are put
together (``company``).

What the rules settle here:

- **One tag for a figure and period** (ADR 0055, rule 15): a tag the
  report's own sums put under another is dropped; a tag its main statement
  shows comes before one only in a note; then the order of the file. A row
  marked `on_statement` counts only where its figure's own statement shows
  the line (ADR 0056).
- **A line beside it** (ADR 0062): where one sum of the report adds a line
  the mapping names `beside` to the same total as that tag, the figure is
  the two together. The amortization of intangibles under "depreciation and
  amortization" is the case.
- **Parts** (rule 16) only from the lines a main statement shows. A part
  another part of the group adds in is dropped; one it takes away is added
  back (ADR 0056).
- **A line shown only split up** (rule 17) added over product or service.
- **The checks of one figure** (ADR 0053): a negative where the figure
  cannot be is left out, unless a sign row says the company typed it wrong;
  an absurd amount is left out.
- **Share counts** as stated, the whole company's or a class's (ADR 0052).

Author: Emre Tezel
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from pyvalue.db import FoundAs
from pyvalue.sources.xbrl import SHARES, Fact
from pyvalue.statements.checks import is_absurd, is_impossible
from pyvalue.statements.decisions.mapping import CompanyMapping, MappingRow, own_name
from pyvalue.statements.figures import (
    BALANCE_SHEET_FIGURES,
    SHARE_COUNTS,
    STATEMENT_FIGURES,
    Figure,
)
from pyvalue.statements.load.report_view import CLASS_OF_SHARE, ReportView, rounding
from pyvalue.statements.load.result import Finding, FindingKind


@dataclass(frozen=True, slots=True)
class Figured:
    """What one report states of one figure, for one period or day.

    Attributes:
        figure: The figure.
        first_day: The first day of the period; None for a balance.
        last_day: The last day of the period, or the day.
        value: The amount; None where the checks left it out.
        currency: The currency.
        rounding: The coarser rounding of its facts.
        found_as: `stated`, `sign_corrected` or `sum_of_parts`.
        facts: Its facts, as positions in ``ReadReport.kept``.
    """

    figure: Figure
    first_day: date | None
    last_day: date
    value: int | None
    currency: str
    rounding: int
    found_as: FoundAs
    facts: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Counted:
    """A share count one report states.

    Attributes:
        figure: Which count.
        first_day: The first day of an average's period; None for a count.
        last_day: The day of the count, or the last day of the period.
        share_class: The class, from the fact's breakdown; None for all.
        shares: The number of shares.
        fact: The fact, as a position in ``ReadReport.kept``.
    """

    figure: Figure
    first_day: date | None
    last_day: date
    share_class: str | None
    shares: int
    fact: int


# What a figure is found as: its value, rounding, how, facts, and the tag
# named in a finding about it.
type _Found = tuple[int, int, FoundAs, tuple[Fact, ...], str]


def _stated(
    view: ReportView,
    mapping: CompanyMapping,
    figure: Figure,
    start: date | None,
    end: date,
    currency: str,
) -> _Found | None:
    """The figure as one tag states it (rule 15)."""
    candidates: list[tuple[MappingRow, Fact]] = []
    for row in mapping.states.get(figure, ()):
        fact = view.fact_for(row, start, end, currency)
        if fact is not None:
            candidates.append((row, fact))
    if not candidates:
        return None
    # A tag the report's own sums put under another listed one is a part of it.
    tops = [
        (row, fact)
        for row, fact in candidates
        if not any(view.below(fact.tag, other.tag) for _, other in candidates if other is not fact)
    ] or candidates
    shown = [(row, fact) for row, fact in tops if fact.tag in view.all_lines] or tops
    row, fact = shown[0]
    beside = _beside(view, mapping, figure, fact, start, end, currency)
    if beside:
        value = row.as_figure(fact.value) + sum(
            other_row.as_figure(other.value) for other_row, other in beside
        )
        coarsest = max(rounding(each) for each in (fact, *(other for _, other in beside)))
        facts = (fact, *(other for _, other in beside))
        return value, coarsest, FoundAs.SUM_OF_PARTS, facts, fact.tag
    return row.as_figure(fact.value), rounding(fact), FoundAs.STATED, (fact,), fact.tag


def _beside(
    view: ReportView,
    mapping: CompanyMapping,
    figure: Figure,
    stated: Fact,
    start: date | None,
    end: date,
    currency: str,
) -> list[tuple[MappingRow, Fact]]:
    """The lines a sum of the report adds beside the line that states a figure (ADR 0062).

    CME's cash-flow statement shows "depreciation and amortization" of 108
    million and, as a line of its own, the amortization of purchased
    intangibles of 223 million; its depreciation and amortization is 331.
    The report's sum is the evidence that the second is not inside the
    first: without one nothing is added, as for a line in a note.
    """
    found: list[tuple[MappingRow, Fact]] = []
    taken = {stated.tag}
    for row in mapping.beside.get(figure, ()):
        fact = view.fact_for(row, start, end, currency)
        if fact is None or fact.tag in taken:
            continue
        # A line the report's sums put inside the stated one is in its amount.
        if view.below(fact.tag, stated.tag) or not view.side_by_side(stated.tag, fact.tag):
            continue
        taken.add(fact.tag)
        found.append((row, fact))
    return found


def _summed(
    view: ReportView,
    mapping: CompanyMapping,
    figure: Figure,
    start: date | None,
    end: date,
    currency: str,
) -> _Found | None:
    """The figure as the sum of parts a main statement shows (rule 16)."""
    for group in mapping.parts.get(figure, ()):
        present = [
            (row, fact)
            for row in group
            if (fact := view.fact_for(row, start, end, currency)) is not None
            and fact.tag in view.all_lines
        ]
        # A part another part adds in is counted inside it; a part another
        # takes away, such as preferred dividends from the income left to
        # common shareholders, is not, and is added back (ADR 0056).
        present = [
            (row, fact)
            for row, fact in present
            if not any(view.adds(other.tag, fact.tag) for _, other in present if other is not fact)
        ]
        if present and len(present) >= group[0].at_least:
            value = sum(row.as_figure(fact.value) for row, fact in present)
            coarsest = max(rounding(fact) for _, fact in present)
            facts = tuple(fact for _, fact in present)
            return value, coarsest, FoundAs.SUM_OF_PARTS, facts, facts[0].tag
    return None


def _split(
    view: ReportView,
    mapping: CompanyMapping,
    figure: Figure,
    start: date | None,
    end: date,
    currency: str,
) -> _Found | None:
    """The figure as a main-statement line shown only split up (rule 17)."""
    for row in mapping.states.get(figure, ()):
        parts = [
            fact
            for fact in view.parts.get(
                (row.name if row.is_own_tag else row.tag, start, end, currency), []
            )
            if view.on_statement(row, fact.tag)
        ]
        # A member that holds other members shown beside it is their total.
        members = {fact.breakdown.partition("=")[2]: fact for fact in parts if fact.breakdown}
        leaves = [
            fact
            for member, fact in members.items()
            if not any(view.below(other, member) for other in members if other != member)
        ]
        if len(leaves) >= 2:
            value = sum(row.as_figure(fact.value) for fact in leaves)
            coarsest = max(rounding(fact) for fact in leaves)
            return value, coarsest, FoundAs.SUM_OF_PARTS, tuple(leaves), row.tag
    return None


def figures(view: ReportView, mapping: CompanyMapping) -> tuple[list[Figured], list[Finding]]:
    """Every figure the report states, for every period it states, and what the checks found.

    A figure the checks leave out is kept with no value, so that it stays
    absent for its period: no older report takes its place (ADR 0055, rule 13).
    """
    currency = view.currency
    if currency is None:
        return [], []
    found: list[Figured] = []
    findings: list[Finding] = []
    for figure in sorted(STATEMENT_FIGURES):
        periods: Iterable[tuple[date | None, date]] = (
            ((None, day) for day in sorted(view.balance_days))
            if figure in BALANCE_SHEET_FIGURES
            else sorted(view.flow_periods)
        )
        for start, end in periods:
            got = (
                _stated(view, mapping, figure, start, end, currency)
                or _summed(view, mapping, figure, start, end, currency)
                or _split(view, mapping, figure, start, end, currency)
            )
            if got is None:
                continue
            value, coarsest, found_as, facts, tag = got
            kept: int | None = value
            if is_impossible(figure, value):
                if value < 0 and mapping.typed_wrong(tag):
                    kept, found_as = -value, FoundAs.SIGN_CORRECTED
                else:
                    kept = None
                    findings.append(
                        view.finding(
                            FindingKind.IMPOSSIBLE_NEGATIVE, figure.value, start, end, value, tag
                        )
                    )
            if kept is not None and is_absurd(kept):
                findings.append(
                    view.finding(FindingKind.ABSURD_VALUE, figure.value, start, end, kept, tag)
                )
                kept = None
            found.append(
                Figured(figure, start, end, kept, currency, coarsest, found_as, view.ids(facts))
            )
    return found, findings


def counts(view: ReportView, mapping: CompanyMapping) -> tuple[list[Counted], list[Finding]]:
    """The share counts the report states, by the mapping's rows of the three counts."""
    counted: list[Counted] = []
    findings: list[Finding] = []
    shares = [fact for fact in view.kept if fact.unit == SHARES]
    for figure in sorted(SHARE_COUNTS):
        for row in mapping.states.get(figure, ()):
            facts = [
                fact
                for fact in shares
                if (fact.tag == row.tag or (row.is_own_tag and own_name(fact.tag) == row.name))
                and (fact.breakdown is None or fact.breakdown.startswith(f"{CLASS_OF_SHARE}="))
                and _counts_for(figure, fact, view)
            ]
            if not facts:
                continue
            for fact in facts:
                if fact.value == 0:
                    # A class with no shares outstanding: true, and kept as
                    # a fact; a count of none is no row of `share_count`.
                    continue
                if fact.value < 0:
                    findings.append(
                        view.finding(
                            FindingKind.IMPOSSIBLE_NEGATIVE,
                            figure.value,
                            fact.start,
                            fact.end,
                            fact.value,
                            fact.tag,
                        )
                    )
                    continue
                share_class = None if fact.breakdown is None else fact.breakdown.partition("=")[2]
                (position,) = view.ids((fact,))
                counted.append(
                    Counted(figure, fact.start, fact.end, share_class, fact.value, position)
                )
            break
    return counted, findings


def _counts_for(figure: Figure, fact: Fact, view: ReportView) -> bool:
    """Say whether a fact is of the kind of period a count is: a day, or an average's period."""
    if figure is Figure.DILUTED_SHARES_AVERAGE:
        return fact.start is not None and (fact.start, fact.end) in view.flow_periods
    if figure is Figure.SHARES_OUTSTANDING:
        return fact.start is None and fact.end in view.balance_days
    # The cover page's count is on its own day, a few weeks after the year end.
    return fact.start is None
