"""Tests for ``pyvalue.statements.rules``: the second pass (ADR 0049, ADR 0055, ADR 0065, ADR 0066).

The real figures are those ADR 0049 quotes: IBM's EBIT of 2025, Amazon's
total liabilities on 31 December 2025. The made-up year of quarters is ADR
0065's own example, and the companies that print interest as one net line
are ADR 0066's.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.db import FoundAs
from pyvalue.statements.figures import Figure
from pyvalue.statements.periods import Row
from pyvalue.statements.rules import EBIT_INPUTS, work_out

_FIRST: date = date(2025, 1, 1)
_LAST: date = date(2025, 12, 31)


def _flow(value: int, fact: int, currency: str = "USD", first: date = _FIRST) -> tuple[Row, ...]:
    """One stated row of the year 2025."""
    return (Row(first, _LAST, value, currency, FoundAs.STATED, (fact,)),)


def _balance(value: int, fact: int) -> tuple[Row, ...]:
    """One stated balance on 31 December 2025."""
    return (Row(None, _LAST, value, "USD", FoundAs.STATED, (fact,)),)


def test_ebit_is_pretax_income_plus_interest_expense_less_interest_income() -> None:
    """IBM 2025: 10,328 + 1,935 - 645 = 11,618 million."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _flow(10_328, 1),
            Figure.INTEREST_EXPENSE: _flow(1_935, 2),
            Figure.INTEREST_INCOME: _flow(645, 3),
        }
    )

    assert worked[Figure.EBIT] == (
        Row(_FIRST, _LAST, 11_618, "USD", FoundAs.WORKED_OUT, (1, 2, 3)),
    )


def test_ebit_inputs_are_the_three_lines_its_first_way_reads() -> None:
    """Named once, for the rule and for the check that asks for a missing one (ADR 0081)."""
    assert EBIT_INPUTS == (
        Figure.PRETAX_INCOME,
        Figure.INTEREST_EXPENSE,
        Figure.INTEREST_INCOME,
    )
    for missing in EBIT_INPUTS:
        period = {figure: _flow(10, 1) for figure in EBIT_INPUTS if figure is not missing}
        assert Figure.EBIT not in work_out(period)


def test_ebit_needs_all_three() -> None:
    """A report that states no interest income gives no EBIT (ADR 0048's weak spot).

    It is ADR 0066's company 2: interest income that is not printed is never
    read as none.
    """
    worked = work_out(
        {Figure.PRETAX_INCOME: _flow(10_328, 1), Figure.INTEREST_EXPENSE: _flow(1, 2)}
    )

    assert Figure.EBIT not in worked


def test_one_equity_line_is_the_groups_where_no_minority_interest_is_printed() -> None:
    """Amazon, 31 December 2025: equity 411,065 and no minority interest beside 818,042."""
    worked = work_out(
        {
            Figure.LIABILITIES_AND_EQUITY: _balance(818_042, 1),
            Figure.EQUITY: _balance(411_065, 2),
        }
    )

    assert worked[Figure.TOTAL_EQUITY][0].value == 411_065
    assert worked[Figure.TOTAL_LIABILITIES][0].value == 406_977
    assert worked[Figure.TOTAL_LIABILITIES][0].facts == (1, 2)


def test_the_groups_equity_adds_the_minority_interest() -> None:
    """Parent's equity 900 and minority interest 100: the group's is 1,000."""
    worked = work_out({Figure.EQUITY: _balance(900, 1), Figure.MINORITY_INTEREST: _balance(100, 2)})

    assert worked[Figure.TOTAL_EQUITY][0].value == 1_000
    assert Figure.EQUITY not in worked


def test_total_liabilities_and_equity_count_an_absent_line_as_none() -> None:
    """Amazon: 818,042 less 411,065 of equity, no temporary equity, no minority interest."""
    worked = work_out(
        {
            Figure.LIABILITIES_AND_EQUITY: _balance(818_042, 1),
            Figure.TOTAL_EQUITY: _balance(411_065, 2),
        }
    )

    assert worked[Figure.TOTAL_LIABILITIES][0].value == 406_977
    assert worked[Figure.EQUITY][0].value == 411_065


