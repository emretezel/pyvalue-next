"""One report: the facts it keeps, and the figures it states (ADR 0049, ADR 0055, ADR 0056).

The first pass of the load, report by report. What a report states is read
from its own words only: no other report is looked at here, so a report's
figures are the same whichever reports stand beside it. The newer report
wins later, when a company's reports are put together (``company``).

What the rules of ADR 0055 settle here:

- **Which periods a report states** (rule 1): a flow for the periods its
  income or cash-flow statement shows, a balance on the days its balance
  sheet shows. The amount may come from a note, but only for such a period.
- **The report's currency** (rule 2): the one most of its main-statement
  amounts are in. Amounts in another currency stay facts and give no figure.
- **One tag for a figure and period** (rule 15): a tag the report's own sums
  put under another is dropped; a tag its main statement shows comes before
  one only in a note; then the order of the file. A row marked `on_statement`
  counts only where its figure's own statement shows the line (ADR 0056).
- **Parts** (rule 16) only from the lines a main statement shows. A part
  another part of the group adds in is dropped; one it takes away is added
  back (ADR 0056).
- **A line shown only split up** (rule 17) added over product or service.
- **The checks of one figure** (ADR 0053): a negative where the figure
  cannot be is left out, unless a sign row says the company typed it wrong;
  an absurd amount is left out.

Author: Emre Tezel
"""

import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.db import FoundAs
from pyvalue.sources.sec import SavedReport, StatementKind
from pyvalue.sources.xbrl import SHARES, Fact, Section
from pyvalue.statements.checks import is_absurd, is_impossible
from pyvalue.statements.decisions.mapping import (
    STANDARD_VOCABULARIES,
    Direction,
    Kind,
    MappingRow,
    Shown,
    Sign,
)
from pyvalue.statements.figures import (
    BALANCE_SHEET_FIGURES,
    FIGURES,
    SHARE_COUNTS,
    STATEMENT_FIGURES,
    Figure,
    Statement,
)
from pyvalue.statements.load.result import Finding, FindingKind

# The breakdown a line shown only split up is added over (ADR 0055, rule 17).
# A subsidiary's own lines (`dei:LegalEntityAxis`) and every other breakdown
# are never added.
PARTS_AXES: frozenset[str] = frozenset({"srt:ProductOrServiceAxis"})

# The breakdown of a figure by class of share, kept as a fact (ADR 0041) and
# read as a share count by class (ADR 0052).
CLASS_OF_SHARE: str = "us-gaap:StatementClassOfStockAxis"

# Where a figure that no listed tag gives may sit under a company's own tag:
# a pattern tried on the tag's name, on the figure's own statement. Taken
# from the census of `docs/sec-tags.md`. It only points a person or an agent
# at a line; a row of the mapping file decides.
OWN_TAG_PATTERNS: Mapping[Figure, re.Pattern[str]] = {
    Figure.REVENUE: re.compile(r"Revenue|Sales(?!And|Tax|Commission)"),
    Figure.COST_OF_REVENUE: re.compile(r"CostOf(Sales|Revenue|Goods|Products?|Services?)"),
    Figure.OPERATING_INCOME: re.compile(r"^(Total)?Operating(Income|Profit|Earnings|Result)"),
    Figure.INTEREST_EXPENSE: re.compile(r"Interest(Expense|AndDebt|Cost)|Financ\w*(Cost|Expense)"),
    Figure.PRETAX_INCOME: re.compile(r"Before(Income)?Tax"),
    Figure.NET_INCOME: re.compile(r"^(Net)?(Income|Earnings|Profit)(Loss)?$"),
    Figure.DEPRECIATION_AMORTIZATION: re.compile(r"Depreciat"),
    Figure.CAPITAL_EXPENDITURE: re.compile(
        r"Capital(Expenditure|Addition)|(Purchase|Acquisition|PaymentsToAcquire|PaymentsFor)s?(Of|To)?"
        r"(Property|Plant|Equipment|FixedAssets|Tangible)"
    ),
    Figure.DIVIDENDS_PAID: re.compile(r"Dividend"),
    # Chevron's cash and cash equivalents without its time deposits (ADR 0056).
    Figure.CASH: re.compile(r"^Cash(And)?(Cash)?Equivalents|^Cash$"),
    Figure.SHARE_REPURCHASES: re.compile(r"Repurchase|Buyback|BuyBack|TreasuryS(tock|hares)"),
    Figure.SHORT_TERM_DEBT: re.compile(r"(ShortTerm|Current)\w*(Debt|Borrowing)|CommercialPaper"),
    Figure.LONG_TERM_DEBT: re.compile(
        r"(LongTerm|Noncurrent)\w*(Debt|Borrowing|Notes)|SeniorNotes"
    ),
}

