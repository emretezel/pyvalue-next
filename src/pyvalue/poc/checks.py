"""The check: what is wrong with a company's figures, for what the screen reads (ADR 0068).

One function, ``check``, used three times: for the starting state, as the
agent's way of trying a row, and to decide whether a row is kept. So the
agent is judged by the code that found the problem, never by a looser one.

Four kinds of problem say that a figure is wrong or cannot be read:

- ``absent``: a gate reads the figure for a fiscal year, and it has no
  amount. No finding of the statements load says this, and it is the most
  common defect: of 497 companies with ten years, 246 have every input.
  It is raised too for a line EBIT is worked out from, where a gate reads
  operating profit and neither the operating line nor EBIT has an amount:
  Chevron prints no operating line, and its interest income only in a
  footnote, for one segment (ADR 0081).
- ``no_trailing_twelve_months``: a gate reads the figure for the trailing
  twelve months, or on the newest balance sheet, and it cannot be formed.
- ``impossible``: an amount that cannot be true, such as a negative cost.
- ``does_not_add_up``: the figures of a period contradict each other.

Six kinds are doubts: the figure is there and may be right, and a reader
has to look. They were added when runs on the trial's companies showed
figures that were there, plausible and wrong:

- ``far_off``: a year far from both its neighbours, which are close to each
  other: a unit typed wrong, or one year read from another line.
- ``comes_and_goes``: a figure no gate reads directly, with an amount in
  some of the ten years and none in others. A company that gives a line a
  new tag leaves such a hole, and a sum that reads the line goes on without
  it: Adobe's debt fell to its short-term part alone from 2022.
- ``off_statement``: the amount rests on a line the figure's own statement
  does not show. Microsoft's depreciation and amortisation came from two
  amounts of a note, where the cash-flow statement prints its own line.
- ``line_left_out``: the amount leaves out a line that a report states only
  by a breakdown, for each business or product and not for the company. The
  plain load reads amounts for the whole company, so to it such a line
  looks like one the report does not have: Caterpillar's short-term debt
  was its short-term borrowings alone, without the long-term debt due
  within a year, which its balance sheet prints by business (ADR 0072). It
  is raised only where the report's own arithmetic says so (ADR 0073): a
  sum of the figure's statement adds the line and a line that was read,
  does not hold without the line, and holds with the line's parts added.
  That the sum names the line is not enough: in a combined report of a
  parent and its subsidiaries the list of sums names a subsidiary's lines
  too, and the parent's total holds without them. A row that reads the line
  ends the doubt, and so does "right as loaded"; a row that reads other tags
  and leaves the line out does not.

- ``negative_quarter``: a quarter that the company's own years to date
  make negative, of a figure that cannot be: the year is below its first
  nine months. No such quarter is stored, and the screen reads no quarter
  by itself, so the doubt is about the two amounts the quarter lies
  between: two lines that are not the same line give it, and so does a
  company that states a year's amount again on another basis. Until
  ADR 0099 it was an amount that is ``impossible``, which no answer could
  settle where both reports print what the tags say.
- ``small_cost``: a gross profit made with a cost that is a small part of
  what the company spends to operate, where no line states the gross profit
  (ADR 0103). A company that lists its costs one by one has such a figure
  when one or two of the lines were read as its cost of revenue: FedEx's
  purchased transportation is 27 hundredths of its operating costs, and gave
  a gross margin of 75% beside an operating margin of 6%. A software company
  has one rightly, with its research and selling costs below a cost of
  revenue it prints. Only reading the statement tells the two apart. The
  margin is too high where the figure is wrong, and a gate asks for a high
  margin, so this is the doubt that keeps a wrong company off the shortlist.

A row of the agent settles a problem without an amount changing, where the
row says so: "not printed" settles an absent figure, "right as loaded"
settles a doubt, and "quarters missing" settles twelve months that no
report's quarters make up (``overrides``, ADR 0092). A figure that is wrong
is settled only by its amount.

A problem is *asked* when it is about what the screen reads: one of the ten
newest fiscal years, or the newest four quarters. The agent is given those.
A problem only in an older quarter is counted and not asked (ADR 0068).

What the check cannot see is said in ADR 0068: a figure that is there,
plausible, on its statement and wrong passes. The trial measures that with
an answer key.

Author: Emre Tezel
"""

from collections.abc import Callable, Collection, Iterator, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from functools import partial

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Amount, Loaded, Source
from pyvalue.poc.mapping import PlainMapping, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind, says
from pyvalue.poc.screen import TEN_YEARS, Need, needs, read_trailing, years_read
from pyvalue.sources.sec import StatementKind
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.checks import (
    ProfitSum,
    gross_profit_mismatch,
    is_absurd,
    is_impossible,
    profit_sum,
    sum_tolerance,
)
from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, Figure
from pyvalue.statements.load.report_view import STATEMENT_OF, rounding
from pyvalue.statements.load.years import Year
from pyvalue.statements.rules import EBIT_INPUTS