def test_total_debt_adds_what_is_there_and_gross_profit_needs_both() -> None:
    """Short-term debt alone is total debt where no long-term debt is printed."""
    worked = work_out(
        {
            Figure.SHORT_TERM_DEBT: _balance(50, 1),
            Figure.REVENUE: _flow(100, 2),
        }
    )

    assert worked[Figure.TOTAL_DEBT][0].value == 50
    assert Figure.GROSS_PROFIT not in worked


def test_one_net_income_stated_gives_the_other() -> None:
    """Where a report states only one, the company has no minority shareholders."""
    worked = work_out({Figure.NET_INCOME_TO_PARENT: _flow(14_156, 1)})

    assert worked[Figure.NET_INCOME][0].value == 14_156
    assert Figure.NET_INCOME_TO_PARENT not in worked


def test_a_rule_never_mixes_currencies() -> None:
    """Revenue in dollars and cost in pounds give no gross profit."""
    worked = work_out(
        {Figure.REVENUE: _flow(100, 1), Figure.COST_OF_REVENUE: _flow(60, 2, currency="GBP")}
    )

    assert Figure.GROSS_PROFIT not in worked


def test_a_figure_a_row_already_covers_is_not_worked_out() -> None:
    """A stated year of gross profit beside quarters of revenue and cost: no quarter is made."""
    quarter = date(2025, 10, 1)
    worked = work_out(
        {
            Figure.GROSS_PROFIT: _flow(400, 9),
            Figure.REVENUE: (Row(quarter, _LAST, 300, "USD", FoundAs.STATED, (1,)),),
            Figure.COST_OF_REVENUE: (Row(quarter, _LAST, 200, "USD", FoundAs.STATED, (2,)),),
        }
    )

    assert Figure.GROSS_PROFIT not in worked


@given(st.integers(-(10**12), 10**12), st.integers(-(10**12), 10**12))
def test_gross_profit_put_back_gives_revenue(revenue: int, cost: int) -> None:
    """A rule's result added back to what it took away gives its input."""
    worked = work_out({Figure.REVENUE: _flow(revenue, 1), Figure.COST_OF_REVENUE: _flow(cost, 2)})

    assert worked[Figure.GROSS_PROFIT][0].value + cost == revenue


@given(st.sampled_from(sorted(Figure)), st.integers(-(10**9), 10**9))
def test_the_second_pass_never_overwrites_a_figure(figure: Figure, value: int) -> None:
    """Whatever figure is there, it is never worked out again."""
    rows = {
        Figure.PRETAX_INCOME: _flow(10, 1),
        Figure.INTEREST_EXPENSE: _flow(2, 2),
        Figure.INTEREST_INCOME: _flow(1, 3),
        Figure.REVENUE: _flow(100, 4),
        Figure.COST_OF_REVENUE: _flow(60, 5),
        Figure.NET_INCOME: _flow(7, 6),
        figure: _flow(value, 7),
    }

    assert figure not in work_out(rows)


# The quarters of 2025.
_QUARTERS: tuple[tuple[date, date], ...] = (
    (date(2025, 1, 1), date(2025, 3, 31)),
    (date(2025, 4, 1), date(2025, 6, 30)),
    (date(2025, 7, 1), date(2025, 9, 30)),
    (date(2025, 10, 1), date(2025, 12, 31)),
)


def _quarterly(values: Sequence[int], first_fact: int, currency: str = "USD") -> tuple[Row, ...]:
    """One stated row for each quarter of 2025, resting on facts numbered from ``first_fact``."""
    return tuple(
        Row(first, last, value, currency, FoundAs.STATED, (first_fact + index,))
        for index, ((first, last), value) in enumerate(zip(_QUARTERS, values, strict=True))
    )


def _periods(rows: Sequence[Row]) -> list[tuple[date | None, date, int]]:
    """The periods and amounts of some rows."""
    return [(row.first_day, row.last_day, row.value) for row in rows]


