"""An answer read and looked at: whether code keeps it (ADR 0139, 0140, 0141).

Code reads the lines an answer names, raises its doubts, and keeps the
answer where nothing refuses it and every doubt has a reason. The doubts
come from two places, and are raised here in one order: those any figure
has (``doubts``), and those that depend on where the figure's lines stand on
a balance sheet (``place_doubts``). An answer says which figure it is of, so
nothing else has to. A figure that cannot be below zero is refused below
zero, and a line of it that a report states below zero is asked about (ADR
0152): for a day, and for a period too (ADR 0159).
A figure of a period is read by quarter and by fiscal year. Its doubts are
those of any such figure (``flow_doubts``, ADR 0145) and those of the figure
alone (``operating_profit_doubts``, ``pretax_income_doubts``,
``income_tax_doubts``, ``revenue_doubts``, ``net_income_doubts``,
``operating_cash_flow_doubts``, ``depreciation_doubts``,
``interest_expense_doubts``, ``cost_of_revenue_doubts``).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.accept import page_refusals
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.pages import Pages
from pyvalue.poc2.cost_of_revenue_doubts import cost_of_revenue_doubts
from pyvalue.poc2.depreciation_doubts import depreciation_doubts
from pyvalue.poc2.doubts import (
    Doubt,
    below_zero,
    counted_twice,
    held_by_sums,
    holes,
    left_empty,
    left_out,
    lows,
    names_nothing,
    part_counted_twice,
    parts_not_read,
    quoted_and_none,
    said_and_read,
    stated_below_zero,
    sum_beside_its_parts,
    unknown_lines,
    written_twice,
)
from pyvalue.poc2.flow_doubts import (
    lines_below_zero,
    lines_not_stated,
    named_alone,
    negative_quarters,
    outside_the_statement,
    periods_below_zero,
    periods_empty,
    total_beside_its_part,
    under_two_tags,
    uneven,
)
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead, read_periods
from pyvalue.poc2.income_tax_doubts import income_tax_doubts
from pyvalue.poc2.interest_expense_doubts import interest_expense_doubts
from pyvalue.poc2.lines import Line
from pyvalue.poc2.net_income_doubts import net_income_doubts
from pyvalue.poc2.operating_cash_flow_doubts import operating_cash_flow_doubts
from pyvalue.poc2.operating_profit_doubts import operating_profit_doubts
from pyvalue.poc2.place_doubts import (
    above_the_total,
    held_for_sale,
    named_oddly,
    no_tagged_sheet,
    off_balance,
    unnamed,
    unnamed_by_parts,
)
from pyvalue.poc2.pretax_income_doubts import pretax_income_doubts
from pyvalue.poc2.reading import NO_MAPPING, Answer, DayRead, read_days
from pyvalue.poc2.revenue_doubts import revenue_doubts
from pyvalue.poc2.share_count_doubts import share_count_doubts
from pyvalue.statements.figures import Figure

# What tells the doubts of one figure of a period alone.
type OwnDoubts = Callable[
    [CompanyFilings, Sequence[FlowLine], Calendar, PeriodsRead, Answer], list[Doubt]
]

# The doubts each figure of a period has beside those any has.
_OWN: Mapping[Figure, OwnDoubts] = {
    Figure.OPERATING_INCOME: operating_profit_doubts,
    Figure.PRETAX_INCOME: pretax_income_doubts,
    Figure.INCOME_TAX: income_tax_doubts,
    Figure.REVENUE: revenue_doubts,
    Figure.NET_INCOME: net_income_doubts,
    Figure.OPERATING_CASH_FLOW: operating_cash_flow_doubts,
    Figure.DEPRECIATION_AMORTIZATION: depreciation_doubts,
    Figure.INTEREST_EXPENSE: interest_expense_doubts,
    Figure.COST_OF_REVENUE: cost_of_revenue_doubts,
    Figure.DILUTED_SHARES_AVERAGE: share_count_doubts,
}


@dataclass(frozen=True, slots=True)
class Judgement:
    """An answer, read and looked at.

    Attributes:
        days: The figure on every wanted day, as the answer gives it; its
            quarters, for a figure of a period.
        refusals: Why the answer cannot be kept, each in words; empty where
            nothing refuses it.
        doubts: The doubts the agent may answer with a reason.
        unanswered: Those of them it has given no reason for.
        periods: For a figure of a period, its quarters, its fiscal years
            and the newest twelve months; None for a balance.
    """

    days: tuple[DayRead, ...]
    refusals: tuple[str, ...]
    doubts: tuple[Doubt, ...]
    unanswered: tuple[Doubt, ...]
    periods: PeriodsRead | None = None

    @property
    def kept(self) -> bool:
        """Whether code keeps the answer: nothing refuses it, and every doubt has a reason."""
        return not self.refusals and not self.unanswered


def doubts_of(
    filings: CompanyFilings, lines: Sequence[Line], days: Sequence[DayRead], answer: Answer
) -> tuple[Doubt, ...]:
    """Look at an answer that has been read, and say what is doubted about it.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list: those the company
            states a balance for as a whole (``lines.census``), and the
            parts of those a balance sheet prints by parts only
            (``lines.printed_by_parts``), where there are any.
        days: The figure on every wanted day, as the answer gives it.
        answer: The answer.

    Returns:
        The doubts that refuse the answer first, then those the agent may
        answer with a reason.
    """
    holds = held_by_sums(filings)
    name = answer.spec.name
    # The checks of a line are of the company as a whole; the parts of a
    # line printed by parts only have checks of their own.
    whole = [line for line in lines if line.part is None]
    by_parts = [line for line in lines if line.part is not None]
    found = [
        *left_empty(filings, days),
        *below_zero(days, answer.spec),
        *said_and_read(days, answer),
        *quoted_and_none(answer),
        *unknown_lines(filings, whole, answer),
        *counted_twice(holds, answer),
        *part_counted_twice(days),
        *names_nothing(filings, days, answer),
        *above_the_total(whole, days, answer),
        *unnamed(whole, holds, days, answer),
        *unnamed_by_parts(by_parts, holds, days, answer),
        *parts_not_read(filings, days, answer.spec),
        *left_out(filings, days, answer),
        *named_oddly(whole, answer),
        *holes(days, name),
        *lows(days, answer.spec),
        *stated_below_zero(days, answer.spec),
        *sum_beside_its_parts(days, name),
        *held_for_sale(whole, days, answer),
        *no_tagged_sheet(filings, days, answer),
        *off_balance(filings, days, answer),
    ]
    return tuple(sorted(found, key=lambda doubt: not doubt.refused))


def period_doubts_of(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> tuple[Doubt, ...]:
    """Look at an answer on a figure of a period that has been read, and say what is doubted.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.

    Returns:
        The doubts that refuse the answer first, then those the agent may
        answer with a reason.
    """
    if answer.spec.is_a_count:
        return tuple(
            sorted(
                _count_doubts(filings, lines, calendar, read, answer),
                key=lambda doubt: not doubt.refused,
            )
        )
    # What the answer's own lines give, without what code adds by itself:
    # the doubts about lines are the agent's to mend (ADR 0157).
    own = named_alone(read, answer)
    found = [
        *periods_empty(read),
        # Of a figure that cannot be below zero alone (ADR 0152, ADR 0159).
        *periods_below_zero(read, answer.spec),
        *lines_below_zero(own, answer.spec),
        *negative_quarters(read, answer.spec),
        *said_and_read(read.quarters, answer),
        *quoted_and_none(answer),
        *lines_not_stated(filings, lines, calendar, answer),
        *written_twice(answer),
        *total_beside_its_part(held_by_sums(filings), own, answer.spec.place.words),
        *part_counted_twice(own.quarters),
        *_OWN[answer.spec.figure](filings, lines, calendar, read, answer),
        *outside_the_statement(lines, answer),
        *under_two_tags(own),
        *uneven(own),
        *sum_beside_its_parts(own.quarters, answer.spec.name),
    ]
    return tuple(sorted(found, key=lambda doubt: not doubt.refused))


def _count_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on a share count (ADR 0168).

    Of the doubts any figure of a period is asked, those an average can
    raise: a period left empty, a line no report states, a line written
    twice. Those of a flow of money are left out: a count has no quarter
    worked out of two years to date, no sum of a report above it, and no
    twelve months; one count under two tags is read once (``flows``), and a
    line outside the statement is asked about with the count's own doubts.
    """
    return [
        *periods_empty(read),
        *said_and_read((*read.quarters, *read.years), answer),
        *quoted_and_none(answer),
        *lines_not_stated(filings, lines, calendar, answer),
        *written_twice(answer),
        *_OWN[answer.spec.figure](filings, lines, calendar, read, answer),
    ]


