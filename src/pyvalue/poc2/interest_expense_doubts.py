"""The doubts of interest expense (ADR 0161).

Those any figure of a period has are in ``flow_doubts``, with those of a
figure that cannot be below zero. What is of interest expense alone:

- an income statement prints an interest expense for a period, and the
  answer reads the period from lines that stand on none (``note``): the
  statement's line is the figure, and a note's serves only where the
  statement prints none of its own (ADR 0107);
- an income statement prints a second line of interest expense beside one
  the answer reads, and the answer does not name it (``beside``):
  Caterpillar prints the interest of its financial products among its
  costs and the rest further down;
- a period adds two lines one report states for the company as a whole
  (``two``): two parts of its interest, or one amount counted twice;
- the answer names a line that is called an income, or a statement's line
  of other income and expenses (``never``): interest income is never taken
  off, and the non-operating line is a figure of its own (ADR 0076);
- the answer names a line whose printed name joins interest with something
  else, or is not that of an interest expense (``other``);
- a named line has another sign than the report's own sum to its income
  before tax shows (``sign``): a tag that means interest income less
  interest expense states an expense below zero;
- the answer says the company had no interest expense in a period, and a
  report states one for it (``interest:none``), or a balance sheet shows
  borrowed money in it (``interest:owes``); otherwise it is asked
  where the reports show that the company owed nothing (``zero``). A zero
  passes the gate that reads the figure, so it is never taken on trust.

A second line is told by its name, among the lines of the statement and
those it prints by parts only. A report's sums are the guard: a line added
into one that is read, or one that holds it, is no second line.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.poc2.borrowing import speaks_of_borrowing
from pyvalue.poc2.doubts import Doubt, held_by_sums, listed
from pyvalue.poc2.flow_doubts import named_alone
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.interest_expense import (
    can_be_interest_expense,
    is_interest_expense_alone,
    is_never_the_figure,
    joins_something_else,
    printed_name,
    states_an_expense,
    states_income_less_expense,
)
from pyvalue.poc2.lines import Line, census
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.sums import signs_under
from pyvalue.poc2.tax_sums import taxed_sums
from pyvalue.statements.periods import NEAR

# What names a line: what its tag is matched by, and what its part of the
# company is matched by, None for the company as a whole.
type _Key = tuple[str, str | None]


def _key_of(tag: str, breakdown: str | None) -> _Key:
    """Return what names a line, from its tag and its part as a report or an answer writes them."""
    return tag_key(tag), None if breakdown is None else breakdown_key(breakdown)


@dataclass(frozen=True, slots=True)
class _Read:
    """One wanted period that an answer reads from tagged lines.

    Attributes:
        each: The period, as the answer gives it.
        years: Whether it is a fiscal year.
        keys: The lines it is read from.
        named: The lines the answer names for it: those of the line of the
            answer that holds on its last day. One of them may not be read,
            where the report the period is read from states another.
        on_statement: Whether a line it is read from stands on an income
            statement of the company, in whichever report.
    """

    each: DayRead
    years: bool
    keys: frozenset[_Key]
    named: frozenset[_Key]
    on_statement: bool

    @property
    def amounts(self) -> set[int]:
        """The amounts of the lines read, whatever their sign."""
        return {abs(part.value) for part in self.each.parts if part.tag and part.value is not None}


def _periods(read: PeriodsRead) -> list[tuple[DayRead, bool]]:
    """Return every wanted period, each with whether it is a fiscal year."""
    return [*((each, True) for each in read.years), *((each, False) for each in read.quarters)]


def _periods_read(lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer) -> list[_Read]:
    """Return the wanted periods an answer reads from tagged lines, each with what it reads.

    Where a line stands is told by the line, over all the reports: a later
    report may state in a note what an earlier one printed on its income
    statement, and the period is still read from the statement's line.
    """
    on_statement = {(line.key, line.part_key) for line in lines if line.on_sheet}
    found: list[_Read] = []
    for each, years in _periods(read):
        keys = frozenset(_key_of(part.tag, part.breakdown) for part in each.parts if part.tag)
        if each.state is not DayState.READ or not keys:
            continue
        row = answer.row_for(each.day)
        named = frozenset(
            _key_of(term.tag, term.breakdown) for term in (() if row is None else row.terms)
        )
        found.append(_Read(each, years, keys, named, bool(keys & on_statement)))
    return found


def _stated(line: FlowLine, day: date, years: bool) -> int:
    """Return what the reports state for a line in a period; zero where they state nothing."""
    stated = (line.by_year if years else line.by_day).get(day)
    return 0 if stated is None else stated.value


def _is_an_expense_there(line: FlowLine, amount: int) -> bool:
    """Say whether a line's amount of a period is an expense, and not an income.

    A line under a tag that means income less expense is an expense where
    it is below zero. CoStar Group's net line is an income in most of its
    years, and no interest expense is printed for those.
    """
    if states_income_less_expense(line.tag):
        return amount < 0
    return amount > 0


def _printed_alone(lines: Sequence[FlowLine]) -> list[FlowLine]:
    """Pick the lines of the income statements that are an interest expense and nothing else."""
    return [line for line in lines if line.on_sheet and is_interest_expense_alone(line)]


def read_from_a_note_instead(
    lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Refuse a period read from no income statement where one prints an interest expense for it.

    A note states interest in several ways, net of interest income or on one
    kind of debt alone. Where the statement prints the expense, that line is
    the figure (ADR 0107). A period read from a statement's line and a
    note's beside it is not refused: a lending arm's interest may be stated
    apart in a note alone, and the line is asked about as any that stands
    on no statement is (``flow_doubts.outside_the_statement``).

    Args:
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    printed = _printed_alone(lines)
    found: dict[str, tuple[FlowLine, str, list[date]]] = {}
    for period in _periods_read(lines, read, answer):
        if period.on_statement:
            continue
        each = period.each
        written = " + ".join(sorted({part.written for part in each.parts if part.tag}))
        for line in printed:
            if (line.key, line.part_key) in period.named:
                continue
            if _is_an_expense_there(line, _stated(line, each.day, period.years)):
                found.setdefault(line.written, (line, written, []))[2].append(each.day)
    return [
        Doubt(
            f"note:{key}",
            f"For the periods that end on {listed(sorted(set(days)))} the answer reads "
            f"{written}, which stands on no income statement, and the income statement prints "
            f"{line.label} ({key}) for them. The statement's line is the figure: name it for "
            "them. A note's line is named only for the periods the income statement prints no "
            "interest expense of its own, or beside the statement's line for a lending arm's "
            "interest that it leaves out.",
            refused=True,
        )
        for key, (line, written, days) in sorted(found.items())
    ]


def _beside_the_read(line: FlowLine, period: _Read, holds: dict[str, set[str]]) -> bool:
    """Say whether a line is a second line beside those a period reads.

    It is none where the answer names it for the period, where it is the
    whole of a line whose parts are read or a part of one read whole, where
    its part of the company is read under another tag, and where a report's
    own sum adds it into a line that is read or a line that is read into it.

    Args:
        line: A line of an income statement that is an interest expense.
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