def test_ebit_is_worked_out_for_the_year_where_one_input_has_only_the_year() -> None:
    """ADR 0065's year: pretax income and interest expense by quarter, interest income once."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _quarterly((100, 110, 120, 130), 1),
            Figure.INTEREST_EXPENSE: _quarterly((10, 10, 10, 10), 5),
            Figure.INTEREST_INCOME: _flow(8, 9),
        }
    )

    # 460 + 40 - 8, resting on the facts of every row that was read.
    assert worked[Figure.EBIT] == (
        Row(_FIRST, _LAST, 492, "USD", FoundAs.WORKED_OUT, (1, 2, 3, 4, 5, 6, 7, 8, 9)),
    )


def test_quarters_with_every_input_get_no_year_on_top() -> None:
    """Another figure has a row for the year, so the year is a period: it stays without EBIT."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _quarterly((100, 110, 120, 130), 1),
            Figure.INTEREST_EXPENSE: _quarterly((10, 10, 10, 10), 5),
            Figure.INTEREST_INCOME: _quarterly((2, 2, 2, 2), 9),
            Figure.DIVIDENDS_PAID: _flow(40, 13),
        }
    )

    assert _periods(worked[Figure.EBIT]) == [
        (first, last, value)
        for (first, last), value in zip(_QUARTERS, (108, 118, 128, 138), strict=True)
    ]


def test_a_figure_is_worked_out_for_the_shortest_period_that_has_every_input() -> None:
    """Interest income for the first quarter, and for the other nine months as one row."""
    nine_months = Row(date(2025, 4, 1), _LAST, 6, "USD", FoundAs.STATED, (10,))
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _quarterly((100, 110, 120, 130), 1),
            Figure.INTEREST_EXPENSE: _quarterly((10, 10, 10, 10), 5),
            Figure.INTEREST_INCOME: (_quarterly((2, 0, 0, 0), 9)[0], nine_months),
        }
    )

    assert _periods(worked[Figure.EBIT]) == [
        (_FIRST, date(2025, 3, 31), 100 + 10 - 2),
        (date(2025, 4, 1), _LAST, 360 + 30 - 6),
    ]


@pytest.mark.parametrize(
    "interest_expense",
    [
        # The third quarter is left out: the other three do not make the year up.
        tuple(row for row in _quarterly((10, 10, 10, 10), 5) if row.first_day != date(2025, 7, 1)),
        # The fourth quarter in another currency: the four are not one amount.
        (*_quarterly((10, 10, 10, 10), 5)[:3], _quarterly((0, 0, 0, 10), 5, "EUR")[3]),
        # Nothing before April: the rows do not start with the year.
        _quarterly((10, 10, 10, 10), 5)[1:],
    ],
    ids=["a quarter left out", "two currencies", "no first quarter"],
)
def test_rows_that_do_not_make_a_period_up_give_no_amount_for_it(
    interest_expense: tuple[Row, ...],
) -> None:
    """A line a report leaves out is never read as zero: the year then has no EBIT."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _quarterly((100, 110, 120, 130), 1),
            Figure.INTEREST_EXPENSE: interest_expense,
            Figure.INTEREST_INCOME: _flow(8, 9),
        }
    )

    assert Figure.EBIT not in worked


def test_a_stated_quarter_inside_the_year_leaves_no_year_to_work_out() -> None:
    """Gross profit stated for the fourth quarter: a worked-out year would lie over it."""
    worked = work_out(
        {
            Figure.REVENUE: _quarterly((300, 300, 300, 300), 1),
            Figure.COST_OF_REVENUE: _flow(800, 5),
            Figure.GROSS_PROFIT: (_quarterly((0, 0, 0, 100), 6)[3],),
        }
    )

    assert Figure.GROSS_PROFIT not in worked


@pytest.mark.parametrize(
    ("net_interest", "ebit"),
    [(6, 106), (-6, 94)],
    ids=["net interest expense", "net interest income"],
)
def test_ebit_is_pretax_income_plus_the_net_interest_line_where_that_is_all_a_company_prints(
    net_interest: int, ebit: int
) -> None:
    """ADR 0066's company 1: a net line that is income is a negative expense."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _flow(100, 1),
            Figure.NET_INTEREST_EXPENSE: _flow(net_interest, 2),
        }
    )

    assert worked[Figure.EBIT] == (Row(_FIRST, _LAST, ebit, "USD", FoundAs.WORKED_OUT, (1, 2)),)


def test_the_first_way_to_ebit_wins_where_all_three_are_there() -> None:
    """ADR 0066's company 3: 100 + 10 - 4, although its net line of 7 would give 107."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _flow(100, 1),
            Figure.INTEREST_EXPENSE: _flow(10, 2),
            Figure.INTEREST_INCOME: _flow(4, 3),
            Figure.NET_INTEREST_EXPENSE: _flow(7, 4),
        }
    )

    assert worked[Figure.EBIT] == (Row(_FIRST, _LAST, 106, "USD", FoundAs.WORKED_OUT, (1, 2, 3)),)


def test_the_net_interest_line_in_another_currency_gives_no_ebit() -> None:
    """The second way mixes no currencies either."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _flow(100, 1),
            Figure.NET_INTEREST_EXPENSE: _flow(6, 2, currency="EUR"),
        }
    )

    assert Figure.EBIT not in worked


