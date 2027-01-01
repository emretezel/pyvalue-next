"""Tests for ``pyvalue.poc2.interest_cover``: the interest cover of the twelve months (ADR 0163).

The cover on made-up amounts and by properties, the two figures joined by
company, twelve months and last day, an answer that was not kept left
without an amount (ADR 0162), and the file. No test makes a request.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.csv_file import write_csv
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.interest_cover import (
    COVER_FILE,
    COVER_HEADER,
    InterestCover,
    NoCover,
    interest_covers,
    interest_covers_of_runs,
    write_interest_covers,
)
from pyvalue.poc2.output import (
    DAYS_HEADER,
    FISCAL_YEAR,
    PERIODS_HEADER,
    TWELVE_MONTHS,
    FigureRow,
    days_file,
)

_ALPHA: str = "0000001001"
_BETA: str = "0000002002"

# The twelve months every made-up company has, and their last day.
_FIRST: date = date(2025, 10, 1)
_LAST: date = date(2026, 9, 30)

# A profit of either sign as large as any company's, and an interest, which
# is never below zero.
_PROFITS: st.SearchStrategy[int] = st.integers(min_value=-(10**13), max_value=10**13)
_INTEREST: st.SearchStrategy[int] = st.integers(min_value=0, max_value=10**13)


def _months(profit: int | None, interest: int | None) -> InterestCover:
    """The twelve months of Alpha."""
    return InterestCover("Alpha", _ALPHA, _FIRST, _LAST, profit, interest)


@pytest.mark.parametrize(
    ("profit", "interest", "cover"),
    [
        # The record's companies B, C, G and H.
        (70, 10, Fraction(7)),
        (30, 10, Fraction(3)),
        (30, 0, NoCover.NO_INTEREST),
        (-20, 10, Fraction(-2)),
        # Nothing earned and interest charged: a cover of nothing.
        (0, 10, Fraction(0)),
        # A loss with no interest has no debt service either.
        (-20, 0, NoCover.NO_INTEREST),
    ],
)
def test_the_cover_is_the_operating_profit_over_the_interest(
    profit: int, interest: int, cover: Fraction | NoCover
) -> None:
    """Decisions 1, 3 and 4 of ADR 0163 on its small example."""
    months = _months(profit, interest)

    assert months.verdict == cover
    assert months.lacking == ()


def test_twelve_months_with_an_amount_missing_have_no_cover_and_name_the_figure() -> None:
    """No interest is said whether the operating profit is read or not."""
    assert _months(None, 10).verdict is NoCover.MISSING
    assert _months(None, 10).lacking == ("operating profit",)
    assert _months(30, None).verdict is NoCover.MISSING
    assert _months(30, None).lacking == ("interest expense",)
    assert _months(None, None).lacking == ("operating profit", "interest expense")
    # A company that is charged nothing has no debt service, whatever it earned.
    assert _months(None, 0).verdict is NoCover.NO_INTEREST


@given(profit=_PROFITS, interest=_INTEREST, times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_the_cover(
    profit: int, interest: int, times: int
) -> None:
    """Dollars or thousands of them: the same cover, or the same reason for none."""
    assert _months(profit * times, interest * times).verdict == _months(profit, interest).verdict


@given(profit=_PROFITS, interest=_INTEREST)
def test_a_cover_is_exact_and_only_an_interest_above_zero_has_one(
    profit: int, interest: int
) -> None:
    """The cover times the interest is the operating profit, to the last unit."""
    found = _months(profit, interest).verdict

    assert isinstance(found, Fraction) == (interest > 0)
    if isinstance(found, Fraction):
        assert found * interest == profit
    else:
        assert found is NoCover.NO_INTEREST


@given(profit=_PROFITS, interest=_INTEREST, more=st.integers(min_value=0, max_value=10**13))
def test_more_interest_never_raises_the_cover_of_a_profit(
    profit: int, interest: int, more: int
) -> None:
    """A profitable company that is charged more covers its interest no better."""
    before = _months(profit, interest).verdict
    after = _months(profit, interest + more).verdict

    if isinstance(before, Fraction) and profit >= 0:
        assert isinstance(after, Fraction) and after <= before


def _period(
    number: str,
    amount: int | None,
    *,
    company: str = "Alpha",
    period: str = TWELVE_MONTHS,
    first_day: date = _FIRST,
    last_day: date = _LAST,
) -> FigureRow:
    """One row of a figure of a period: the twelve months unless told."""
    return FigureRow(company, number, period, first_day, last_day, "read", amount, "")


def _year(number: str, amount: int | None) -> FigureRow:
    """The fiscal year 2025 of a figure of a period, which the gate does not read."""
    return _period(
        number, amount, period=FISCAL_YEAR, first_day=date(2025, 1, 1), last_day=date(2025, 12, 31)
    )


def test_the_two_figures_are_joined_by_company_twelve_months_and_last_day() -> None:
    """A fiscal year is no period of the gate, and each company keeps its own."""
    periods = interest_covers(
        [_year(_ALPHA, 999), _period(_ALPHA, 70), _period(_BETA, 30, company="Beta")],
        [_period(_BETA, 10, company="Beta"), _year(_ALPHA, 999), _period(_ALPHA, 10)],
    )

    assert [(each.company, each.operating_profit, each.interest) for each in periods] == [
        ("Alpha", 70, 10),
        ("Beta", 30, 10),
    ]
    assert [each.verdict for each in periods] == [Fraction(7), Fraction(3)]
    assert (periods[0].first_day, periods[0].last_day) == (_FIRST, _LAST)


def test_the_periods_are_those_of_operating_profit_and_an_interest_without_one_is_left_empty() -> (
    None
):
    """A company without twelve months of operating profit has no row; one without interest has."""
    periods = interest_covers(
        [_period(_ALPHA, 70)],
        [_year(_ALPHA, 10), _period(_BETA, 10, company="Beta")],
    )

    assert [(each.company, each.interest, each.verdict) for each in periods] == [
        ("Alpha", None, NoCover.MISSING)
    ]


def test_an_interest_of_other_days_is_not_the_periods() -> None:
    """Two stretches can end on one day: only the interest of the same days is the period's."""
    other = _period(_ALPHA, 10, first_day=date(2025, 9, 28))

    (found,) = interest_covers([_period(_ALPHA, 70)], [other])

    assert found.interest is None
    assert found.lacking == ("interest expense",)


