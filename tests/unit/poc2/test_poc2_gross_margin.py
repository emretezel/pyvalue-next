"""Tests for ``pyvalue.poc2.gross_margin``: a period's two margins (ADR 0167).

The margins on made-up amounts and by properties, the three figures joined
by company, kind of period and last day, what a period answered 'none' is
read by, and the file. No test makes a request.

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
from pyvalue.poc2.gross_margin import (
    GROSS_MARGINS_FILE,
    GROSS_MARGINS_HEADER,
    GrossMargin,
    Measure,
    gross_margins,
    gross_margins_of_runs,
    write_gross_margins,
)
from pyvalue.poc2.margins import NoMargin
from pyvalue.poc2.output import (
    DAYS_HEADER,
    FISCAL_YEAR,
    PERIODS_HEADER,
    QUARTER,
    TWELVE_MONTHS,
    FigureRow,
    days_file,
)

_ALPHA: str = "0000001001"
_BETA: str = "0000002002"

# Amounts as large as any company's, of either sign.
_AMOUNTS: st.SearchStrategy[int] = st.integers(min_value=-(10**13), max_value=10**13)


def _a_year(
    revenue: int | None, cost: int | None, profit: int | None = None, *, no_cost: bool = False
) -> GrossMargin:
    """The year 2025 of Alpha."""
    first, last = date(2025, 1, 1), date(2025, 12, 31)
    return GrossMargin("Alpha", _ALPHA, FISCAL_YEAR, first, last, revenue, cost, no_cost, profit)


@pytest.mark.parametrize(
    ("revenue", "cost", "margin"),
    [
        # The first two companies of the record's example.
        (100, 60, Fraction(2, 5)),
        (100, 70, Fraction(3, 10)),
        # A cost above the revenue: a margin below zero.
        (100, 110, Fraction(-1, 10)),
        # A cost of zero that a company does print: everything is kept.
        (100, 0, Fraction(1)),
        (0, 10, NoMargin.NO_REVENUE),
        (-5, 10, NoMargin.NO_REVENUE),
        (100, None, NoMargin.MISSING),
        (None, 60, NoMargin.MISSING),
    ],
)
def test_the_gross_margin_is_the_revenue_less_its_cost_over_the_revenue(
    revenue: int | None, cost: int | None, margin: Fraction | NoMargin
) -> None:
    """Decision 1 of ADR 0167; a period without revenue has no margin (decision 7)."""
    year = _a_year(revenue, cost, 20)

    assert year.measure is Measure.GROSS
    assert year.margin(Measure.GROSS) == margin


def test_a_period_answered_none_is_read_by_its_operating_margin() -> None:
    """Decision 4 of ADR 0167: and has no gross margin, whatever amount stood in the file."""
    year = _a_year(100, None, 40, no_cost=True)

    assert year.measure is Measure.OPERATING
    assert year.margin(Measure.OPERATING) == Fraction(2, 5)
    assert year.margin(Measure.GROSS) is NoMargin.MISSING
    # The other margin is there for a gate that reads it for every year.
    assert _a_year(100, 60, 40).margin(Measure.OPERATING) == Fraction(2, 5)


def test_a_margin_names_each_figure_it_lacks() -> None:
    """The revenue for either margin, and the figure held against it."""
    nothing = _a_year(None, None, None)
    assert nothing.lacking(Measure.GROSS) == ("revenue", "cost of revenue")
    assert nothing.lacking(Measure.OPERATING) == ("revenue", "operating profit")
    assert _a_year(100, None, 20).lacking(Measure.GROSS) == ("cost of revenue",)
    assert _a_year(100, 60, None).lacking(Measure.OPERATING) == ("operating profit",)
    assert _a_year(100, 60, 20).lacking(Measure.GROSS) == ()


@given(revenue=_AMOUNTS, cost=_AMOUNTS)
def test_a_gross_margin_is_exact_and_only_a_period_with_revenue_has_one(
    revenue: int, cost: int
) -> None:
    """The margin times the revenue is the gross profit, to the last unit."""
    found = _a_year(revenue, cost).margin(Measure.GROSS)

    assert isinstance(found, Fraction) == (revenue > 0)
    if isinstance(found, Fraction):
        assert found * revenue == revenue - cost
        # A cost below the revenue leaves a margin above zero.
        assert (found > 0) == (cost < revenue)


@given(
    revenue=_AMOUNTS,
    cost=_AMOUNTS,
    profit=_AMOUNTS,
    times=st.integers(min_value=1, max_value=1_000_000),
)
def test_the_unit_the_amounts_are_in_does_not_change_a_margin(
    revenue: int, cost: int, profit: int, times: int
) -> None:
    """Dollars or thousands of them: the same two margins."""
    plain = _a_year(revenue, cost, profit)
    scaled = _a_year(revenue * times, cost * times, profit * times)

    for measure in Measure:
        assert scaled.margin(measure) == plain.margin(measure)


def _period(
    number: str,
    last_day: str,
    amount: int | None,
    *,
    company: str = "Alpha",
    period: str = FISCAL_YEAR,
    first_day: str | None = None,
) -> FigureRow:
    """One row of a figure of a period, a calendar fiscal year unless told."""
    last = date.fromisoformat(last_day)
    first = date(last.year, 1, 1) if first_day is None else date.fromisoformat(first_day)
    return FigureRow(company, number, period, first, last, "read", amount, "")


def _twelve(number: str, amount: int | None, *, company: str = "Alpha") -> FigureRow:
    """The twelve months to the end of September 2026."""
    return _period(
        number,
        "2026-09-30",
        amount,
        company=company,
        period=TWELVE_MONTHS,
        first_day="2025-10-01",
    )


def _none(number: str, last_day: str, *, period: str = FISCAL_YEAR) -> FigureRow:
    """A period answered 'none', as a run's file gives it: no first day, and an amount of 0."""
    return FigureRow("Alpha", number, period, None, date.fromisoformat(last_day), "none", 0, "")