def test_a_quarter_with_the_net_line_does_not_take_the_year_from_the_first_way() -> None:
    """Interest income once a year, the net line by quarter: the year stays the first way's.

    The quarters are the shorter periods, and only the second way can make
    them. It runs after the first way has run over every period (ADR 0066).
    """
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _quarterly((100, 110, 120, 130), 1),
            Figure.INTEREST_EXPENSE: _quarterly((10, 10, 10, 10), 5),
            Figure.INTEREST_INCOME: _flow(8, 9),
            Figure.NET_INTEREST_EXPENSE: _quarterly((8, 8, 8, 9), 10),
        }
    )

    assert worked[Figure.EBIT] == (
        Row(_FIRST, _LAST, 492, "USD", FoundAs.WORKED_OUT, (1, 2, 3, 4, 5, 6, 7, 8, 9)),
    )


def test_the_second_way_fills_the_periods_the_first_way_left() -> None:
    """Interest income printed for the first quarter only: the other three rest on the net line."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _quarterly((100, 110, 120, 130), 1),
            Figure.INTEREST_EXPENSE: _quarterly((10, 10, 10, 10), 5),
            Figure.INTEREST_INCOME: (_quarterly((2, 0, 0, 0), 9)[0],),
            Figure.NET_INTEREST_EXPENSE: _quarterly((8, 9, 10, 11), 13),
        }
    )

    assert worked[Figure.EBIT] == tuple(
        Row(first, last, value, "USD", FoundAs.WORKED_OUT, facts)
        for (first, last), value, facts in zip(
            _QUARTERS,
            (100 + 10 - 2, 110 + 9, 120 + 10, 130 + 11),
            ((1, 5, 9), (2, 14), (3, 15), (4, 16)),
            strict=True,
        )
    )


def test_the_net_line_stated_for_the_year_gives_ebit_for_the_year() -> None:
    """ADR 0065 holds for the second way: four quarters of pretax income, the net line once."""
    worked = work_out(
        {
            Figure.PRETAX_INCOME: _quarterly((100, 110, 120, 130), 1),
            Figure.NET_INTEREST_EXPENSE: _flow(24, 5),
        }
    )

    assert worked[Figure.EBIT] == (
        Row(_FIRST, _LAST, 484, "USD", FoundAs.WORKED_OUT, (1, 2, 3, 4, 5)),
    )


# The figures the strategy draws: the inputs of the rules for a period, the
# two figures themselves, and one that only adds periods. A row's facts are
# numbered by its figure's place here, so they tell which figures a
# worked-out row rests on.
_DRAWN: tuple[Figure, ...] = (
    Figure.REVENUE,
    Figure.COST_OF_REVENUE,
    Figure.PRETAX_INCOME,
    Figure.INTEREST_EXPENSE,
    Figure.INTEREST_INCOME,
    Figure.DIVIDENDS_PAID,
    Figure.GROSS_PROFIT,
    Figure.EBIT,
    Figure.NET_INTEREST_EXPENSE,
)


@st.composite
def _companies(draw: st.DrawFn) -> dict[Figure, tuple[Row, ...]]:
    """Draw a year of rows for each figure: cut at some quarter ends, some rows left out.

    The two worked-out figures are stated only now and then, so that the
    rules mostly have work to do.
    """
    rows: dict[Figure, tuple[Row, ...]] = {}
    for number, figure in enumerate(_DRAWN):
        if figure in {Figure.GROSS_PROFIT, Figure.EBIT} and draw(st.integers(0, 3)):
            continue
        ends = sorted(draw(st.sets(st.sampled_from([last for _, last in _QUARTERS[:3]]))))
        drawn: list[Row] = []
        start = _FIRST
        for index, end in enumerate((*ends, _LAST)):
            # Four rows in five are there; the fifth leaves a hole.
            if draw(st.integers(0, 4)):
                value = draw(st.integers(-1000, 1000))
                drawn.append(Row(start, end, value, "USD", FoundAs.STATED, (10 * number + index,)))
            start = end + timedelta(days=1)
        if drawn:
            rows[figure] = tuple(drawn)
    return rows


def _read(rows: Mapping[Figure, Sequence[Row]], figure: Figure, period: Row) -> int:
    """A figure's amount for a period, checked to be rows that make the period up exactly."""
    assert period.first_day is not None
    inside = [
        row
        for row in rows.get(figure, ())
        if row.first_day is not None
        and row.first_day >= period.first_day
        and row.last_day <= period.last_day
    ]
    days = sum((row.last_day - row.first_day).days + 1 for row in inside if row.first_day)
    assert days == (period.last_day - period.first_day).days + 1
    return sum(row.value for row in inside)