# The statement each figure is on: where its own-tag line is looked for, and
# where a row marked `on_statement` must find its line.
_STATEMENT_KIND: Mapping[Statement, StatementKind] = {
    Statement.INCOME: StatementKind.INCOME,
    Statement.CASH_FLOW: StatementKind.CASH_FLOW,
    Statement.BALANCE_SHEET: StatementKind.BALANCE_SHEET,
}
_STATEMENT_OF: Mapping[Figure, StatementKind] = {
    figure: _STATEMENT_KIND[statement]
    for statement, figures in FIGURES.items()
    for figure in figures
}


@dataclass(frozen=True, slots=True)
class CompanyMapping:
    """The rows of the mapping file that apply to one company.

    Attributes:
        states: For each figure, the rows of tags that state it, in order.
        parts: For each figure, the groups of parts, in order.
        sign_errors: The tags, or a company's own tags' names, under which
            the company typed a negative sign wrong.
        rows: Every row that applies, standard and the company's own.
        tags: The standard tags the rows name.
        own_names: The names of the company's own tags the rows name.
    """

    states: Mapping[Figure, tuple[MappingRow, ...]]
    parts: Mapping[Figure, tuple[tuple[MappingRow, ...], ...]]
    sign_errors: frozenset[str]
    rows: tuple[MappingRow, ...]
    tags: frozenset[str]
    own_names: frozenset[str]

    def places(self, tag: str) -> bool:
        """Say whether a row of the mapping names a tag of a report."""
        own = _own_name(tag)
        return own in self.own_names if own is not None else tag in self.tags


def company_mapping(rows: Iterable[MappingRow], numbers: Iterable[str]) -> CompanyMapping:
    """Return the rows that apply to a company: the standard ones and its own.

    Args:
        rows: Every row of the mapping file.
        numbers: The company's numbers at the SEC.
    """
    names = {f"SEC:{number}" for number in numbers}
    applying = tuple(row for row in rows if row.company is None or row.company in names)
    states: dict[Figure, list[MappingRow]] = {}
    groups: dict[Figure, dict[int, list[MappingRow]]] = {}
    # A company's sign row names a standard tag again, in the standard row's
    # place: the tag is placed once, or a part would be added twice. The
    # company's row comes first, so it is the one placed.
    placed: set[tuple[str, Figure, Kind, int]] = set()
    for row in sorted(applying, key=lambda each: (each.order, each.company is None, each.tag)):
        key = (row.tag, row.figure, row.kind, row.order)
        if key in placed:
            continue
        placed.add(key)
        if row.kind is Kind.STATES:
            states.setdefault(row.figure, []).append(row)
        else:
            groups.setdefault(row.figure, {}).setdefault(row.order, []).append(row)
    return CompanyMapping(
        states={figure: tuple(found) for figure, found in states.items()},
        parts={
            figure: tuple(tuple(group[order]) for order in sorted(group))
            for figure, group in groups.items()
        },
        sign_errors=frozenset(
            row.name if row.is_own_tag else row.tag
            for row in applying
            if row.sign is Sign.NEGATIVE_IS_ERROR
        ),
        rows=applying,
        tags=frozenset(row.tag for row in applying if not row.is_own_tag),
        own_names=frozenset(row.name for row in applying if row.is_own_tag),
    )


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