def judge(
    filings: CompanyFilings,
    lines: Sequence[Line],
    days: Sequence[date],
    answer: Answer,
    reasons: Mapping[str, str],
    pages: Pages,
) -> Judgement:
    """Read an answer, look at it, and say whether code keeps it.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list (``doubts_of``).
        days: The wanted days.
        answer: The answer, which says which figure it is of.
        reasons: The agent's reason for a doubt, by the doubt's key.
        pages: The company's saved pages, where a quoted number is looked up.

    Returns:
        The reading, why the answer is refused, the doubts that ask for a
        reason, and those still without one.
    """
    read = read_days(filings, days, answer)
    return _judgement(
        filings, read, doubts_of(filings, lines, read, answer), answer, reasons, pages
    )


def judge_periods(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    answer: Answer,
    reasons: Mapping[str, str],
    pages: Pages,
) -> Judgement:
    """Read an answer on a figure of a period, look at it, and say whether code keeps it.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods.
        answer: The answer.
        reasons: The agent's reason for a doubt, by the doubt's key.
        pages: The company's saved pages, where a quoted number is looked up.
    """
    read = read_periods(filings, calendar, answer)
    found = period_doubts_of(filings, lines, calendar, read, answer)
    return _judgement(filings, read.quarters, found, answer, reasons, pages, read)


def _judgement(
    filings: CompanyFilings,
    read: tuple[DayRead, ...],
    found: Sequence[Doubt],
    answer: Answer,
    reasons: Mapping[str, str],
    pages: Pages,
    periods: PeriodsRead | None = None,
) -> Judgement:
    """Put a reading, its doubts and the agent's reasons together."""
    quotes = page_refusals(filings, NO_MAPPING, answer.rows, (), answer.amounts, pages)
    asked = tuple(doubt for doubt in found if not doubt.refused)
    return Judgement(
        days=read,
        refusals=(*quotes, *(doubt.words for doubt in found if doubt.refused)),
        doubts=asked,
        unanswered=tuple(doubt for doubt in asked if not reasons.get(doubt.key, "").strip()),
        periods=periods,
    )
