"""Tests for ``pyvalue.poc2.tax_rate``: a fiscal year's tax rate, or why it has none (ADR 0149).

The rule on made-up amounts and by properties, the fiscal years of two
figures paired, and the file. No test makes a request.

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
from pyvalue.poc2.output import DAYS_HEADER, PERIODS_HEADER, FigureRow, days_file
from pyvalue.poc2.tax_rate import (
    MOST,
    RATE_FILE,
    RATE_HEADER,
    NoRate,
    percent,
    rates_of_runs,
    tax_rate,
    write_rates,
    year_rates,
)

_ALPHA: str = "0000001001"
_BETA: str = "0000002002"

# Amounts as large as any company's, of either sign.
_AMOUNTS: st.SearchStrategy[int] = st.integers(min_value=-(10**13), max_value=10**13)


@pytest.mark.parametrize(
    ("pretax_income", "income_tax", "expected"),
    [
        # The six years of the record's example.
        (100, 25, Fraction(1, 4)),
        (-100, 10, NoRate.LOSS),
        (100, -10, NoRate.BENEFIT),
        (100, 60, NoRate.ABOVE),
        (100, 50, Fraction(1, 2)),
        (100, 0, Fraction(0)),
    ],
)
def test_the_rate_is_the_tax_over_the_pretax_income_or_a_reason(
    pretax_income: int, income_tax: int, expected: Fraction | NoRate
) -> None:
    """Decision 3 of ADR 0149, on its small example."""
    assert tax_rate(income_tax, pretax_income) == expected


def test_the_limit_is_half_and_a_year_on_it_keeps_its_rate() -> None:
    """The author's limit of 2026-12-29: above 50% there is no rate, at 50% there is."""
    assert Fraction(1, 2) == MOST
    assert tax_rate(500, 1_000) == Fraction(1, 2)
    assert tax_rate(501, 1_000) is NoRate.ABOVE
    # One unit in ten billion over the limit is over it: the fraction is exact.
    assert tax_rate(5_000_000_001, 10_000_000_000) is NoRate.ABOVE


def test_a_pretax_income_of_zero_is_a_loss() -> None:
    """Nothing is divided by zero, whatever the tax."""
    assert tax_rate(0, 0) is NoRate.LOSS
    assert tax_rate(10, 0) is NoRate.LOSS
    assert tax_rate(-10, 0) is NoRate.LOSS


def test_where_two_reasons_hold_the_first_is_said() -> None:
    """Missing before a loss, and a loss before a benefit."""
    assert tax_rate(None, 100) is NoRate.MISSING
    assert tax_rate(25, None) is NoRate.MISSING
    assert tax_rate(None, None) is NoRate.MISSING
    # A loss whose tax is missing is missing: the tax may yet be read.
    assert tax_rate(None, -100) is NoRate.MISSING
    # A benefit on a loss is a loss.
    assert tax_rate(-10, -100) is NoRate.LOSS
    assert list(NoRate) == [NoRate.MISSING, NoRate.LOSS, NoRate.BENEFIT, NoRate.ABOVE]


@given(income_tax=_AMOUNTS, pretax_income=_AMOUNTS)
def test_a_rate_is_from_zero_to_the_limit_and_gives_the_tax_back(
    income_tax: int, pretax_income: int
) -> None:
    """Every answer is a reason or a rate in range, and a rate is the exact ratio."""
    found = tax_rate(income_tax, pretax_income)

    usable = pretax_income > 0 and income_tax >= 0 and 2 * income_tax <= pretax_income
    assert isinstance(found, Fraction) == usable
    if isinstance(found, Fraction):
        assert 0 <= found <= MOST
        assert found * pretax_income == income_tax


@given(
    income_tax=_AMOUNTS,
    pretax_income=_AMOUNTS,
    times=st.integers(min_value=1, max_value=1_000_000),
)
def test_the_unit_the_amounts_are_in_does_not_change_the_answer(
    income_tax: int, pretax_income: int, times: int
) -> None:
    """Dollars or thousands of them: the rate and the reason are the same."""
    assert tax_rate(income_tax * times, pretax_income * times) == tax_rate(
        income_tax, pretax_income
    )


def _year(
    number: str,
    last_day: str,
    amount: int | None,
    *,
    company: str = "Alpha",
    state: str = "read",
    period: str = "fiscal_year",
    filing: str = "0001001001-26-010100",
) -> FigureRow:
    """One row of a figure of a period, a fiscal year unless told."""
    last = date.fromisoformat(last_day)
    return FigureRow(company, number, period, date(last.year, 1, 1), last, state, amount, filing)