@dataclass(frozen=True, slots=True)
class ReadReport:
    """What one report gives the load.

    Attributes:
        kept: The facts kept of it (ADR 0041, ADR 0051).
        currency: The report's currency; None where it states no money.
        flow_periods: The periods its income and cash-flow statements show.
        balance_days: The days its balance sheet shows.
        period_end: The last day of the period it is for.
        own_year: For a yearly report, the period its statements cover: the
            latest, and the longest of those.
        figures: What it states of each figure.
        counts: The share counts it states.
        findings: What it gives a person or an agent to look at.
    """

    kept: tuple[Fact, ...]
    currency: str | None
    flow_periods: frozenset[tuple[date, date]]
    balance_days: frozenset[date]
    period_end: date
    own_year: tuple[date, date] | None
    figures: tuple[Figured, ...]
    counts: tuple[Counted, ...]
    findings: tuple[Finding, ...]


def _rounding(fact: Fact) -> int:
    """A fact's rounding in whole units; an exact or unknown one counts as 1."""
    return fact.rounded_to or 1


def _own_name(tag: str) -> str | None:
    """The name of a company's own tag; None for a standard one."""
    vocabulary, _, name = tag.partition(":")
    return None if vocabulary in STANDARD_VOCABULARIES else name


class _Report:
    """The working state of one report's first pass."""

    def __init__(self, report: SavedReport, mapping: CompanyMapping, company: str) -> None:
        self.report = report
        self.mapping = mapping
        self.company = company
        self.findings: list[Finding] = []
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
        self.position = {id(fact): position for position, fact in enumerate(self.kept)}
        # Whole-company facts by tag and period; a company's own by its name.
        self.by_tag: dict[tuple[str, date | None, date, str], Fact] = {}
        self.by_own: dict[tuple[str, date | None, date, str], Fact] = {}
        for fact in self.whole:
            self.by_tag[(fact.tag, fact.start, fact.end, fact.unit)] = fact
            own = _own_name(fact.tag)
            if own is not None:
                self.by_own.setdefault((own, fact.start, fact.end, fact.unit), fact)
        # The parts of lines shown only split up, by tag and period.
        self.parts: dict[tuple[str, date | None, date, str], list[Fact]] = {}
        for fact in self.kept:
            if fact.breakdown is not None and fact.breakdown.partition("=")[0] in PARTS_AXES:
                key = (fact.tag, fact.start, fact.end, fact.unit)
                self.parts.setdefault(key, []).append(fact)
                own_part = _own_name(fact.tag)
                if own_part is not None:
                    self.parts.setdefault((own_part, fact.start, fact.end, fact.unit), []).append(
                        fact
                    )
        self.whole_by_tag: dict[str, list[Fact]] = {}
        for fact in self.whole:
            self.whole_by_tag.setdefault(fact.tag, []).append(fact)
        self.children: dict[str, set[str]] = {}
        self.parents: dict[str, set[str]] = {}
        # The parts of each total with the sign each is summed with: 1 where
        # it is added, -1 where it is taken away.
        self.signed: dict[str, set[tuple[str, int]]] = {}
        for sections in self.sections.values():
            for section in sections:
                for each in section.sums:
                    self.children.setdefault(each.total, set()).add(each.part)
                    self.parents.setdefault(each.part, set()).add(each.total)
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

    def shows(self, fact: Fact) -> bool:
        """Say whether a fact is of a period, or a day, the report's statements show."""
        if fact.start is None:
            return fact.end in self.balance_days
        return (fact.start, fact.end) in self.flow_periods

    def below(self, tag: str, other: str) -> bool:
        """Say whether the report's own sums put a tag under another."""
        seen: set[str] = set()
        waiting = list(self.children.get(other, ()))
        while waiting:
            each = waiting.pop()
            if each == tag:
                return True
            if each not in seen:
                seen.add(each)
                waiting.extend(self.children.get(each, ()))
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

    def on_statement(self, row: MappingRow, tag: str) -> bool:
        """Say whether a line may give a row's figure: anywhere, or only on its statement."""
        if row.shown is not Shown.ON_STATEMENT:
            return True
        return tag in self.lines.get(_STATEMENT_OF[row.figure], frozenset())

    def fact_for(self, row: MappingRow, start: date | None, end: date, unit: str) -> Fact | None:
        """The whole-company fact of a row's tag for a period, in a unit.

        None where the report states none, or where the row counts only for a
        line its figure's statement shows and the statement does not show it.
        """
        if row.is_own_tag:
            fact = self.by_own.get((row.name, start, end, unit))
        else:
            fact = self.by_tag.get((row.tag, start, end, unit))
        return fact if fact is not None and self.on_statement(row, fact.tag) else None

    def ids(self, facts: Iterable[Fact]) -> tuple[int, ...]:
        """The positions of facts among the kept ones."""
        return tuple(self.position[id(fact)] for fact in facts)