# A year is far off when it is this many times larger or smaller than both
# its neighbours...
FAR_FACTOR: int = 5
# ...while the neighbours are within this factor of each other: a spike that
# comes and goes, not a step the business took.
NEAR_FACTOR: int = 3
# The smallest neighbour the comparison is made with. Small figures of a
# young business jump for real.
FAR_FLOOR: int = 1_000_000

# The figures that measure the size of a business and do not jump for one
# year and come back. A profit, a tax charge, cash or debt can do so for
# real: a write-down, a tax reform, money raised for a purchase.
STEADY: frozenset[Figure] = frozenset(
    {
        Figure.REVENUE,
        Figure.COST_OF_REVENUE,
        Figure.GROSS_PROFIT,
        Figure.OPERATING_CASH_FLOW,
        Figure.DEPRECIATION_AMORTIZATION,
        Figure.CAPITAL_EXPENDITURE,
        Figure.TOTAL_ASSETS,
        Figure.CURRENT_ASSETS,
        Figure.CURRENT_LIABILITIES,
        Figure.LIABILITIES_AND_EQUITY,
    }
)

# A figure comes and goes when it has an amount in at least this many of the
# ten newest fiscal years, and none in another. With fewer, the line is one
# the company prints now and then, and nothing is to be found.
GAP_AT_LEAST: int = 3

# The statements, in words.
_STATEMENT_WORDS: dict[StatementKind, str] = {
    StatementKind.INCOME: "income statement",
    StatementKind.CASH_FLOW: "cash-flow statement",
    StatementKind.BALANCE_SHEET: "balance sheet",
}

# A gross profit is doubted where the cost it is made with is under this many
# hundredths of the company's operating costs (ADR 0103). The limit has to
# catch a carrier whose one or two lines were read as its cost of revenue:
# FedEx's purchased transportation is 27 hundredths of what it spends to
# operate, XPO's three lines are 25. It also catches a software company, whose
# printed cost of revenue is as small beside its research and selling costs;
# the agent tells the two apart on the statement.
SMALL_COST_HUNDREDTHS: int = 30

# How far pretax income less income tax may be from net income and still
# hold: a two-hundredth of pretax income. The amounts are rounded, and small
# lines stand between the two profits.
_PROFIT_TOLERANCE: int = 200


class ProblemKind(StrEnum):
    """What a problem is."""

    ABSENT = "absent"
    NO_TRAILING = "no_trailing_twelve_months"
    IMPOSSIBLE = "impossible"
    DOES_NOT_ADD_UP = "does_not_add_up"
    FAR_OFF = "far_off"
    COMES_AND_GOES = "comes_and_goes"
    OFF_STATEMENT = "off_statement"
    LINE_LEFT_OUT = "line_left_out"
    NEGATIVE_QUARTER = "negative_quarter"
    SMALL_COST = "small_cost"


@dataclass(frozen=True, slots=True)
class Problem:
    """One thing wrong with a company's figures.

    Attributes:
        figure: The figure it is about.
        kind: What it is.
        first_day: The first day of the period; None for a day of the
            balance sheet, and for the trailing twelve months.
        last_day: The last day of the period, or the day.
        amount: The amount it is about, where there is one.
        detail: What else a reader needs, in words.
        asked: Whether it is about what the screen reads, and so put to the
            agent.
    """

    figure: Figure
    kind: ProblemKind
    first_day: date | None
    last_day: date
    amount: int | None
    detail: str
    asked: bool

    @property
    def key(self) -> tuple[Figure, ProblemKind, date | None, date]:
        """What makes two problems the same one: the figure, the kind and the period.

        A row can change a problem's amount without mending it: the problem
        is then still there.
        """
        return self.figure, self.kind, self.first_day, self.last_day

    @property
    def place(self) -> tuple[str, date, date, str]:
        """Where the problem stands in a list: by figure, then by period, then by kind.

        A day of the balance sheet has no first day, so the last day comes
        first and the first day counts as the earliest there is.
        """
        return self.figure.value, self.last_day, self.first_day or date.min, self.kind.value