def test_the_years_of_the_two_figures_are_paired_by_company_and_last_day() -> None:
    """Quarters and the twelve months are not years; a year is paired whatever the files' order."""
    pretax = [
        _year(_ALPHA, "2025-03-31", 30, period="quarter"),
        _year(_ALPHA, "2025-12-31", 100, filing="pretax-2025"),
        _year(_ALPHA, "2024-12-31", -100),
        _year(_ALPHA, "2025-12-31", 100, period="twelve_months"),
    ]
    tax = [
        _year(_ALPHA, "2024-12-31", 10),
        _year(_ALPHA, "2025-12-31", 25, filing="tax-2025"),
        _year(_ALPHA, "2025-12-31", 25, period="twelve_months"),
    ]

    rates = year_rates(pretax, tax)

    assert [(each.last_day, each.rate, each.reason) for each in rates] == [
        (date(2024, 12, 31), None, NoRate.LOSS),
        (date(2025, 12, 31), Fraction(1, 4), None),
    ]
    newest = rates[1]
    assert (newest.company, newest.number, newest.first_day) == ("Alpha", _ALPHA, date(2025, 1, 1))
    assert (newest.pretax_income, newest.income_tax) == (100, 25)
    assert (newest.pretax_filing, newest.tax_filing) == ("pretax-2025", "tax-2025")


def test_a_year_only_one_figure_has_is_kept_without_a_rate() -> None:
    """It is said, not dropped: `missing`, with the amount there is."""
    pretax = [_year(_ALPHA, "2025-12-31", 100)]
    tax = [_year(_ALPHA, "2024-12-31", 20), _year(_BETA, "2025-12-31", 5, company="Beta")]

    rates = year_rates(pretax, tax)

    assert [(each.company, each.last_day.year, each.reason) for each in rates] == [
        ("Alpha", 2024, NoRate.MISSING),
        ("Alpha", 2025, NoRate.MISSING),
        ("Beta", 2025, NoRate.MISSING),
    ]
    assert (rates[0].pretax_income, rates[0].income_tax) == (None, 20)
    assert (rates[0].pretax_filing, rates[0].tax_filing) == ("", "0001001001-26-010100")
    assert (rates[1].pretax_income, rates[1].income_tax) == (100, None)


def test_a_year_whose_amount_no_report_states_is_missing_and_no_tax_line_is_zero() -> None:
    """ADR 0148, decision 2: a statement without a tax line has a tax of zero, so a rate of 0%."""
    pretax = [_year(_ALPHA, "2024-12-31", 100), _year(_ALPHA, "2025-12-31", 100)]
    tax = [
        _year(_ALPHA, "2024-12-31", None, state="not_stated"),
        _year(_ALPHA, "2025-12-31", 0, state="none"),
    ]

    rates = year_rates(pretax, tax)

    assert [(each.rate, each.reason) for each in rates] == [
        (None, NoRate.MISSING),
        (Fraction(0), None),
    ]


def test_the_companies_stay_in_the_order_of_the_files_and_the_years_oldest_first() -> None:
    """Pretax income's companies first, then those only income tax has."""
    pretax = [
        _year(_BETA, "2025-12-31", 100, company="Beta"),
        _year(_BETA, "2024-12-31", 100, company="Beta"),
        _year(_ALPHA, "2025-12-31", 100),
    ]
    tax = [
        _year("0000003003", "2025-12-31", 20, company="Gamma"),
        _year(_ALPHA, "2025-12-31", 20),
        _year(_BETA, "2025-12-31", 20, company="Beta"),
        _year(_BETA, "2024-12-31", 20, company="Beta"),
    ]

    rates = year_rates(pretax, tax)

    assert [(each.company, each.last_day.year) for each in rates] == [
        ("Beta", 2024),
        ("Beta", 2025),
        ("Alpha", 2025),
        ("Gamma", 2025),
    ]


def test_a_fiscal_year_a_figure_has_twice_is_refused() -> None:
    """Which of two amounts is the year's cannot be told."""
    twice = [_year(_ALPHA, "2025-12-31", 100), _year(_ALPHA, "2025-12-31", 90)]

    with pytest.raises(Poc2Error, match="pretax income of Alpha has the fiscal year to 2025-12-31"):
        year_rates(twice, [])
    with pytest.raises(Poc2Error, match="income tax of Alpha has the fiscal year to 2025-12-31"):
        year_rates([], twice)


