"""One report as the load sees it: what its statements show (ADR 0051, ADR 0055, ADR 0056).

The first pass reads a report from its own words only. This module gives
those words: the periods and days its statements show, the report's currency,
the lines each statement shows and the sums that join them, the facts the
load keeps, and the look-ups the rest of the first pass asks.

What the rules of ADR 0055 settle here:

- **Which periods a report states** (rule 1): a flow for the periods its
  income or cash-flow statement shows, a balance on the days its balance
  sheet shows. The amount may come from a note, but only for such a period.
- **The report's currency** (rule 2): the one most of its main-statement
  amounts are in. Amounts in another currency stay facts and give no figure.
- **The facts kept** (ADR 0051): the company's as a whole, by class of
  share, and the parts of a main-statement line shown only split up.
- **Which of its own sums can be judged** (ADR 0058): one whose every part
  the report gives an amount for. ``ReportView.sums`` gives them, and
  ``OwnSum`` says whether one holds.

Author: Emre Tezel
"""

from collections import Counter
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.sources.sec import SavedReport, StatementKind
from pyvalue.sources.xbrl import SHARES, Fact, Section
from pyvalue.statements.checks import sum_tolerance
from pyvalue.statements.decisions.mapping import MappingRow, Shown, own_name
from pyvalue.statements.figures import FIGURES, Figure, Statement
from pyvalue.statements.load.result import Finding, FindingKind

# The breakdown a line shown only split up is added over (ADR 0055, rule 17).
# A subsidiary's own lines (`dei:LegalEntityAxis`) and every other breakdown
# are never added.
PARTS_AXES: frozenset[str] = frozenset({"srt:ProductOrServiceAxis"})

# The breakdown of a figure by class of share, kept as a fact (ADR 0041) and
# read as a share count by class (ADR 0052).
CLASS_OF_SHARE: str = "us-gaap:StatementClassOfStockAxis"

# The statement each figure is on: where its own-tag line is looked for, and
# where a row marked `on_statement` must find its line.
_STATEMENT_KIND: Mapping[Statement, StatementKind] = {
    Statement.INCOME: StatementKind.INCOME,
    Statement.CASH_FLOW: StatementKind.CASH_FLOW,
    Statement.BALANCE_SHEET: StatementKind.BALANCE_SHEET,
}
STATEMENT_OF: Mapping[Figure, StatementKind] = {
    figure: _STATEMENT_KIND[statement]
    for statement, figures in FIGURES.items()
    for figure in figures
}


def rounding(fact: Fact) -> int:
    """A fact's rounding in whole units; an exact or unknown one counts as 1."""
    return fact.rounded_to or 1


@dataclass(frozen=True, slots=True)
class OwnSum:
    """One sum of a report's own in one column, with an amount for every part (ADR 0058).

    Attributes:
        definition: The description of the section that states the sum.
        total: The total's amount.
        parts: Each part's weight, 1 where it is added and -1 where it is
            taken away, and its amount.
    """

    definition: str
    total: Fact
    parts: tuple[tuple[int, Fact], ...]

    @property
    def lines(self) -> tuple[Fact, ...]:
        """The amounts the sum joins: its total, then its parts."""
        return (self.total, *(part for _, part in self.parts))

    @property
    def added_up(self) -> int:
        """What the parts add up to, each with its weight."""
        return sum(weight * part.value for weight, part in self.parts)

    @property
    def tolerance(self) -> int:
        """How far the parts may be from the total: every amount is rounded."""
        return sum_tolerance(max(rounding(line) for line in self.lines), len(self.parts))

    @property
    def holds(self) -> bool:
        """Whether the parts add up to the total as the report typed them."""
        return abs(self.total.value - self.added_up) <= self.tolerance

    def holds_turned(self, tag: str) -> bool:
        """Say whether the sum would hold with the sign of one of its lines turned (ADR 0061).

        Args:
            tag: The tag of the line, the total or a part.
        """
        total = -self.total.value if self.total.tag == tag else self.total.value
        added_up = sum(
            weight * (-part.value if part.tag == tag else part.value) for weight, part in self.parts
        )
        return abs(total - added_up) <= self.tolerance