def is_far_off(before: int | None, value: int | None, after: int | None) -> bool:
    """Say whether a year's amount is far from both its neighbours, which are close.

    All three are positive: a figure that changes sign is not judged here.

    Args:
        before: The amount of the year before, or None.
        value: The amount of the year.
        after: The amount of the year after, or None.
    """
    if before is None or value is None or after is None:
        return False
    low, high = min(before, after), max(before, after)
    if low < FAR_FLOOR or value <= 0 or high > low * NEAR_FACTOR:
        return False
    return value >= high * FAR_FACTOR or value * FAR_FACTOR <= low


def is_small_cost(revenue: int, gross: int, operating: int) -> bool:
    """Say whether a gross profit is made with a small part of the operating costs (ADR 0103).

    The cost is revenue less gross profit, and the operating costs are
    revenue less operating profit: everything the company spends above its
    operating line. Nothing is said where revenue or the operating costs are
    not above zero, or the cost is negative: other checks judge those.

    Args:
        revenue: Revenue of the period.
        gross: Gross profit of the period.
        operating: Operating profit of the period.
    """
    cost = revenue - gross
    costs = revenue - operating
    if revenue <= 0 or costs <= 0 or cost < 0:
        return False
    return cost * 100 < costs * SMALL_COST_HUNDREDTHS


def _names(need: Need) -> str:
    """The figures that serve as an input, in words."""
    return " nor ".join(figure.value for figure in need.any_of)


def _waived(need: Need, last_day: date, rows: Sequence[AgentRow]) -> bool:
    """Say whether the agent has answered that the company prints no such line.

    The answer is a row "not printed" for the input's first figure, the one
    its case is about. It is not a problem any more: it is a decision, kept
    in the file and listed for reading.
    """
    return says(rows, need.any_of[0], last_day, RowKind.NOT_PRINTED)


def _no_twelve_months(figure: Figure, newest: date, rows: Sequence[AgentRow]) -> bool:
    """Say whether the agent has settled that a figure's newest twelve months cannot be formed.

    Two answers settle it. "Not printed" says the company prints no such
    line in the newest period. "Quarters missing" says a quarter of the
    twelve months is given by no report, though the line is printed
    elsewhere: once a year, or in the newest quarter and not in the one
    before (ADR 0092). Either way nothing is left to ask, and what the gate
    reads in the twelve months' place is the scorecard's to say.
    """
    return says(rows, figure, newest, RowKind.NOT_PRINTED, RowKind.QUARTERS_MISSING)


def _first(loaded: Loaded, need: Need, year: Year) -> Amount | None:
    """An input's amount for a fiscal year: that of the first of its figures that has one."""
    for figure in need.any_of:
        amount = loaded.in_year(figure, year)
        if amount is not None:
            return amount
    return None