def test_the_three_figures_are_joined_by_company_kind_of_period_and_last_day() -> None:
    """A quarter is no period of the gates, and each company keeps its own."""
    periods = gross_margins(
        [
            _period(_ALPHA, "2025-03-31", 25, period=QUARTER),
            _period(_ALPHA, "2025-12-31", 100),
            _twelve(_ALPHA, 120),
            _period(_BETA, "2025-12-31", 50, company="Beta"),
        ],
        [
            _period(_BETA, "2025-12-31", 40, company="Beta"),
            _twelve(_ALPHA, 78),
            _period(_ALPHA, "2025-12-31", 60),
        ],
        [_period(_ALPHA, "2025-12-31", 20), _twelve(_ALPHA, 30)],
    )

    year, twelve = (date(2025, 1, 1), date(2025, 12, 31)), (date(2025, 10, 1), date(2026, 9, 30))
    assert periods == (
        GrossMargin("Alpha", _ALPHA, FISCAL_YEAR, *year, 100, 60, False, 20),
        GrossMargin("Alpha", _ALPHA, TWELVE_MONTHS, *twelve, 120, 78, False, 30),
        GrossMargin("Beta", _BETA, FISCAL_YEAR, *year, 50, 40, False, None),
    )
    assert [period.margin(Measure.GROSS) for period in periods] == [
        Fraction(2, 5),
        Fraction(7, 20),
        Fraction(1, 5),
    ]


def test_the_periods_are_those_of_revenue_and_a_figure_without_one_is_left_empty() -> None:
    """Decision 10 of ADR 0167: it is said, not dropped; a period only the cost has is none."""
    periods = gross_margins(
        [_period(_ALPHA, "2024-12-31", 100), _period(_ALPHA, "2025-12-31", 100)],
        [_period(_ALPHA, "2025-12-31", None), _period(_ALPHA, "2023-12-31", 60)],
        [],
    )

    assert [(period.last_day.year, period.revenue, period.cost) for period in periods] == [
        (2024, 100, None),
        (2025, 100, None),
    ]
    assert {period.lacking(Measure.GROSS) for period in periods} == {("cost of revenue",)}
    assert not any(period.no_cost for period in periods)


def test_a_fiscal_year_answered_none_has_no_cost_and_its_amount_is_never_read() -> None:
    """The file writes 0 for it, which would be a margin of 100%."""
    periods = gross_margins(
        [_period(_ALPHA, "2025-12-31", 100)],
        [_none(_ALPHA, "2025-12-31")],
        [_period(_ALPHA, "2025-12-31", 40)],
    )

    only = periods[0]
    assert (only.cost, only.no_cost, only.measure) == (None, True, Measure.OPERATING)
    assert only.margin(only.measure) == Fraction(2, 5)
    assert only.margin(Measure.GROSS) is NoMargin.MISSING


