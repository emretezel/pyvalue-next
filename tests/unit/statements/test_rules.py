"""Tests for ``pyvalue.statements.rules``: the second pass (ADR 0049, ADR 0055).

The real figures are those ADR 0049 quotes: IBM's EBIT of 2025, Amazon's
total liabilities on 31 December 2025.

Author: Emre Tezel
"""

from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from pyvalue.db import FoundAs
from pyvalue.statements.figures import Figure
from pyvalue.statements.periods import Row
from pyvalue.statements.rules import work_out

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


def test_ebit_needs_all_three() -> None:
    """A report that states no interest income gives no EBIT (ADR 0048's weak spot)."""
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