def _rests_on(row: Row, figure: Figure) -> bool:
    """Say whether a worked-out row rests on a fact of a drawn figure."""
    return any(fact // 10 == _DRAWN.index(figure) for fact in row.facts)


@given(_companies())
def test_worked_out_rows_never_overlap_and_are_what_their_inputs_add_up_to(
    rows: dict[Figure, tuple[Row, ...]],
) -> None:
    """ADR 0065 and ADR 0066: whatever lengths the rows have, and whichever way made EBIT."""
    worked = work_out(rows)

    assert set(worked) <= {Figure.GROSS_PROFIT, Figure.EBIT}
    for figure, made in worked.items():
        every = sorted((*rows.get(figure, ()), *made), key=lambda row: row.last_day)
        for before, after in zip(every, every[1:], strict=False):
            assert after.first_day is not None
            assert before.last_day < after.first_day
    for row in worked.get(Figure.GROSS_PROFIT, ()):
        assert row.value == _read(rows, Figure.REVENUE, row) - _read(
            rows, Figure.COST_OF_REVENUE, row
        )
    for row in worked.get(Figure.EBIT, ()):
        if _rests_on(row, Figure.NET_INTEREST_EXPENSE):
            assert row.value == _read(rows, Figure.PRETAX_INCOME, row) + _read(
                rows, Figure.NET_INTEREST_EXPENSE, row
            )
        else:
            assert row.value == (
                _read(rows, Figure.PRETAX_INCOME, row)
                + _read(rows, Figure.INTEREST_EXPENSE, row)
                - _read(rows, Figure.INTEREST_INCOME, row)
            )


@given(_companies())
def test_the_second_way_to_ebit_takes_no_period_from_the_first(
    rows: dict[Figure, tuple[Row, ...]],
) -> None:
    """ADR 0066: what the first way gives does not depend on the net line being read.

    With the net line's rows under the name of a figure no rule reads, the
    periods are the same and only the first way can make EBIT. Every row it
    makes then is made with the net line too, and whatever else is made
    rests on the net line.
    """
    renamed: dict[Figure, tuple[Row, ...]] = {
        (Figure.CAPITAL_EXPENDITURE if figure is Figure.NET_INTEREST_EXPENSE else figure): given
        for figure, given in rows.items()
    }

    first_way = work_out(renamed).get(Figure.EBIT, ())
    both_ways = work_out(rows).get(Figure.EBIT, ())

    assert all(row in both_ways for row in first_way)
    assert not any(_rests_on(row, Figure.NET_INTEREST_EXPENSE) for row in first_way)
    assert all(
        _rests_on(row, Figure.NET_INTEREST_EXPENSE) for row in both_ways if row not in first_way
    )


@given(_companies())
def test_a_period_with_a_row_of_every_input_is_worked_out_as_before(
    rows: dict[Figure, tuple[Row, ...]],
) -> None:
    """What the pass gave before ADR 0065 it still gives: revenue and cost for the same period."""
    worked = work_out(rows)

    revenue = {(row.first_day, row.last_day): row for row in rows.get(Figure.REVENUE, ())}
    for cost in rows.get(Figure.COST_OF_REVENUE, ()):
        sold = revenue.get((cost.first_day, cost.last_day))
        stated = any(
            row.first_day is not None
            and cost.first_day is not None
            and row.first_day <= cost.last_day
            and cost.first_day <= row.last_day
            for row in rows.get(Figure.GROSS_PROFIT, ())
        )
        if sold is None or stated:
            continue
        assert (
            Row(
                cost.first_day,
                cost.last_day,
                sold.value - cost.value,
                "USD",
                FoundAs.WORKED_OUT,
                sold.facts + cost.facts,
            )
            in worked[Figure.GROSS_PROFIT]
        )