def test_the_twelve_months_are_none_where_a_quarter_inside_them_is() -> None:
    """Decision 6 of ADR 0167: code makes no twelve months of quarters without an amount."""
    sold = [_twelve(_ALPHA, 100)]
    earned = [_twelve(_ALPHA, 40)]
    days = ("2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30")

    every = gross_margins(sold, [_none(_ALPHA, day, period=QUARTER) for day in days], earned)
    assert (every[0].no_cost, every[0].cost, every[0].measure) == (True, None, Measure.OPERATING)

    # A cost of sales printed in the two newest quarters only: still no
    # gross profit of the twelve months.
    mixed = gross_margins(
        sold,
        [
            _none(_ALPHA, days[0], period=QUARTER),
            _none(_ALPHA, days[1], period=QUARTER),
            _period(_ALPHA, days[2], 15, period=QUARTER, first_day="2026-04-01"),
            _period(_ALPHA, days[3], 15, period=QUARTER, first_day="2026-07-01"),
        ],
        earned,
    )
    assert (mixed[0].no_cost, mixed[0].cost) == (True, None)

    # A 'none' quarter before the twelve months says nothing of them, and
    # neither does one on the day before they begin.
    before = gross_margins(
        sold,
        [
            _none(_ALPHA, "2025-06-30", period=QUARTER),
            _none(_ALPHA, "2025-09-30", period=QUARTER),
        ],
        earned,
    )
    assert (before[0].no_cost, before[0].cost) == (False, None)
    assert before[0].lacking(Measure.GROSS) == ("cost of revenue",)


def test_twelve_months_with_a_cost_are_not_none_whatever_older_quarters_say() -> None:
    """A row of the twelve months is the answer for them."""
    periods = gross_margins(
        [_twelve(_ALPHA, 100)],
        [_twelve(_ALPHA, 60), _none(_ALPHA, "2025-09-30", period=QUARTER)],
        [],
    )

    assert (periods[0].no_cost, periods[0].cost) == (False, 60)


def test_a_figure_of_other_days_is_not_the_periods() -> None:
    """A stub and a full year can end on the same day."""
    sold = [_period(_ALPHA, "2025-12-31", 100)]
    full = _period(_ALPHA, "2025-12-31", 60)
    stub = _period(_ALPHA, "2025-12-31", 30, first_day="2025-07-01")

    other = gross_margins(sold, [stub], [stub])
    same = gross_margins(sold, [full], [full])

    assert (other[0].cost, other[0].operating_profit) == (None, None)
    assert (same[0].cost, same[0].operating_profit) == (60, 60)


def test_the_companies_stay_in_the_order_of_the_file_and_the_years_oldest_first() -> None:
    """The order of revenue's file, whatever the order of its periods."""
    periods = gross_margins(
        [
            _twelve(_BETA, 1, company="Beta"),
            _period(_BETA, "2025-12-31", 1, company="Beta"),
            _period(_ALPHA, "2025-12-31", 1),
            _period(_BETA, "2024-12-31", 1, company="Beta"),
            _twelve(_ALPHA, 1),
            _period(_ALPHA, "2023-12-31", 1),
        ],
        [],
        [],
    )

    assert [(period.company, period.period, period.last_day.year) for period in periods] == [
        ("Beta", FISCAL_YEAR, 2024),
        ("Beta", FISCAL_YEAR, 2025),
        ("Beta", TWELVE_MONTHS, 2026),
        ("Alpha", FISCAL_YEAR, 2023),
        ("Alpha", FISCAL_YEAR, 2025),
        ("Alpha", TWELVE_MONTHS, 2026),
    ]


def test_a_period_a_figure_has_twice_is_refused() -> None:
    """Which of two amounts is the one cannot be told."""
    year = [_period(_ALPHA, "2025-12-31", 20)]

    with pytest.raises(Poc2Error, match="revenue of Alpha has the fiscal year to 2025"):
        gross_margins(year * 2, year, year)
    with pytest.raises(Poc2Error, match="cost of revenue of Alpha has the fiscal year to 2025"):
        gross_margins(year, year * 2, year)
    with pytest.raises(Poc2Error, match="operating profit of Alpha has the fiscal year to 2025"):
        gross_margins(year, year, year * 2)


def _a_period_row(kind: str, first_day: str, last_day: str, amount: str) -> list[str]:
    """One period of Alpha in a run's file of a figure of a period."""
    return ["Alpha", _ALPHA, kind, first_day, last_day, "read", "printed", amount, "", "", ""]


def _a_none_row(kind: str, last_day: str) -> list[str]:
    """One period of Alpha answered 'none', as a run writes it."""
    return ["Alpha", _ALPHA, kind, "", last_day, "none", "", "0", "", "", ""]