def _signed(row: MappingRow, value: int) -> int:
    """A tag's amount as its figure: turned where the tag's sign is the figure's reverse."""
    return -value if row.direction is Direction.OPPOSITE else value


def _stated(
    state: _Report, figure: Figure, start: date | None, end: date, currency: str
) -> tuple[int, int, FoundAs, tuple[Fact, ...], str] | None:
    """The figure as one tag states it (rule 15): value, rounding, how, facts, tag."""
    candidates: list[tuple[MappingRow, Fact]] = []
    for row in state.mapping.states.get(figure, ()):
        fact = state.fact_for(row, start, end, currency)
        if fact is not None:
            candidates.append((row, fact))
    if not candidates:
        return None
    # A tag the report's own sums put under another listed one is a part of it.
    tops = [
        (row, fact)
        for row, fact in candidates
        if not any(state.below(fact.tag, other.tag) for _, other in candidates if other is not fact)
    ] or candidates
    shown = [(row, fact) for row, fact in tops if fact.tag in state.all_lines] or tops
    row, fact = shown[0]
    return _signed(row, fact.value), _rounding(fact), FoundAs.STATED, (fact,), fact.tag


def _summed(
    state: _Report, figure: Figure, start: date | None, end: date, currency: str
) -> tuple[int, int, FoundAs, tuple[Fact, ...], str] | None:
    """The figure as the sum of parts a main statement shows (rule 16)."""
    for group in state.mapping.parts.get(figure, ()):
        present = [
            (row, fact)
            for row in group
            if (fact := state.fact_for(row, start, end, currency)) is not None
            and fact.tag in state.all_lines
        ]
        # A part another part adds in is counted inside it; a part another
        # takes away, such as preferred dividends from the income left to
        # common shareholders, is not, and is added back (ADR 0056).
        present = [
            (row, fact)
            for row, fact in present
            if not any(state.adds(other.tag, fact.tag) for _, other in present if other is not fact)
        ]
        if present and len(present) >= group[0].at_least:
            value = sum(_signed(row, fact.value) for row, fact in present)
            rounding = max(_rounding(fact) for _, fact in present)
            facts = tuple(fact for _, fact in present)
            return value, rounding, FoundAs.SUM_OF_PARTS, facts, facts[0].tag
    return None


def _split(
    state: _Report, figure: Figure, start: date | None, end: date, currency: str
) -> tuple[int, int, FoundAs, tuple[Fact, ...], str] | None:
    """The figure as a main-statement line shown only split up (rule 17)."""
    for row in state.mapping.states.get(figure, ()):
        parts = [
            fact
            for fact in state.parts.get(
                (row.name if row.is_own_tag else row.tag, start, end, currency), []
            )
            if state.on_statement(row, fact.tag)
        ]
        # A member that holds other members shown beside it is their total.
        members = {fact.breakdown.partition("=")[2]: fact for fact in parts if fact.breakdown}
        leaves = [
            fact
            for member, fact in members.items()
            if not any(state.below(other, member) for other in members if other != member)
        ]
        if len(leaves) >= 2:
            value = sum(_signed(row, fact.value) for fact in leaves)
            rounding = max(_rounding(fact) for fact in leaves)
            return value, rounding, FoundAs.SUM_OF_PARTS, tuple(leaves), row.tag
    return None