def test_a_rate_is_written_as_a_percentage_with_two_decimals() -> None:
    """Rounded on the fraction, half to even, so the text is the same everywhere."""
    assert percent(Fraction(1, 4)) == "25.00"
    assert percent(Fraction(0)) == "0.00"
    assert percent(Fraction(1, 2)) == "50.00"
    assert percent(Fraction(1, 3)) == "33.33"
    assert percent(Fraction(2, 300)) == "0.67"
    # 0.125% and 0.135% are each halfway: to the even hundredth.
    assert percent(Fraction(1, 800)) == "0.12"
    assert percent(Fraction(27, 20_000)) == "0.14"


def _period(
    number: str, period: str, last_day: str, state: str, amount: str, filing: str = ""
) -> list[str]:
    """One row of a run's file of a figure of a period."""
    first_day = f"{last_day[:4]}-01-01"
    return ["Alpha", number, period, first_day, last_day, state, "printed", amount, "", filing, ""]


def _runs(tmp_path: Path, keep: Callable[..., None]) -> tuple[Path, Path]:
    """Two runs, one with pretax income and one with income tax, for three years of Alpha."""
    pretax_run, tax_run = tmp_path / "pretax", tmp_path / "tax"
    write_csv(
        days_file(pretax_run, "pretax_income"),
        PERIODS_HEADER,
        [
            _period(_ALPHA, "quarter", "2025-03-31", "read", "30"),
            _period(_ALPHA, "fiscal_year", "2023-12-31", "read", "-100", "report-2023"),
            _period(_ALPHA, "fiscal_year", "2024-12-31", "read", "300", "report-2024"),
            _period(_ALPHA, "fiscal_year", "2025-12-31", "read", "100", "report-2025"),
        ],
        Poc2Error,
    )
    write_csv(
        days_file(tax_run, "income_tax"),
        PERIODS_HEADER,
        [
            _period(_ALPHA, "fiscal_year", "2023-12-31", "read", "10", "report-2023"),
            _period(_ALPHA, "fiscal_year", "2024-12-31", "read", "100", "report-2025"),
            _period(_ALPHA, "fiscal_year", "2025-12-31", "read", "60", "report-2025"),
        ],
        Poc2Error,
    )
    keep(pretax_run)
    keep(tax_run)
    return pretax_run, tax_run


def test_the_rates_are_worked_out_from_the_files_of_two_runs(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """Each figure from its own run, and one row a fiscal year in the file."""
    pretax_run, tax_run = _runs(tmp_path, keep_answers)

    rates = rates_of_runs(pretax_run, tax_run)
    path = write_rates(tmp_path / "worked" / "first", rates)

    assert path == tmp_path / "worked" / "first" / RATE_FILE
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(RATE_HEADER),
        f"Alpha,{_ALPHA},2023-01-01,2023-12-31,-100,10,,loss,report-2023,report-2023",
        f"Alpha,{_ALPHA},2024-01-01,2024-12-31,300,100,33.33,,report-2024,report-2025",
        f"Alpha,{_ALPHA},2025-01-01,2025-12-31,100,60,,above,report-2025,report-2025",
    ]


def test_the_same_runs_give_the_same_bytes(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A fixed input gives a bit-identical file, run after run."""
    pretax_run, tax_run = _runs(tmp_path, keep_answers)

    first = write_rates(tmp_path / "one", rates_of_runs(pretax_run, tax_run))
    second = write_rates(tmp_path / "two", rates_of_runs(pretax_run, tax_run))

    assert first.read_bytes() == second.read_bytes()


def test_a_run_without_the_figure_or_without_a_fiscal_year_of_it_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A run that did not ask for the figure, and a file that is one of days."""
    pretax_run, tax_run = _runs(tmp_path, keep_answers)

    with pytest.raises(Poc2Error, match="cannot read the run's figures"):
        rates_of_runs(tmp_path / "nowhere", tax_run)
    # The run of pretax income holds no income tax.
    with pytest.raises(Poc2Error, match="cannot read the run's figures"):
        rates_of_runs(pretax_run, pretax_run)

    of_days = tmp_path / "of_days"
    write_csv(
        days_file(of_days, "income_tax"),
        DAYS_HEADER,
        [["Alpha", _ALPHA, "2025-12-31", "read", "20", "", "", ""]],
        Poc2Error,
    )
    with pytest.raises(Poc2Error, match="has no fiscal year of income tax"):
        rates_of_runs(pretax_run, of_days)