def _three_runs(
    tmp_path: Path,
    keep: Callable[..., None],
    not_kept: dict[tuple[str, str], str] | None = None,
) -> tuple[Path, Path, Path]:
    """Four years and the twelve months of Alpha: its revenue, its cost and its profit, a run each.

    The cost is 60 of 100 in 2022, 'none' in 2023, without an amount in
    2024 and 130 of 100 in 2025; the twelve months have a cost of 130 of
    200. The operating profit is 20 a year, and 50 in the twelve months.
    """
    sold, cost, earned = tmp_path / "rev", tmp_path / "cor", tmp_path / "op"
    years = ("2022", "2023", "2024", "2025")
    for run, figure, amounts, twelve in (
        (sold, "revenue", ("100", "100", "100", "100"), "200"),
        (cost, "cost_of_revenue", ("60", None, "", "130"), "130"),
        (earned, "operating_income", ("20", "20", "20", "20"), "50"),
    ):
        rows = [
            _a_none_row(FISCAL_YEAR, f"{year}-12-31")
            if amount is None
            else _a_period_row(FISCAL_YEAR, f"{year}-01-01", f"{year}-12-31", amount)
            for year, amount in zip(years, amounts, strict=True)
        ]
        rows.append(_a_period_row(TWELVE_MONTHS, "2025-10-01", "2026-09-30", twelve))
        write_csv(days_file(run, figure), PERIODS_HEADER, rows, Poc2Error)
        keep(run, not_kept)
    return sold, cost, earned


def test_the_margins_are_worked_out_from_the_files_of_the_runs(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A margin, a 'none' year, a year without its cost, a margin below zero, the twelve months."""
    periods = gross_margins_of_runs(*_three_runs(tmp_path, keep_answers))
    path = write_gross_margins(tmp_path / "worked" / "first", periods)

    assert path == tmp_path / "worked" / "first" / GROSS_MARGINS_FILE
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(GROSS_MARGINS_HEADER),
        f"Alpha,{_ALPHA},fiscal_year,2022-01-01,2022-12-31,100,60,40.00,20,20.00,gross,",
        f"Alpha,{_ALPHA},fiscal_year,2023-01-01,2023-12-31,100,none,,20,20.00,operating,",
        f"Alpha,{_ALPHA},fiscal_year,2024-01-01,2024-12-31,100,,,20,20.00,gross,"
        "missing: cost of revenue",
        f"Alpha,{_ALPHA},fiscal_year,2025-01-01,2025-12-31,100,130,-30.00,20,20.00,gross,",
        f"Alpha,{_ALPHA},twelve_months,2025-10-01,2026-09-30,200,130,35.00,50,25.00,gross,",
    ]


def test_the_same_runs_give_the_same_bytes(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A fixed input gives a byte-identical file."""
    runs = _three_runs(tmp_path, keep_answers)

    first = write_gross_margins(tmp_path / "worked" / "first", gross_margins_of_runs(*runs))
    again = write_gross_margins(tmp_path / "worked" / "again", gross_margins_of_runs(*runs))

    assert first.read_bytes() == again.read_bytes()


def test_a_cost_of_an_answer_that_was_not_kept_is_not_read(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """ADR 0162: a refused cost gives no margin, and its 'none' is no answer either."""
    runs = _three_runs(tmp_path, keep_answers, {("cost_of_revenue", _ALPHA): "refused"})

    periods = gross_margins_of_runs(*runs)

    assert [(period.cost, period.no_cost) for period in periods] == [(None, False)] * 5
    assert {period.margin(period.measure) for period in periods} == {NoMargin.MISSING}


def test_a_run_without_the_figure_or_with_a_file_of_days_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A run that did not ask for the figure has nothing to divide."""
    sold, cost, earned = _three_runs(tmp_path, keep_answers)

    with pytest.raises(Poc2Error):
        gross_margins_of_runs(sold, tmp_path / "nowhere", earned)
    # A file of days under the figure's name: no fiscal year of it.
    days = tmp_path / "days"
    rows = [["Alpha", _ALPHA, "2025-12-31", "read", "60", "", "", ""]]
    write_csv(days_file(days, "cost_of_revenue"), DAYS_HEADER, rows, Poc2Error)
    keep_answers(days)
    with pytest.raises(Poc2Error, match="has no fiscal year of cost of revenue"):
        gross_margins_of_runs(sold, days, earned)