def _figures(state: _Report) -> list[Figured]:
    """Every figure the report states, for every period it states (the first pass)."""
    currency = state.currency
    if currency is None:
        return []
    found: list[Figured] = []
    for figure in sorted(STATEMENT_FIGURES):
        periods: Iterable[tuple[date | None, date]] = (
            ((None, day) for day in sorted(state.balance_days))
            if figure in BALANCE_SHEET_FIGURES
            else sorted(state.flow_periods)
        )
        for start, end in periods:
            got = (
                _stated(state, figure, start, end, currency)
                or _summed(state, figure, start, end, currency)
                or _split(state, figure, start, end, currency)
            )
            if got is None:
                continue
            value, rounding, found_as, facts, tag = got
            kept: int | None = value
            if is_impossible(figure, value):
                own = _own_name(tag)
                if value < 0 and (own if own is not None else tag) in state.mapping.sign_errors:
                    kept, found_as = -value, FoundAs.SIGN_CORRECTED
                else:
                    kept = None
                    state.findings.append(
                        _finding(
                            state,
                            FindingKind.IMPOSSIBLE_NEGATIVE,
                            figure.value,
                            start,
                            end,
                            value,
                            tag,
                        )
                    )
            if kept is not None and is_absurd(kept):
                state.findings.append(
                    _finding(state, FindingKind.ABSURD_VALUE, figure.value, start, end, kept, tag)
                )
                kept = None
            found.append(
                Figured(figure, start, end, kept, currency, rounding, found_as, state.ids(facts))
            )
    return found