class ReportView:
    """One report's statements, facts and sums, as the first pass reads them.

    Attributes:
        report: The saved report.
        company: The company's name, for the findings.
        sections: For each main statement, its sections.
        lines: For each main statement, the tags of the lines it shows.
        all_lines: The lines of the three statements together.
        whole: The facts of the company as a whole, with no breakdown.
        currency: The report's currency; None where it states no money.
        kept: The facts the load keeps, in the report's order.
        by_tag: The facts of the company as a whole by tag, period and unit.
        whole_by_tag: The facts of the company as a whole by tag.
        parts: The parts of lines shown only split up, by tag, or a company's
            own tag's name, and period.
        signed: The report's own sums: for each total, its parts with the
            sign each is summed with, 1 where it is added and -1 where it is
            taken away.
        flow_periods: The periods its income and cash-flow statements show.
        balance_days: The days its balance sheet shows.
        period_end: The last day of the period the report is for.
    """

    def __init__(self, report: SavedReport, company: str) -> None:
        self.report = report
        self.company = company
        self.sections: dict[StatementKind, list[Section]] = {}
        for statement in report.statements:
            self.sections.setdefault(statement.kind, []).append(statement.section)
        self.lines: dict[StatementKind, frozenset[str]] = {
            kind: frozenset(tag for section in sections for tag in section.lines)
            for kind, sections in self.sections.items()
        }
        self.all_lines = frozenset(tag for lines in self.lines.values() for tag in lines)
        facts = report.instance.facts
        self.whole = [fact for fact in facts if fact.breakdown is None]
        self.currency = self._currency()
        self.kept = self._kept(facts)
        self._position = {id(fact): position for position, fact in enumerate(self.kept)}
        # Whole-company facts by tag and period; a company's own by its name.
        self.by_tag: dict[tuple[str, date | None, date, str], Fact] = {}
        self._by_own: dict[tuple[str, date | None, date, str], Fact] = {}
        for fact in self.whole:
            self.by_tag[(fact.tag, fact.start, fact.end, fact.unit)] = fact
            own = own_name(fact.tag)
            if own is not None:
                self._by_own.setdefault((own, fact.start, fact.end, fact.unit), fact)
        self.parts: dict[tuple[str, date | None, date, str], list[Fact]] = {}
        for fact in self.kept:
            if fact.breakdown is not None and fact.breakdown.partition("=")[0] in PARTS_AXES:
                key = (fact.tag, fact.start, fact.end, fact.unit)
                self.parts.setdefault(key, []).append(fact)
                own_part = own_name(fact.tag)
                if own_part is not None:
                    self.parts.setdefault((own_part, fact.start, fact.end, fact.unit), []).append(
                        fact
                    )
        self.whole_by_tag: dict[str, list[Fact]] = {}
        for fact in self.whole:
            self.whole_by_tag.setdefault(fact.tag, []).append(fact)
        self.signed: dict[str, set[tuple[str, int]]] = {}
        for sections in self.sections.values():
            for section in sections:
                for each in section.sums:
                    self.signed.setdefault(each.total, set()).add(
                        (each.part, 1 if each.weight > 0 else -1)
                    )
        self.flow_periods: frozenset[tuple[date, date]] = frozenset(
            (first, last)
            for kind in (StatementKind.INCOME, StatementKind.CASH_FLOW)
            for first, last in self._columns(kind)
            if first is not None
        )
        self.balance_days = frozenset(
            last for _, last in self._columns(StatementKind.BALANCE_SHEET)
        )
        ends = [end for _, end in self.flow_periods] + list(self.balance_days)
        self.period_end: date = (
            max(ends) if ends else max((fact.end for fact in self.whole), default=report.filed_on)
        )

    def _columns(self, kind: StatementKind) -> frozenset[tuple[date | None, date]]:
        """The periods, or days, a statement shows: its columns (rule 1).

        A statement's tags carry amounts of other periods too: the equity
        statement gives the opening balances of lines the balance sheet
        shows, a yearly report's note of quarterly data gives a few lines by
        quarter. A column is a period for which at least half as many of the
        statement's lines have amounts as for its fullest column.
        """
        lines = self.lines.get(kind, frozenset())
        balance = kind is StatementKind.BALANCE_SHEET
        filled = Counter(
            (fact.start, fact.end)
            for fact in self.whole
            if fact.tag in lines and fact.unit == self.currency and (fact.start is None) == balance
        )
        if not filled:
            return frozenset()
        fullest = max(filled.values())
        return frozenset(period for period, count in filled.items() if count * 2 >= fullest)

    def _currency(self) -> str | None:
        """The currency most of the main-statement amounts are in (rule 2)."""
        money = [fact for fact in self.whole if fact.unit != SHARES]
        shown = Counter(fact.unit for fact in money if fact.tag in self.all_lines)
        counted = shown or Counter(fact.unit for fact in money)
        if not counted:
            return None
        return min(counted, key=lambda unit: (-counted[unit], unit))

    def _kept(self, facts: Sequence[Fact]) -> tuple[Fact, ...]:
        """The facts kept: the company's as a whole, by class of share, parts of a split line."""
        whole_keys = {(fact.tag, fact.start, fact.end, fact.unit) for fact in self.whole}
        kept: list[Fact] = []
        for fact in facts:
            if fact.breakdown is None:
                kept.append(fact)
                continue
            axis, _, member = fact.breakdown.partition("=")
            if "|" in fact.breakdown:
                continue
            if axis == CLASS_OF_SHARE:
                kept.append(fact)
            elif (
                axis in PARTS_AXES
                and fact.tag in self.all_lines
                and member in self.all_lines
                and (fact.tag, fact.start, fact.end, fact.unit) not in whole_keys
            ):
                # ADR 0051: a main-statement line shown only split up.
                kept.append(fact)
        return tuple(kept)

    @property
    def own_year(self) -> tuple[date, date] | None:
        """For a yearly report, the period its statements cover: the latest, and longest."""
        if not self.report.yearly or not self.flow_periods:
            return None
        latest = max(end for _, end in self.flow_periods)
        return min(
            (period for period in self.flow_periods if period[1] == latest), key=lambda p: p[0]
        )

    def in_sums(self) -> set[str]:
        """The lines the report's own sums name, as a total or as a part."""
        return set(self.signed) | {part for parts in self.signed.values() for part, _ in parts}

    def sums(self, naming: Collection[str]) -> Iterator[OwnSum]:
        """Give the report's own sums that name one of some lines, column by column.

        A sum is given for each period, or day, the statements show, in the
        report's currency, in the order of the report: its sections, each
        section's totals, each total's columns. A report may state one sum
        in several sections; each is given.

        Args:
            naming: Tags. A sum counts when its total or one of its parts is
                among them.
        """
        for sections in self.sections.values():
            for section in sections:
                totals: dict[str, list[tuple[str, int]]] = {}
                for each in section.sums:
                    totals.setdefault(each.total, []).append((each.part, each.weight))
                for total, parts in totals.items():
                    if total not in naming and not any(part in naming for part, _ in parts):
                        continue
                    for fact in self.whole_by_tag.get(total, ()):
                        if fact.unit != self.currency or not self.shows(fact):
                            continue
                        present = tuple(
                            (weight, part)
                            for tag, weight in parts
                            if (part := self.by_tag.get((tag, fact.start, fact.end, fact.unit)))
                            is not None
                        )
                        # A part the report gives no amount for is not zero: most
                        # often it is a line shown only split up, as cost of sales
                        # by product and service. Such a sum cannot be judged, and
                        # counted as nothing its part made nine findings in ten a
                        # false alarm (ADR 0058).
                        if len(present) == len(parts):
                            yield OwnSum(section.definition, fact, present)

    def shows(self, fact: Fact) -> bool:
        """Say whether a fact is of a period, or a day, the report's statements show."""
        if fact.start is None:
            return fact.end in self.balance_days
        return (fact.start, fact.end) in self.flow_periods

    def below(self, tag: str, other: str) -> bool:
        """Say whether the report's own sums put a tag under another, with either sign."""
        seen: set[str] = set()
        waiting = [part for part, _ in self.signed.get(other, ())]
        while waiting:
            each = waiting.pop()
            if each == tag:
                return True
            if each not in seen:
                seen.add(each)
                waiting.extend(part for part, _ in self.signed.get(each, ()))
        return False

    def adds(self, total: str, part: str) -> bool:
        """Say whether the report's own sums add a line into another's amount.

        The signs along the way multiply: a part taken away from a part that
        is taken away is added. A line the sums only take away is not in the
        total's amount, so it may be added beside it (ADR 0056).
        """
        seen: set[tuple[str, int]] = set()
        waiting = list(self.signed.get(total, ()))
        while waiting:
            tag, sign = waiting.pop()
            if tag == part and sign > 0:
                return True
            if (tag, sign) not in seen:
                seen.add((tag, sign))
                waiting.extend((child, sign * weight) for child, weight in self.signed.get(tag, ()))
        return False

    def side_by_side(self, tag: str, other: str) -> bool:
        """Say whether one sum of the report adds two lines to the same total.

        Both with the same sign: each is then an amount of its own, for a
        report does not add a total and one of its parts into one sum
        (ADR 0062). A line the sum takes away while it adds the other is
        not beside it.
        """
        return any(
            (tag, sign) in parts and (other, sign) in parts
            for parts in self.signed.values()
            for sign in (1, -1)
        )

    def on_statement(self, row: MappingRow, tag: str) -> bool:
        """Say whether a line may give a row's figure: anywhere, or only on its statement."""
        if row.shown is not Shown.ON_STATEMENT:
            return True
        return tag in self.lines.get(STATEMENT_OF[row.figure], frozenset())

    def fact_for(self, row: MappingRow, start: date | None, end: date, unit: str) -> Fact | None:
        """The whole-company fact of a row's tag for a period, in a unit.

        None where the report states none, or where the row counts only for a
        line its figure's statement shows and the statement does not show it.
        """
        if row.is_own_tag:
            fact = self._by_own.get((row.name, start, end, unit))
        else:
            fact = self.by_tag.get((row.tag, start, end, unit))
        return fact if fact is not None and self.on_statement(row, fact.tag) else None

    def ids(self, facts: Iterable[Fact]) -> tuple[int, ...]:
        """The positions of facts among the kept ones."""
        return tuple(self._position[id(fact)] for fact in facts)

    def finding(
        self,
        kind: FindingKind,
        figure: str,
        start: date | None,
        end: date | None,
        amount: int | None,
        detail: str,
        other: int | None = None,
    ) -> Finding:
        """A finding of this report, naming its company, filer and filing."""
        return Finding(
            kind,
            self.company,
            self.report.filer,
            self.report.filing,
            figure,
            start,
            end,
            amount,
            other,
            detail,
        )