def _absent(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The inputs a gate reads that have no amount: by fiscal year, and for the newest period."""
    found: list[Problem] = []
    closed = loaded.closed
    for need in needs():
        subject = need.any_of[0]
        for year in closed[len(closed) - min(years_read(need), len(closed)) :]:
            assert year.last_day is not None
            if _first(loaded, need, year) is None and not _waived(need, year.last_day, rows):
                first_day = None if need.is_balance else year.first_day
                found.append(
                    Problem(
                        subject,
                        ProblemKind.ABSENT,
                        first_day,
                        year.last_day,
                        None,
                        f"no {need.name} for the fiscal year: neither {_names(need)}"
                        if len(need.any_of) > 1
                        else f"no {need.name} for the fiscal year",
                        True,
                    )
                )
        newest = loaded.balance_day if need.is_balance else loaded.as_of
        if not read_trailing(need) or newest is None or _no_twelve_months(subject, newest, rows):
            continue
        if all(loaded.trailing(figure) is None for figure in need.any_of):
            words = (
                "on the newest balance sheet"
                if need.is_balance
                else "for the trailing twelve months"
            )
            found.append(
                Problem(
                    subject,
                    ProblemKind.NO_TRAILING,
                    None,
                    newest,
                    None,
                    f"no {need.name} {words}",
                    True,
                )
            )
    return found


def _ebit_line_absent(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The lines EBIT lacks, where an input it reads for has no amount at all (ADR 0081).

    Operating profit is the operating line a company prints or EBIT, which is
    worked out, not read, so the check of what a gate reads never asks for a
    line EBIT lacks. Where neither reading has an amount, each line of EBIT
    with none is raised, whether or not the operating line is answered yet:
    otherwise the answer "not printed" would make these problems new, and be
    refused for it. A line the agent has answered is not printed is not,
    and for the newest twelve months neither is one whose quarters it has
    answered are missing (ADR 0092).
    """
    found: list[Problem] = []
    closed = loaded.closed
    newest = loaded.as_of
    for need in needs():
        if Figure.EBIT not in need.any_of:
            continue
        # Each period the input is read for and has no amount, with the
        # amount of a figure for that period.
        periods: list[tuple[date | None, date, ProblemKind, Callable[[Figure], Amount | None]]] = []
        for year in closed[len(closed) - min(years_read(need), len(closed)) :]:
            assert year.last_day is not None
            if _first(loaded, need, year) is None:
                periods.append(
                    (
                        year.first_day,
                        year.last_day,
                        ProblemKind.ABSENT,
                        partial(_in_year, loaded, year),
                    )
                )
        if (
            read_trailing(need)
            and newest is not None
            and all(loaded.trailing(figure) is None for figure in need.any_of)
        ):
            periods.append((None, newest, ProblemKind.NO_TRAILING, loaded.trailing))
        for first_day, last_day, kind, amount_of in periods:
            words = "fiscal year" if kind is ProblemKind.ABSENT else "trailing twelve months"
            for line in EBIT_INPUTS:
                settled = (
                    _no_twelve_months(line, last_day, rows)
                    if kind is ProblemKind.NO_TRAILING
                    else says(rows, line, last_day, RowKind.NOT_PRINTED)
                )
                if amount_of(line) is None and not settled:
                    found.append(
                        Problem(
                            line,
                            kind,
                            first_day,
                            last_day,
                            None,
                            f"no {line.value.replace('_', ' ')} for the {words}: operating "
                            "profit is EBIT where no operating line is printed, and EBIT needs it",
                            True,
                        )
                    )
    return found


def _in_year(loaded: Loaded, year: Year, figure: Figure) -> Amount | None:
    """A figure's amount for a fiscal year, with the year first, for ``partial``."""
    return loaded.in_year(figure, year)


def _is_read(loaded: Loaded, first_day: date | None, last_day: date) -> bool:
    """Say whether the screen reads a period: a newest year, or inside the newest four quarters."""
    recent = loaded.closed[-TEN_YEARS:]
    if first_day is None:
        return last_day == loaded.balance_day or any(year.last_day == last_day for year in recent)
    if any(year.first_day == first_day and year.last_day == last_day for year in recent):
        return True
    trailing_from = loaded.trailing_first_day()
    return trailing_from is not None and last_day >= trailing_from


def _impossible(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The amounts that cannot be true, and the quarters two years to date make negative.

    A negative amount a report states for a figure that cannot be negative,
    and a stored amount that is absurd, are impossible. A quarter that is
    negative as the difference of two years to date is a doubt, which "right
    as loaded" settles: both amounts can be what the company printed
    (ADR 0099).
    """
    found: list[Problem] = []
    for negative in loaded.negatives:
        if negative.stated:
            kind, detail = ProblemKind.IMPOSSIBLE, "a report states a negative amount"
        elif says(rows, negative.figure, negative.last_day, RowKind.AS_LOADED):
            continue
        else:
            kind = ProblemKind.NEGATIVE_QUARTER
            detail = "the difference of two years to date is negative"
        found.append(
            Problem(
                negative.figure,
                kind,
                negative.first_day,
                negative.last_day,
                negative.value,
                detail,
                _is_read(loaded, negative.first_day, negative.last_day),
            )
        )
    for figure, figure_rows in loaded.rows.items():
        for row in figure_rows:
            if is_absurd(row.value) or is_impossible(figure, row.value):
                detail = (
                    "too large to be a figure" if is_absurd(row.value) else "cannot be negative"
                )
                found.append(
                    Problem(
                        figure,
                        ProblemKind.IMPOSSIBLE,
                        row.first_day,
                        row.last_day,
                        row.value,
                        detail,
                        _is_read(loaded, row.first_day, row.last_day),
                    )
                )
    return found


def _does_not_add_up(loaded: Loaded) -> list[Problem]:
    """The figures of a fiscal year, or of the newest balance sheet, that contradict each other."""
    found: list[Problem] = []

    def differs(
        figure: Figure, first_day: date | None, last_day: date, amount: int, why: str
    ) -> None:
        found.append(
            Problem(figure, ProblemKind.DOES_NOT_ADD_UP, first_day, last_day, amount, why, True)
        )

    for year in loaded.closed[-TEN_YEARS:]:
        assert year.last_day is not None
        revenue = loaded.in_year(Figure.REVENUE, year)
        cost = loaded.in_year(Figure.COST_OF_REVENUE, year)
        gross = loaded.in_year(Figure.GROSS_PROFIT, year)
        # A gross profit worked out from the two agrees with them by its
        # making; only a printed one can contradict them.
        if (
            revenue is not None
            and cost is not None
            and gross is not None
            and not gross.worked_out
            and gross_profit_mismatch(revenue.value, cost.value, gross.value)
        ):
            differs(
                Figure.GROSS_PROFIT,
                year.first_day,
                year.last_day,
                gross.value,
                f"revenue {revenue.value} less cost of revenue {cost.value} is "
                f"{revenue.value - cost.value}",
            )

        pretax = loaded.in_year(Figure.PRETAX_INCOME, year)
        tax = loaded.in_year(Figure.INCOME_TAX, year)
        net = loaded.in_year(Figure.NET_INCOME, year)
        if pretax is not None and tax is not None and net is not None:
            tolerance = max(abs(pretax.value) // _PROFIT_TOLERANCE, 1)
            turned = {
                ProfitSum.PRETAX_TURNED: Figure.PRETAX_INCOME,
                ProfitSum.TAX_TURNED: Figure.INCOME_TAX,
                ProfitSum.NET_TURNED: Figure.NET_INCOME,
            }.get(profit_sum(pretax.value, tax.value, net.value, tolerance) or ProfitSum.AS_TYPED)
            # A sum that holds in no way is no finding: a discontinued
            # business stands between the two profits (ADR 0059).
            if turned is not None:
                amount = loaded.in_year(turned, year)
                assert amount is not None
                differs(
                    turned,
                    year.first_day,
                    year.last_day,
                    amount.value,
                    f"pretax income {pretax.value} less income tax {tax.value} gives net income "
                    f"{net.value} only with the sign of {turned.value} turned",
                )

    days = [year.last_day for year in loaded.closed[-TEN_YEARS:] if year.last_day is not None]
    if loaded.balance_day is not None and loaded.balance_day not in days:
        days.append(loaded.balance_day)
    for day in days:
        assets = loaded.on_day(Figure.TOTAL_ASSETS, day)
        both_sides = loaded.on_day(Figure.LIABILITIES_AND_EQUITY, day)
        current = loaded.on_day(Figure.CURRENT_ASSETS, day)
        cash = loaded.on_day(Figure.CASH, day)
        if assets is not None and both_sides is not None and assets.value != both_sides.value:
            differs(
                Figure.TOTAL_ASSETS,
                None,
                day,
                assets.value,
                f"liabilities and equity are {both_sides.value}",
            )
        if assets is not None and current is not None and current.value > assets.value:
            differs(
                Figure.CURRENT_ASSETS, None, day, current.value, f"total assets are {assets.value}"
            )
        if cash is not None and current is not None and cash.value > current.value:
            differs(Figure.CASH, None, day, cash.value, f"current assets are {current.value}")
    return found


def _far_off(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The years of a steady figure far from both their neighbours."""
    found: list[Problem] = []
    closed = loaded.closed
    first_read = max(len(closed) - TEN_YEARS, 0)
    for figure in sorted(STEADY & set(loaded.rows)):
        amounts = [loaded.in_year(figure, year) for year in closed]
        for index in range(max(first_read, 1), len(closed) - 1):
            before, value, after = amounts[index - 1], amounts[index], amounts[index + 1]
            if before is None or value is None or after is None:
                continue
            if len({before.currency, value.currency, after.currency}) != 1:
                continue
            year = closed[index]
            assert year.last_day is not None
            if says(rows, figure, year.last_day, RowKind.AS_LOADED):
                continue
            if is_far_off(before.value, value.value, after.value):
                found.append(
                    Problem(
                        figure,
                        ProblemKind.FAR_OFF,
                        None if figure in BALANCE_SHEET_FIGURES else year.first_day,
                        year.last_day,
                        value.value,
                        f"the year before {before.value}, the year after {after.value}",
                        True,
                    )
                )
    return found


def _comes_and_goes(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The figures no gate reads directly that have an amount in some years and none in others.

    A figure a gate reads is left to ``absent``, which says the same of it
    for every year the gate reads. A figure that is only ever worked out
    follows its inputs, and is not judged by itself.
    """
    found: list[Problem] = []
    # A last resort is read by a gate too (ADR 0076): whether it is there
    # shows in the gate, where a company prints nothing better.
    read_by_a_gate = {figure for need in needs() for figure in need.served_by}
    years = loaded.closed[-TEN_YEARS:]
    for figure in sorted(set(loaded.rows) - read_by_a_gate):
        amounts = [loaded.in_year(figure, year) for year in years]
        there = [amount for amount in amounts if amount is not None]
        if len(there) < GAP_AT_LEAST or all(amount.worked_out for amount in there):
            continue
        for year, amount in zip(years, amounts, strict=True):
            assert year.last_day is not None
            if amount is not None:
                continue
            if says(rows, figure, year.last_day, RowKind.NOT_PRINTED, RowKind.AS_LOADED):
                continue
            found.append(
                Problem(
                    figure,
                    ProblemKind.COMES_AND_GOES,
                    None if figure in BALANCE_SHEET_FIGURES else year.first_day,
                    year.last_day,
                    None,
                    f"an amount in {len(there)} of the {len(years)} newest fiscal years, "
                    "and none in this one",
                    True,
                )
            )
    return found


def _line(source: Source) -> str:
    """What line an amount's source is: its tag, with the part it is read for, or a page's line.

    A company's own tag is one line whatever prefix a report gives it
    (``tag_key``).
    """
    if source.fact is None:
        return source.written
    key = tag_key(source.fact.tag)
    return key if source.fact.breakdown is None else f"{key}[{source.fact.breakdown}]"


def _is_one_line(loaded: Loaded, amount: Amount) -> bool:
    """Say whether an amount is a line the company prints, and is not made from several.

    Each of its rows then rests on one line: a quarter cut out of two years
    to date rests on two facts of the same line. A gross profit worked out
    as revenue less cost rests on two lines or more, and so does one a row
    of the agent builds.
    """
    return all(len({_line(loaded.sources[fact]) for fact in row.facts}) == 1 for row in amount.rows)


def _small_cost(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The gross profits made with a small part of the company's operating costs (ADR 0103).

    Judged for every period the gross-margin gates read: the ten newest
    fiscal years, and the trailing twelve months where the newest report is
    a quarterly one. Operating profit is the input the gates read in gross
    profit's place (ADR 0083): the operating line, or EBIT.

    A gross profit the company prints is its own, and is not doubted. "Right
    as loaded" settles the doubt for the periods the row holds for.

    Nothing is raised where the agent has answered "not printed" for gross
    profit in a period the gates read: they then read the operating margin
    for every period (ADR 0100), or stay open for a period with neither an
    amount nor the answer, and a gross profit of another year is read by
    nothing.
    """
    need = next(each for each in needs() if Figure.GROSS_PROFIT in each.any_of)
    stand_in = need.in_place_where_not_printed
    assert stand_in is not None
    periods: list[tuple[date | None, date, Callable[[Figure], Amount | None]]] = []
    for year in loaded.closed[-TEN_YEARS:]:
        assert year.last_day is not None
        periods.append((year.first_day, year.last_day, partial(_in_year, loaded, year)))
    newest = loaded.as_of
    # The newest period is the last fiscal year where the newest report is
    # the yearly one: it is then judged once.
    if newest is not None and all(last_day != newest for _, last_day, _ in periods):
        periods.append((None, newest, loaded.trailing))
    if any(
        says(rows, Figure.GROSS_PROFIT, last_day, RowKind.NOT_PRINTED) for _, last_day, _ in periods
    ):
        return []
    found: list[Problem] = []
    for first_day, last_day, amount_of in periods:
        revenue = amount_of(Figure.REVENUE)
        gross = amount_of(Figure.GROSS_PROFIT)
        operating = next(
            (amount for figure in stand_in.any_of if (amount := amount_of(figure)) is not None),
            None,
        )
        if revenue is None or gross is None or operating is None:
            continue
        if len({revenue.currency, gross.currency, operating.currency}) != 1:
            continue
        if _is_one_line(loaded, gross) or not is_small_cost(
            revenue.value, gross.value, operating.value
        ):
            continue
        if says(rows, Figure.GROSS_PROFIT, last_day, RowKind.AS_LOADED):
            continue
        cost = revenue.value - gross.value
        costs = revenue.value - operating.value
        found.append(
            Problem(
                Figure.GROSS_PROFIT,
                ProblemKind.SMALL_COST,
                first_day,
                last_day,
                gross.value,
                f"made with a cost of {cost}, which is {cost * 100 // costs}% of the operating "
                f"costs of {costs}: no line states the gross profit",
                True,
            )
        )
    return found


def _stated_amounts(loaded: Loaded) -> Iterator[tuple[Figure, date | None, date, Amount]]:
    """Give the amounts the screen reads that tags state, each with its figure and its period.

    Every figure's amount for each of the ten newest fiscal years and for
    the newest period. An amount a rule worked out is not given: it follows
    its inputs, and is judged through them.
    """
    for figure in sorted(loaded.rows):
        is_balance = figure in BALANCE_SHEET_FIGURES
        days: set[date] = set()
        for year in loaded.closed[-TEN_YEARS:]:
            assert year.last_day is not None
            amount = loaded.in_year(figure, year)
            if amount is not None and not amount.worked_out:
                yield figure, None if is_balance else year.first_day, year.last_day, amount
                days.add(year.last_day)
        newest = loaded.trailing(figure)
        if newest is not None and not newest.worked_out:
            last_day = newest.rows[-1].last_day
            # The newest period is the last fiscal year where the newest
            # report is the yearly one: it is then judged once.
            if last_day not in days:
                yield figure, None, last_day, newest


def _off_statement(
    filings: CompanyFilings, loaded: Loaded, rows: Sequence[AgentRow]
) -> list[Problem]:
    """The amounts that rest on a line the figure's own statement does not show.

    Judged for the ten newest fiscal years and the newest period, on the
    figures a tag states. A line counts as shown when the statement shows it
    in any report of the company. A row of the agent for the figure and the
    period means the agent has looked, and the doubt is not raised again.
    """
    found: list[Problem] = []
    # The lines each statement shows in any report of the company. One report
    # in which a statement was not told apart from another, as happens with a
    # statement of comprehensive income, then raises no doubt about a line
    # every other report shows.
    shown: dict[StatementKind, set[str]] = {}
    for report in filings.reports:
        for kind, lines in report.view.lines.items():
            shown.setdefault(kind, set()).update(lines)

    def outside(figure: Figure, amount: Amount) -> list[str]:
        lines = shown.get(STATEMENT_OF[figure], set())
        tags: dict[str, None] = {}
        for row in amount.rows:
            for source in (loaded.sources[fact] for fact in row.facts):
                # A number the agent read from a page is on no tagged line:
                # where it was read is in the answer, and no doubt of this
                # kind is raised about it (ADR 0070).
                if source.fact is not None and lines and source.fact.tag not in lines:
                    tags[source.fact.tag] = None
        return list(tags)

    def doubt(figure: Figure, first_day: date | None, last_day: date, amount: Amount) -> None:
        tags = outside(figure, amount)
        if not tags or any(row.figure is figure and row.covers(last_day) for row in rows):
            return
        found.append(
            Problem(
                figure,
                ProblemKind.OFF_STATEMENT,
                first_day,
                last_day,
                amount.value,
                f"read from {', '.join(tags)}, which the {_STATEMENT_WORDS[STATEMENT_OF[figure]]} "
                "does not show",
                True,
            )
        )

    for figure, first_day, last_day, amount in _stated_amounts(loaded):
        doubt(figure, first_day, last_day, amount)
    return found


def _sum_lacks(
    report: Report,
    figure: Figure,
    tag: str,
    read: Collection[str],
    first_day: date | None,
    last_day: date,
) -> bool:
    """Say whether a report's own sum holds only with a line it states by a breakdown (ADR 0073).

    The sums are those of the figure's own statement that add the line and a
    line that was read, with the same sign. Such a sum says what the line's
    amount for the company has to be: the total less its other lines. The
    line is left out where that is not nothing, and is what the line's parts
    add up to on one breakdown.

    A sum whose total, or another line, has no amount for the whole company
    cannot be worked out, and says nothing. A sum that holds without the
    line says that the parts are no line of this company: a subsidiary's own
    line in a combined report, or parts of zero. Every amount is rounded, so
    a sum holds within the rounding of its amounts, as the statements load
    judges it (ADR 0058).

    Args:
        report: The report.
        figure: The figure, whose statement the sums are of.
        tag: The line, as the report writes it: stated for parts of the
            company and not for the company.
        read: The tags the figure's amount was read from in this report.
        first_day: The first day of the period; None for a day.
        last_day: The last day of the period, or the day.
    """
    view = report.view
    currency = view.currency or ""
    # The line's parts, each breakdown by itself: a line split by business
    # and again by region is the same money twice. A part stated for two
    # breakdowns at once is a part of a part, and is not counted.
    key = tag_key(tag)
    by_breakdown: dict[str, list[Fact]] = {}
    for (each, _, first, last), part in report.parts.items():
        if each != key or (first, last) != (first_day, last_day):
            continue
        if part.breakdown is not None and "|" not in part.breakdown:
            by_breakdown.setdefault(part.breakdown.partition("=")[0], []).append(part)
    for section in view.sections.get(STATEMENT_OF[figure], ()):
        totals: dict[str, dict[str, int]] = {}
        for each_sum in section.sums:
            totals.setdefault(each_sum.total, {})[each_sum.part] = 1 if each_sum.weight > 0 else -1
        for total, signs in totals.items():
            sign = signs.get(tag)
            if sign is None or not any(signs.get(other) == sign for other in read):
                continue
            stated = view.by_tag.get((total, first_day, last_day, currency))
            others = [
                (weight, view.by_tag.get((line, first_day, last_day, currency)))
                for line, weight in signs.items()
                if line != tag
            ]
            known = [(weight, fact) for weight, fact in others if fact is not None]
            if stated is None or len(known) != len(others):
                continue
            lacks = sign * (stated.value - sum(weight * fact.value for weight, fact in known))
            coarsest = max([rounding(stated), *(rounding(fact) for _, fact in known)])
            if abs(lacks) <= sum_tolerance(coarsest, len(known)):
                continue
            for parts in by_breakdown.values():
                tolerance = sum_tolerance(
                    max([coarsest, *(rounding(part) for part in parts)]), len(known) + len(parts)
                )
                if abs(lacks - sum(part.value for part in parts)) <= tolerance:
                    return True
    return False


def _line_left_out(
    filings: CompanyFilings, loaded: Loaded, mapping: PlainMapping, rows: Sequence[AgentRow]
) -> list[Problem]:
    """The amounts that leave out a line a report states only by a breakdown (ADR 0072).

    Judged for the ten newest fiscal years and the newest period, on the
    figures a tag states, in each report an amount rests on. A line is left
    out where all of this holds for its tag:

    - the plain mapping names the tag for the figure, in any of its ways;
    - the amount was not read from it, in that report and for that period;
    - the report gives it an amount for a part of the company and none for
      the company as a whole;
    - a sum of the figure's own statement that adds it and a line that was
      read holds only with its parts added (``_sum_lacks``, ADR 0073).

    The last is what tells a line of its own from a breakdown of a line that
    was read, and from a line of another company in the same report. A
    report that states no such sum raises nothing: code cannot tell there.

    A row "right as loaded" settles the doubt. A row that reads the figure
    from other tags does not: its amount is judged like the plain
    mapping's, and by the plain mapping's list of the figure's tags.
    """
    found: list[Problem] = []

    def left_out(figure: Figure, listed: frozenset[str], amount: Amount) -> list[str]:
        # What the amount was read from, by report and by the period each
        # fact is stated for: a quarter made by subtraction rests on two
        # years to date, often of two reports.
        read: dict[tuple[int, date | None, date], list[Fact]] = {}
        for row in amount.rows:
            for source in (loaded.sources[fact] for fact in row.facts):
                # A number the agent read from a page is no tagged line.
                if source.fact is not None:
                    place = (source.report, source.fact.start, source.fact.end)
                    read.setdefault(place, []).append(source.fact)
        tags: dict[str, None] = {}
        for (rank, first_day, last_day), facts in read.items():
            report = filings.reports[rank]
            counted = {fact.tag for fact in facts}
            # A line read for its parts, by a row of the agent, is not left out.
            for key in sorted(listed - {tag_key(tag) for tag in counted}):
                tag = report.only_by_part.get((key, first_day, last_day))
                if tag is not None and _sum_lacks(
                    report, figure, tag, counted, first_day, last_day
                ):
                    tags[tag] = None
        return list(tags)

    listed = {
        figure: frozenset(tag_key(term.tag) for reading in readings for term in reading.terms)
        for figure, readings in mapping.items()
    }
    for figure, first_day, last_day, amount in _stated_amounts(loaded):
        tags = left_out(figure, listed.get(figure, frozenset()), amount)
        if not tags or says(rows, figure, last_day, RowKind.AS_LOADED):
            continue
        statement = _STATEMENT_WORDS[STATEMENT_OF[figure]]
        found.append(
            Problem(
                figure,
                ProblemKind.LINE_LEFT_OUT,
                first_day,
                last_day,
                amount.value,
                f"leaves out {', '.join(tags)}, stated only for parts of the company: the "
                f"{statement}'s own sum holds with it and not without",
                True,
            )
        )
    return found


def check(
    filings: CompanyFilings,
    loaded: Loaded,
    mapping: PlainMapping,
    rows: Sequence[AgentRow] = (),
) -> tuple[Problem, ...]:
    """Find what is wrong with a company's figures.

    Args:
        filings: The company's reports, which say which lines each statement
            shows.
        loaded: The figures, as the plain load made them with ``rows``.
        mapping: The plain mapping the figures were made with, which says
            which tags a figure is read from.
        rows: The agent's rows for the company. A row "not printed" settles
            that a figure is absent, and a row "right as loaded" settles a
            doubt: neither is then a problem.

    Returns:
        The problems, each once, in a fixed order.
    """
    found = [
        *_absent(loaded, rows),
        *_ebit_line_absent(loaded, rows),
        *_impossible(loaded, rows),
        *_does_not_add_up(loaded),
        *_far_off(loaded, rows),
        *_comes_and_goes(loaded, rows),
        *_small_cost(loaded, rows),
        *_off_statement(filings, loaded, rows),
        *_line_left_out(filings, loaded, mapping, rows),
    ]
    once = {problem.key: problem for problem in found}
    return tuple(sorted(once.values(), key=lambda problem: problem.place))