def second_line_left_out(
    filings: CompanyFilings, lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Ask about an interest expense an income statement prints beside one the answer reads.

    Only for a period that reads a line of the income statement: one read
    from a note alone is refused (``read_from_a_note_instead``). A line
    with the amount of one that is read is the same line under another tag.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list, with the parts of
            those an income statement prints by parts only.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.

    Returns:
        One doubt a line, in the order of the lines' tags.
    """
    printed = _printed_alone(lines)
    holds = held_by_sums(filings)
    found: dict[str, tuple[FlowLine, int, date, list[date]]] = {}
    for period in _periods_read(lines, read, answer):
        if not period.on_statement:
            continue
        each = period.each
        amounts = period.amounts
        for line in printed:
            amount = _stated(line, each.day, period.years)
            if not amount or abs(amount) in amounts or not _beside_the_read(line, period, holds):
                continue
            found.setdefault(line.written, (line, amount, each.day, []))[3].append(each.day)
    return [
        Doubt(
            f"beside:{key}",
            f"The income statement prints {line.label} ({key}) for the periods that end on "
            f"{listed(sorted(set(days)))}, {millions(amount)} million for the one that ends on "
            f"{first.isoformat()}, and the answer does not read it there. Where it is interest "
            "the company is charged on what it borrowed, a lending arm's too, name it with the "
            "rest, with its sign, in the same line of the answer. Where it is not, or a line "
            "the answer names holds it, say so under this key.",
        )
        for key, (line, amount, first, days) in sorted(found.items())
    ]


def two_lines_added(read: PeriodsRead) -> list[Doubt]:
    """Ask about two lines of the company as a whole that one report states and a period adds.

    Two lines are together the figure where a statement prints its interest
    in two parts, as a lending arm's and the rest's. They are not where one
    states the other again or holds it: a note's interest on debt beside
    the statement's interest expense, which no sum of a report tells apart.
    The same amount under two tags is refused already (``flow_doubts``).

    Args:
        read: The figure for every wanted period, with the lines the answer
            names (``flow_doubts.named_alone``).
    """
    found: dict[tuple[str, ...], tuple[str, list[date]]] = {}
    for each in (*read.years, *read.quarters):
        for stretch in each.stretches:
            whole = sorted(
                (part.written, part.value)
                for part in stretch.parts
                if part.tag and part.breakdown is None and part.value
            )
            if len(whole) < 2:
                continue
            lines = tuple(written for written, _ in whole)
            stated = ", ".join(f"{written} {millions(value)} million" for written, value in whole)
            words = (
                f"{stated} for {stretch.first_day.isoformat()} to {stretch.last_day.isoformat()}"
            )
            found.setdefault(lines, (words, []))[1].append(each.day)
    return [
        Doubt(
            f"two:{'+'.join(lines)}",
            f"For the periods that end on {listed(sorted(set(days)))} one report states "
            f"{' and '.join(lines)}, and the answer adds them up: {words}. Two lines are "
            "together the figure only where they are two parts of the company's interest "
            "expense, such as a lending arm's and the rest's. Where one states the other again "
            "or holds it, name one of them for those periods. Where they are two parts, say so "
            "under this key.",
        )
        for lines, (words, days) in sorted(found.items())
    ]


def _named(lines: Sequence[FlowLine], answer: Answer) -> list[FlowLine]:
    """Return the lines an answer names, of the company or of a part of it, in a fixed order."""
    by_key = {(line.key, line.part_key): line for line in lines}
    named = sorted(
        {_key_of(term.tag, term.breakdown) for row in answer.rows for term in row.terms},
        key=lambda key: (key[0], key[1] or ""),
    )
    return [by_key[key] for key in named if key in by_key]


def named_what_is_never_the_figure(lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Refuse a named line that is called an income, or is a line of other income and expenses.

    Interest income is never taken off the figure, with whatever sign, and
    the line a statement prints for its other income and expenses holds
    more than interest (ADR 0076).

    Args:
        lines: Every line the agent is shown in a list.
        answer: The answer.
    """
    return [
        Doubt(
            f"never:{line.written}",
            f"The answer names {line.label} ({line.written}), which is called an income or is "
            "the statement's line of other income and expenses. Interest income is never taken "
            "off, and such a line is never interest expense. Take it out. Where the income "
            "statement prints no interest expense of its own, name the line a note states for "
            "it; where no report states it, say 'not_stated'.",
            refused=True,
        )
        for line in _named(lines, answer)
        if is_never_the_figure(line)
    ]


def named_with_something_else(lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Ask about a named line that joins interest with something else, or is not named as one.

    Args:
        lines: Every line the agent is shown in a list.
        answer: The answer.
    """
    doubts: list[Doubt] = []
    for line in _named(lines, answer):
        if is_never_the_figure(line):
            continue
        if not can_be_interest_expense(line):
            doubts.append(
                Doubt(
                    f"other:{line.written}",
                    f"The answer names {line.label} ({line.written}), whose name is not that of "
                    "an interest expense. Say what it is and why it is the interest the company "
                    "is charged on what it borrowed, or take it out.",
                )
            )
        elif joins_something_else(printed_name(line)):
            doubts.append(
                Doubt(
                    f"other:{line.written}",
                    f"The answer names {line.label} ({line.written}), whose name joins interest "
                    "with something else. Such a line is the figure only where the income "
                    "statement prints no other line for its interest, no note states the "
                    "interest expense apart, and the line is a cost of borrowing in the main: "
                    "then say so under this key, and it is read whole. Otherwise take it out.",
                )
            )
    return doubts


def _signs_to_pretax(filings: CompanyFilings) -> dict[str, set[int]]:
    """Return the sign each line has in the income before tax, by every report's own sums.

    The income before tax of a report is the line its own sum takes the
    income tax from (``tax_sums.taxed_sums``).
    """
    found: dict[str, set[int]] = {}
    for report in filings.reports:
        for taxed in taxed_sums(report):
            for pretax in taxed.before:
                for key, sign in signs_under(report, pretax).items():
                    found.setdefault(key, set()).add(sign)
    return found


def _by_its_tag(tag: str) -> int | None:
    """Return the sign a standard tag of interest is named with; None for another tag."""
    if states_an_expense(tag):
        return 1
    return -1 if states_income_less_expense(tag) else None


def sign_not_the_sums(filings: CompanyFilings, answer: Answer) -> list[Doubt]:
    """Refuse a line named with another sign than makes it an expense above zero.

    The report's own sums say what a line does to the income before tax: an
    expense is taken away there, so it is added here; a line the report
    adds to its profit states an expense below zero, and is taken with a
    minus. Where no sum says so, as for a line of a note, a standard tag's
    name does; reports that disagree say nothing.

    Args:
        filings: The company and its reports.
        answer: The answer.
    """
    in_sums = _signs_to_pretax(filings)
    doubts: dict[str, Doubt] = {}
    for row in answer.rows:
        for term in row.terms:
            signs = in_sums.get(tag_key(term.tag), set())
            right = -next(iter(signs)) if len(signs) == 1 else _by_its_tag(term.tag)
            if right is None or right == term.weight:
                continue
            does = "takes away from" if right > 0 else "adds to"
            doubts[term.tag] = Doubt(
                f"sign:{term.tag}",
                f"The company {does} its income before tax what it states under {term.tag}: "
                f"an interest expense stands {'above' if right > 0 else 'below'} zero there. "
                f"Its sign has to be '{'+' if right > 0 else '-'}'.",
                refused=True,
            )
    return list(doubts.values())


def _first_days(calendar: Calendar) -> dict[tuple[date, bool], date]:
    """Return the first day of every wanted period, by its last day and whether it is a year.

    A quarter begins the day after the one before it ends, and a year's
    first quarter on the year's first day.
    """
    found: dict[tuple[date, bool], date] = {}
    for year in calendar.every_year:
        if year.last_day is not None:
            found[(year.last_day, True)] = year.first_day
        first = year.first_day
        for day in calendar.quarters:
            if day < year.first_day or (year.last_day is not None and day > year.last_day):
                continue
            found[(day, False)] = first
            first = day + timedelta(days=1)
    return found


def _owed_in(borrowings: Sequence[Line], first_day: date, last_day: date) -> Line | None:
    """Return a line of borrowed money a balance sheet shows above zero in a period; None for none.

    The balance sheet the period opens on counts, as every one inside it
    does: Monster Beverage took a loan in 2024 and paid it back in 2025,
    and its balance sheet at the end of 2025 shows none.
    """
    for line in borrowings:
        for at, stated in line.by_day.items():
            if first_day - NEAR < at < last_day + NEAR and stated.value > 0:
                return line
    return None


def none_unproven(
    filings: CompanyFilings, lines: Sequence[FlowLine], calendar: Calendar, read: PeriodsRead
) -> list[Doubt]:
    """Look at the periods an answer gives no interest expense: refuse or ask, never trust.

    A zero passes the gate that reads the figure. So 'none' is refused
    where a report states an interest expense for the period, and where a
    balance sheet shows borrowed money in it, on the day it opens or on any
    day inside it: a company that owes and prints no interest has no
    amount, which is 'not_stated'. Of the rest the agent says where the
    reports show that nothing was owed.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods, which say when each begins.
        read: The figure for every wanted period, as the answer gives it.
    """
    without = [(each, years) for each, years in _periods(read) if each.state is DayState.NONE]
    if not without:
        return []
    states = [line for line in lines if is_interest_expense_alone(line)]
    borrowings = [
        line
        for line in census(filings)
        if line.on_sheet and not line.asset_or_equity and speaks_of_borrowing(line.text)
    ]
    first_days = _first_days(calendar)
    stated: dict[str, list[date]] = {}
    owed: dict[str, list[date]] = {}
    unproven: list[date] = []
    for each, years in without:
        line = next((line for line in states if _stated(line, each.day, years)), None)
        first_day = first_days.get((each.day, years), each.day)
        owes = None if line is not None else _owed_in(borrowings, first_day, each.day)
        if line is not None:
            stated.setdefault(f"{line.label} ({line.written})", []).append(each.day)
        elif owes is not None:
            owed.setdefault(f"{owes.label} ({owes.tag})", []).append(each.day)
        else:
            unproven.append(each.day)
    doubts = [
        Doubt(
            "interest:none",
            f"For the periods that end on {listed(sorted(set(days)))} the answer says 'none', "
            f"and a report states an interest expense for them: {line}. Name it for them.",
            refused=True,
        )
        for line, days in sorted(stated.items())
    ]
    doubts.extend(
        Doubt(
            "interest:owes",
            f"For the periods that end on {listed(sorted(set(days)))} the answer says 'none', "
            f"and a balance sheet shows borrowed money in them, on the day they open or "
            f"later: {line}. A company that owes money is charged interest: name the line a "
            "report states for it, or quote it from a page. Where no report states it, let no "
            "line hold for those periods and name each in 'not_stated': the figure then has no "
            "amount there, and is never zero.",
            refused=True,
        )
        for line, days in sorted(owed.items())
    )
    if unproven:
        doubts.append(
            Doubt(
                "zero",
                f"For the periods that end on {listed(sorted(set(unproven)))} the answer says "
                "'none': no interest expense, because the company owed no borrowed money. Say "
                "where its reports show that it owed none.",
            )
        )
    return doubts


def interest_expense_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on the figure, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    return [
        *none_unproven(filings, lines, calendar, read),
        *sign_not_the_sums(filings, answer),
        *named_what_is_never_the_figure(lines, answer),
        *read_from_a_note_instead(lines, read, answer),
        *second_line_left_out(filings, lines, read, answer),
        *two_lines_added(named_alone(read, answer)),
        *named_with_something_else(lines, answer),
    ]