def test_the_companies_stay_in_the_order_of_the_file_and_the_twelve_months_oldest_first() -> None:
    """The file's order of the companies, and within one the older twelve months first."""
    older_first, older_last = date(2024, 10, 1), date(2025, 9, 30)
    periods = interest_covers(
        [
            _period(_BETA, 30, company="Beta"),
            _period(_ALPHA, 70),
            _period(_ALPHA, 60, first_day=older_first, last_day=older_last),
        ],
        [],
    )

    assert [(each.company, each.last_day) for each in periods] == [
        ("Beta", _LAST),
        ("Alpha", older_last),
        ("Alpha", _LAST),
    ]


def test_a_period_a_figure_has_twice_is_refused() -> None:
    """Two amounts for one twelve months: which is the period's cannot be told."""
    twice = [_period(_ALPHA, 70), _period(_ALPHA, 80)]

    with pytest.raises(Poc2Error, match="operating profit of Alpha has the twelve months to"):
        interest_covers(twice, [])
    with pytest.raises(Poc2Error, match="interest expense of Alpha has the twelve months to"):
        interest_covers([_period(_ALPHA, 70)], twice)


def _periods_of_a_figure(run: Path, figure: str, rows: list[tuple[str, str, str]]) -> None:
    """Write a run's file of a figure of a period: a fiscal year and the twelve months each."""
    lines = [
        [company, number, FISCAL_YEAR, "2025-01-01", "2025-12-31", "read", "printed", amount]
        for company, number, amount in rows
    ]
    lines += [
        [company, number, TWELVE_MONTHS, "2025-10-01", "2026-09-30", "read", "printed", amount]
        for company, number, amount in rows
    ]
    write_csv(
        days_file(run, figure), PERIODS_HEADER, [line + [""] * 3 for line in lines], Poc2Error
    )


_NAMES: list[tuple[str, str]] = [
    ("Alpha", _ALPHA),
    ("Beta", _BETA),
    ("Gamma", "0000003003"),
    ("Delta", "0000004004"),
    ("Epsilon", "0000005005"),
]


def _two_runs(tmp_path: Path, keep: Callable[..., None]) -> tuple[Path, Path]:
    """Five companies, each figure in a run of its own: the record's B, C, D, G and H.

    Gamma's answer on its interest was refused: its 12 is in the file.
    """

    def rows(amounts: list[str]) -> list[tuple[str, str, str]]:
        return [
            (company, number, amount)
            for (company, number), amount in zip(_NAMES, amounts, strict=True)
        ]

    operating, interest = tmp_path / "op", tmp_path / "ie"
    _periods_of_a_figure(operating, "operating_income", rows(["70", "30", "30", "30", "-20"]))
    _periods_of_a_figure(interest, "interest_expense", rows(["10", "10", "12", "0", "10"]))
    keep(operating)
    keep(interest, {("interest_expense", "0000003003"): "refused"})
    return operating, interest


def test_the_cover_is_worked_out_from_the_files_of_the_runs(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A cover, one below the limit, a refused answer left unread, no interest, a loss."""
    periods = interest_covers_of_runs(*_two_runs(tmp_path, keep_answers))
    path = write_interest_covers(tmp_path / "worked" / "first", periods)

    assert path == tmp_path / "worked" / "first" / COVER_FILE
    days = "2025-10-01,2026-09-30"
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(COVER_HEADER),
        f"Alpha,{_ALPHA},{days},70,10,7.00,",
        f"Beta,{_BETA},{days},30,10,3.00,",
        # ADR 0162: the refused answer's 12 is not read.
        f"Gamma,0000003003,{days},30,,,missing: interest expense",
        f"Delta,0000004004,{days},30,0,,no_interest",
        f"Epsilon,0000005005,{days},-20,10,-2.00,",
    ]


def test_the_same_runs_give_the_same_bytes(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A fixed input gives a byte-identical file."""
    runs = _two_runs(tmp_path, keep_answers)

    first = write_interest_covers(tmp_path / "first", interest_covers_of_runs(*runs))
    again = write_interest_covers(tmp_path / "again", interest_covers_of_runs(*runs))

    assert first.read_bytes() == again.read_bytes()


def test_a_run_without_the_figure_or_with_a_file_of_days_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A run that did not ask for the figure, and a file of a balance under its name."""
    operating, interest = _two_runs(tmp_path, keep_answers)

    # The run of interest expense holds no operating profit, and the other
    # way round.
    with pytest.raises(Poc2Error):
        interest_covers_of_runs(interest, interest)
    with pytest.raises(Poc2Error):
        interest_covers_of_runs(operating, operating)

    # A file of days has no fiscal year.
    of_days = tmp_path / "days"
    write_csv(
        days_file(of_days, "interest_expense"),
        DAYS_HEADER,
        [["Alpha", _ALPHA, "2026-09-30", "read", "10", "", "", ""]],
        Poc2Error,
    )
    with pytest.raises(Poc2Error, match="has no fiscal year of interest expense"):
        interest_covers_of_runs(operating, of_days)