def _counts(state: _Report) -> list[Counted]:
    """The share counts the report states, by the mapping's rows of the three counts."""
    counted: list[Counted] = []
    shares = [fact for fact in state.kept if fact.unit == SHARES]
    for figure in sorted(SHARE_COUNTS):
        for row in state.mapping.states.get(figure, ()):
            facts = [
                fact
                for fact in shares
                if (fact.tag == row.tag or (row.is_own_tag and _own_name(fact.tag) == row.name))
                and (fact.breakdown is None or fact.breakdown.startswith(f"{CLASS_OF_SHARE}="))
                and _counts_for(figure, fact, state)
            ]
            if not facts:
                continue
            for fact in facts:
                if fact.value == 0:
                    # A class with no shares outstanding: true, and kept as
                    # a fact; a count of none is no row of `share_count`.
                    continue
                if fact.value < 0:
                    state.findings.append(
                        _finding(
                            state,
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
                counted.append(
                    Counted(
                        figure,
                        fact.start,
                        fact.end,
                        share_class,
                        fact.value,
                        state.position[id(fact)],
                    )
                )
            break
    return counted


def _counts_for(figure: Figure, fact: Fact, state: _Report) -> bool:
    """Say whether a fact is of the kind of period a count is: a day, or an average's period."""
    if figure is Figure.DILUTED_SHARES_AVERAGE:
        return fact.start is not None and (fact.start, fact.end) in state.flow_periods
    if figure is Figure.SHARES_OUTSTANDING:
        return fact.start is None and fact.end in state.balance_days
    # The cover page's count is on its own day, a few weeks after the year end.
    return fact.start is None


def _finding(
    state: _Report,
    kind: FindingKind,
    figure: str,
    start: date | None,
    end: date | None,
    amount: int | None,
    detail: str,
    other: int | None = None,
) -> Finding:
    """A finding of this report."""
    return Finding(
        kind,
        state.company,
        state.report.filer,
        state.report.filing,
        figure,
        start,
        end,
        amount,
        other,
        detail,
    )


def _placed(state: _Report) -> set[str]:
    """The tags of the report's lines that a row of the mapping file places."""
    return {tag for tag in state.all_lines if state.mapping.places(tag)}


def _unplaced(state: _Report, placed: set[str]) -> None:
    """Report each main-statement line no row places and no sum of the filing explains.

    A line the filing's own sums put into its statement, as a part or a
    total, is explained: it adds up to the lines around it, as a receivable
    to current assets, whether or not pyvalue keeps it (ADR 0053).
    """
    in_sums = set(state.children) | set(state.parents)
    with_amounts = {
        fact.tag
        for fact in state.whole
        if fact.unit == state.currency and fact.tag in state.all_lines
    }
    for tag in sorted(with_amounts - placed - in_sums):
        state.findings.append(
            _finding(state, FindingKind.UNPLACED_LINE, tag, None, state.period_end, None, "")
        )


def _own_tag_only(state: _Report, figures: Sequence[Figured]) -> None:
    """Report a figure the report lacks while an own tag on its statement looks like it."""
    have = {each.figure for each in figures if each.last_day == state.period_end}
    for figure, pattern in OWN_TAG_PATTERNS.items():
        if figure in have:
            continue
        lines = state.lines.get(_STATEMENT_OF[figure], frozenset())
        for tag in sorted(lines):
            own = _own_name(tag)
            if own is None or not pattern.search(own):
                continue
            if any(fact.tag == tag and fact.end == state.period_end for fact in state.whole):
                state.findings.append(
                    _finding(
                        state,
                        FindingKind.OWN_TAG_ONLY,
                        figure.value,
                        None,
                        state.period_end,
                        None,
                        tag,
                    )
                )


def _sums(state: _Report, placed: set[str]) -> None:
    """Report a sum of the report's own that does not hold, where it touches a placed line."""
    reported: set[tuple[str, date | None, date]] = set()
    for sections in state.sections.values():
        for section in sections:
            totals: dict[str, list[tuple[str, int]]] = {}
            for each in section.sums:
                totals.setdefault(each.total, []).append((each.part, each.weight))
            for total, parts in totals.items():
                if total not in placed and not any(part in placed for part, _ in parts):
                    continue
                for fact in state.whole_by_tag.get(total, ()):
                    # The report's own period: its comparative columns were
                    # checked in the reports that were theirs.
                    if (
                        fact.unit != state.currency
                        or not state.shows(fact)
                        or fact.end != state.period_end
                    ):
                        continue
                    key = (total, fact.start, fact.end)
                    if key in reported:
                        continue
                    found = [
                        (weight, state.by_tag.get((part, fact.start, fact.end, fact.unit)))
                        for part, weight in parts
                    ]
                    present = [(weight, part) for weight, part in found if part is not None]
                    if not present:
                        continue
                    computed = sum(weight * part.value for weight, part in present)
                    rounding = max([_rounding(fact)] + [_rounding(part) for _, part in present])
                    if abs(fact.value - computed) > rounding * (len(present) + 1) // 2 + 1:
                        reported.add(key)
                        state.findings.append(
                            _finding(
                                state,
                                FindingKind.FILING_SUM_DIFFERS,
                                total,
                                fact.start,
                                fact.end,
                                fact.value,
                                section.definition,
                                computed,
                            )
                        )


def read_report(report: SavedReport, mapping: CompanyMapping, company: str) -> ReadReport:
    """Read one report's facts and figures (the first pass of the load).

    Args:
        report: The saved report.
        mapping: The rows of the mapping file that apply to its company.
        company: The company's name, for the findings.
    """
    state = _Report(report, mapping, company)
    own_year: tuple[date, date] | None = None
    if report.yearly and state.flow_periods:
        latest = max(end for _, end in state.flow_periods)
        own_year = min(
            (period for period in state.flow_periods if period[1] == latest), key=lambda p: p[0]
        )
    figures = _figures(state)
    counts = _counts(state)
    placed = _placed(state)
    _unplaced(state, placed)
    _own_tag_only(state, figures)
    _sums(state, placed)
    for twice in report.instance.stated_twice:
        state.findings.append(
            _finding(
                state,
                FindingKind.FACT_STATED_TWICE,
                twice.tag,
                twice.start,
                twice.end,
                twice.values[0],
                " ".join(str(value) for value in twice.values[1:]),
            )
        )
    return ReadReport(
        kept=state.kept,
        currency=state.currency,
        flow_periods=state.flow_periods,
        balance_days=state.balance_days,
        period_end=state.period_end,
        own_year=own_year,
        figures=tuple(figures),
        counts=tuple(counts),
        findings=tuple(state.findings),
    )
