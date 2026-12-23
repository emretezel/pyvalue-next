"""The 72 gates still open at 25 US companies that are not young (2026-12-23).

After the run on every US company and the fix of its most common reason
(ADR 0092), 72 gates stayed open at 25 companies with ten closed fiscal
years. Each test here is one of the shapes found, with the company it was
found at and its amounts in millions, made small:

- **AutoZone, ResMed.** A later report gives the first half of a year as a
  difference a little off the half the second quarter's report printed, so
  the first quarter has no row of its own and the four newest quarters
  cannot be formed. The twelve months are the fiscal year plus this year to
  date less the same stretch of the year before (ADR 0095).
- **West Pharmaceutical.** Interest expense of 5 for the year and 7 for its
  first nine months: no fourth quarter, so no four quarters. The same sum
  gives the twelve months, and the negative quarter is a doubt that "right
  as loaded" settles (ADR 0099).
- **Comfort Systems.** Its report of the first quarter of 2026 tags the
  first quarter of 2025 as the whole year 2025, and the newer report won.
  The column is told by its amounts and not read (ADR 0096). Axon's report
  of a third quarter states three years again with amounts of its own, and
  is read as before.
- **Fox, Evergy.** The first yearly report shows three years of income and
  two balance sheets. The equity and the cash of the oldest year's last day
  are in its statements of equity and of cash flows, and are read from
  there (ADR 0097).
- **Disney.** A newer yearly report types an older year's interest expense
  negative. A row that turns the sign for that year left the older report's
  amount negative, which nothing reads; it is no problem (ADR 0098).
- **Booking.** It printed a cost of revenues to 2017 and none since. Its
  ten years are read by the operating margin (ADR 0100).

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

import pytest

from pyvalue.poc.cases import GateState, scorecard
from pyvalue.poc.checks import Problem, ProblemKind, check
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Loaded, load
from pyvalue.poc.mapping import PlainMapping, Reading, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_REVENUE: str = "us-gaap:Revenues"
_COST: str = "us-gaap:CostOfRevenue"
_GROSS: str = "us-gaap:GrossProfit"
_OPERATING: str = "us-gaap:OperatingIncomeLoss"
_INTEREST: str = "us-gaap:InterestExpense"
_PRETAX: str = "us-gaap:PretaxIncome"
_TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
_NET: str = "us-gaap:ProfitLoss"
_CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_ASSETS: str = "us-gaap:Assets"
_CASH: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
_SHORT_DEBT: str = "us-gaap:DebtCurrent"
_LONG_DEBT: str = "us-gaap:LongTermDebtNoncurrent"
_EQUITY: str = "us-gaap:StockholdersEquity"
# Two lines a note states for a year, which no column of a quarter holds.
_GOODWILL: str = "us-gaap:GoodwillAcquiredDuringPeriod"
_ADDITIONS: str = "us-gaap:SegmentExpenditureAdditionToLongLivedAssets"
# A total of cash with restricted cash, which only the cash-flow statement prints.
_CASH_WITH_RESTRICTED: str = "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"


def _state(
    filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow] = ()
) -> tuple[Loaded, tuple[Problem, ...], dict[str, GateState]]:
    """Load and check a company, and return its figures, its problems and its gates by name."""
    loaded = load(filings, mapping, rows)
    problems = check(filings, loaded, mapping, rows)
    gates = {state.gate.key: state for state in scorecard(loaded, problems, rows)}
    return loaded, problems, gates


def _about(problems: Sequence[Problem], figure: Figure) -> list[Problem]:
    """The problems about one figure."""
    return [problem for problem in problems if problem.figure is figure]


def _amount(loaded: Loaded, figure: Figure, year: int) -> int | None:
    """A figure's amount for a calendar year, in millions; None where it has none."""
    for each in loaded.closed:
        if each.last_day == date(year, 12, 31):
            amount = loaded.in_year(figure, each)
            return None if amount is None else amount.value // _M
    return None


# --- The twelve months from the years to date (ADR 0095) ----------------------------------------


@pytest.mark.regression
def test_twelve_months_are_formed_where_a_later_report_states_a_half_year_again(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """ResMed and AutoZone: the first quarter has no row, and the twelve months are there."""
    first_quarter, half, third_quarter, whole = (
        poc_year(2025, {_REVENUE: (100, 210, 330, 460)})[index] for index in range(4)
    )
    # The third quarter's report prints nine months of 332 and a quarter of
    # 120: a first half of 212, where the second quarter's report printed 210.
    restating = poc_report(
        "10-Q",
        date(2025, 11, 1),
        {
            (date(2025, 1, 1), date(2025, 9, 30)): {_REVENUE: 332},
            (date(2025, 7, 1), date(2025, 9, 30)): {_REVENUE: 120},
        },
    )
    # The newest report prints its quarter beside the same quarter a year before.
    newest = poc_report(
        "10-Q",
        date(2026, 5, 1),
        {
            (date(2026, 1, 1), date(2026, 3, 31)): {_REVENUE: 125},
            (date(2025, 1, 1), date(2025, 3, 31)): {_REVENUE: 100},
        },
    )
    filings = poc_filings([first_quarter, half, restating, whole, newest])

    loaded, problems, _ = _state(filings, poc_mapping)

    # The first half is one row, so the four newest quarters cannot be cut.
    assert [(row.first_day, row.last_day) for row in loaded.rows[Figure.REVENUE]][0] == (
        date(2025, 1, 1),
        date(2025, 6, 30),
    )
    assert loaded.four_quarters(Figure.REVENUE) is None
    # The fiscal year, plus this year to date, less the same stretch a year before.
    twelve_months = loaded.trailing(Figure.REVENUE)
    assert twelve_months is not None
    assert twelve_months.value == (460 + 125 - 100) * _M
    assert (twelve_months.rows[0].first_day, twelve_months.rows[-1].last_day) == (
        date(2025, 4, 1),
        date(2026, 3, 31),
    )
    assert not [problem for problem in problems if problem.figure is Figure.REVENUE]


@pytest.mark.regression
def test_a_year_below_its_nine_months_gives_twelve_months_and_a_doubt_that_can_be_settled(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """West Pharmaceutical: interest of 5 for the year, net of what it capitalised, and 7 before."""
    steady = {_OPERATING: (20, 40, 60, 80)}
    filings = poc_filings(
        [
            *poc_year(2025, {**steady, _INTEREST: (2, 5, 7, 5)}),
            *poc_year(2026, {**steady, _INTEREST: (2, 4, 6, 8)})[:3],
        ]
    )

    loaded, problems, gates = _state(filings, poc_mapping)

    assert loaded.four_quarters(Figure.INTEREST_EXPENSE) is None
    twelve_months = loaded.trailing(Figure.INTEREST_EXPENSE)
    assert twelve_months is not None and twelve_months.value == (5 + 6 - 7) * _M
    # The quarter is a doubt, asked because the twelve months hold it.
    assert [
        (problem.kind, problem.first_day, problem.amount, problem.asked)
        for problem in _about(problems, Figure.INTEREST_EXPENSE)
    ] == [(ProblemKind.NEGATIVE_QUARTER, date(2025, 10, 1), -2 * _M, True)]
    assert gates["debt_service"].why == (
        "interest_expense is negative_quarter for the period to 2025-12-31"
    )

    # The agent looked: both reports print the line, on two bases.
    settled = [
        AgentRow(
            Figure.INTEREST_EXPENSE, RowKind.AS_LOADED, (), date(2025, 12, 31), date(2025, 12, 31)
        )
    ]
    _, problems, gates = _state(filings, poc_mapping, settled)
    assert _about(problems, Figure.INTEREST_EXPENSE) == []
    assert gates["debt_service"].ready
    # The twelve months, not the fiscal year in their place.
    assert gates["debt_service"].from_fiscal_year == ()


@pytest.mark.regression
def test_a_figure_worked_out_follows_its_inputs_into_the_twelve_months(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Gross profit is revenue less a cost of revenue whose twelve months are formed that way."""
    first_quarter, half, _, whole = poc_year(
        2025, {_REVENUE: (100, 200, 300, 400), _COST: (60, 120, 180, 240)}
    )
    restating = poc_report(
        "10-Q",
        date(2025, 11, 1),
        {
            (date(2025, 1, 1), date(2025, 9, 30)): {_REVENUE: 300, _COST: 182},
            (date(2025, 7, 1), date(2025, 9, 30)): {_REVENUE: 100, _COST: 60},
        },
    )
    newest = poc_report(
        "10-Q",
        date(2026, 5, 1),
        {
            (date(2026, 1, 1), date(2026, 3, 31)): {_REVENUE: 110, _COST: 66},
            (date(2025, 1, 1), date(2025, 3, 31)): {_REVENUE: 100, _COST: 60},
        },
    )
    loaded, _, _ = _state(poc_filings([first_quarter, half, restating, whole, newest]), poc_mapping)

    assert loaded.four_quarters(Figure.COST_OF_REVENUE) is None
    cost = loaded.trailing(Figure.COST_OF_REVENUE)
    gross = loaded.trailing(Figure.GROSS_PROFIT)
    assert cost is not None and cost.value == (240 + 66 - 60) * _M
    assert gross is not None and gross.worked_out
    assert gross.value == (410 - 246) * _M


# --- A quarter tagged as a year (ADR 0096) ------------------------------------------------------

_FIVE_LINES: dict[str, tuple[int, int]] = {
    # tag: (the first quarter of 2025, the year 2025)
    _REVENUE: (1831, 9102),
    _COST: (1428, 6906),
    _GROSS: (403, 2196),
    _OPERATING: (209, 1315),
    _PRETAX: (208, 1293),
    _TAX: (45, 290),
    _NET: (163, 1003),
}


def _yearly_2025(poc_report: PocReport) -> Report:
    """Alpha's yearly report of 2025, with seven lines."""
    return poc_report(
        "10-K",
        date(2026, 2, 19),
        {
            (date(2025, 1, 1), date(2025, 12, 31)): {
                tag: year for tag, (_, year) in _FIVE_LINES.items()
            }
        },
    )


@pytest.mark.regression
def test_a_quarter_that_a_quarterly_report_tags_as_the_year_is_not_read(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Comfort Systems, 2025: revenue of 9,102 for the year, and the quarter's 1,831 tagged so."""
    quarter = {tag: first for tag, (first, _) in _FIVE_LINES.items()}
    newest = poc_report(
        "10-Q",
        date(2026, 4, 23),
        {
            (date(2026, 1, 1), date(2026, 3, 31)): {
                tag: first + 5 for tag, first in quarter.items()
            },
            (date(2025, 1, 1), date(2025, 3, 31)): quarter,
            # The same column once more, under the whole year, beside two
            # amounts of a note that are the year's own: the column is told
            # by the lines both periods have.
            (date(2025, 1, 1), date(2025, 12, 31)): {**quarter, _GOODWILL: 150, _ADDITIONS: 22},
        },
    )
    loaded, _, _ = _state(poc_filings([_yearly_2025(poc_report), newest]), poc_mapping)

    assert _amount(loaded, Figure.REVENUE, 2025) == 9102
    assert _amount(loaded, Figure.OPERATING_INCOME, 2025) == 1315
    # And the twelve months are the year, plus the new quarter, less the old.
    twelve_months = loaded.trailing(Figure.REVENUE)
    assert twelve_months is not None and twelve_months.value == (9102 + 1836 - 1831) * _M


@pytest.mark.regression
def test_a_year_that_a_quarterly_report_states_again_with_its_own_amounts_is_read(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Axon's report of a third quarter revises earlier years: the newer report wins, as before."""
    revised = {tag: year + 3 for tag, (_, year) in _FIVE_LINES.items()}
    newest = poc_report(
        "10-Q",
        date(2026, 4, 23),
        {
            (date(2026, 1, 1), date(2026, 3, 31)): {
                tag: first for tag, (first, _) in _FIVE_LINES.items()
            },
            (date(2025, 1, 1), date(2025, 12, 31)): revised,
        },
    )
    loaded, _, _ = _state(poc_filings([_yearly_2025(poc_report), newest]), poc_mapping)

    assert _amount(loaded, Figure.REVENUE, 2025) == 9105


# --- A balance beside the balance sheet (ADR 0097) ----------------------------------------------


def _first_yearly_report(
    poc_report: PocReport, *, beside: dict[str, int], off_the_sheet: dict[str, int] | None = None
) -> Report:
    """Alpha's first yearly report: three years of income, two balance sheets.

    ``beside`` is what it states for the last day of 2016 all the same, of
    the lines its balance sheet shows, as a statement of equity does.
    ``off_the_sheet`` is what it states for that day of a line no balance
    sheet shows, as a cash-flow statement states cash with restricted cash.
    """
    sheet = {_ASSETS: 900, _CASH: 100, _SHORT_DEBT: 50, _LONG_DEBT: 200, _EQUITY: 500}
    return poc_report(
        "10-K",
        date(2019, 2, 1),
        {
            **{
                (date(year, 1, 1), date(year, 12, 31)): {_REVENUE: 400, _OPERATING: 80}
                for year in (2016, 2017, 2018)
            },
            (None, date(2017, 12, 31)): sheet,
            (None, date(2018, 12, 31)): sheet,
            (None, date(2016, 12, 31)): beside,
        },
        notes={(None, date(2016, 12, 31)): off_the_sheet or {}},
    )


@pytest.mark.regression
def test_the_equity_of_the_oldest_year_is_read_from_beside_the_balance_sheet(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Fox, 30 June 2017: its statement of equity opens with the equity of that day."""
    report = _first_yearly_report(poc_report, beside={_EQUITY: 450, _CASH: 19})
    loaded, _, _ = _state(poc_filings([report]), poc_mapping)

    assert report.days_beside == {date(2015, 12, 31), date(2016, 12, 31)}
    assert _amount(loaded, Figure.EQUITY, 2016) == 450
    assert _amount(loaded, Figure.CASH, 2016) == 19
    # What the report does not state for that day stays absent: it is not zero.
    assert _amount(loaded, Figure.TOTAL_DEBT, 2016) is None


@pytest.mark.regression
def test_a_line_no_balance_sheet_shows_is_not_read_for_such_a_day_but_a_row_reads_it(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Bloom Energy: the cash-flow statement's cash holds restricted cash, 218 where cash is 157."""
    report = _first_yearly_report(
        poc_report, beside={_EQUITY: 450}, off_the_sheet={_CASH_WITH_RESTRICTED: 218}
    )
    mapping = {
        **poc_mapping,
        Figure.CASH: (*poc_mapping[Figure.CASH], Reading((Term(_CASH_WITH_RESTRICTED, 1),))),
    }
    filings = poc_filings([report])

    loaded, _, _ = _state(filings, mapping)
    assert _amount(loaded, Figure.CASH, 2016) is None

    # The agent may decide that the line serves: its row is read as written.
    row = AgentRow(
        Figure.CASH,
        RowKind.READ_AS,
        (Term(_CASH_WITH_RESTRICTED, 1),),
        date(2016, 12, 31),
        date(2016, 12, 31),
    )
    loaded, _, _ = _state(filings, mapping, [row])
    assert _amount(loaded, Figure.CASH, 2016) == 218


@pytest.mark.regression
def test_what_a_balance_sheet_prints_is_never_replaced_from_beside_a_later_one(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Fortinet, 2018: a later statement of equity opens with 1,026, the sheet printed 1,010."""
    first = _first_yearly_report(poc_report, beside={_EQUITY: 450})
    sheet = {_ASSETS: 900, _CASH: 100, _SHORT_DEBT: 50, _LONG_DEBT: 200, _EQUITY: 500}
    # The next yearly report: balance sheets of 2018 and 2019, and an opening
    # balance for 2017 that a new accounting rule adjusted.
    second = poc_report(
        "10-K",
        date(2020, 2, 1),
        {
            **{
                (date(year, 1, 1), date(year, 12, 31)): {_REVENUE: 400, _OPERATING: 80}
                for year in (2017, 2018, 2019)
            },
            (None, date(2018, 12, 31)): sheet,
            (None, date(2019, 12, 31)): sheet,
            (None, date(2017, 12, 31)): {_EQUITY: 515},
        },
    )
    loaded, _, _ = _state(poc_filings([first, second]), poc_mapping)

    assert _amount(loaded, Figure.EQUITY, 2017) == 500
    assert _amount(loaded, Figure.EQUITY, 2016) == 450


# --- A negative amount a newer report states again (ADR 0098) -----------------------------------


@pytest.mark.regression
def test_a_sign_turned_for_one_year_leaves_no_problem_in_the_older_report(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Disney: the yearly reports since fiscal 2023 type interest expense of 2021 on negative."""

    def yearly(year: int, interest: dict[int, int]) -> Report:
        return poc_report(
            "10-K",
            date(year + 1, 2, 1),
            {
                (date(each, 1, 1), date(each, 12, 31)): {_OPERATING: 80, _INTEREST: amount}
                for each, amount in interest.items()
            },
        )

    filings = poc_filings(
        [
            yearly(2021, {2021: 15}),
            yearly(2022, {2021: 15, 2022: 16}),
            # From here the company types the line with a minus.
            yearly(2023, {2021: -15, 2022: -16, 2023: -19}),
        ]
    )

    def impossible(problems: Sequence[Problem]) -> set[int]:
        return {
            problem.last_day.year for problem in problems if problem.kind is ProblemKind.IMPOSSIBLE
        }

    _, problems, _ = _state(filings, poc_mapping)
    assert impossible(problems) == {2021, 2022, 2023}

    # One row for each year the newest report types negative. The older
    # reports' amounts of 2021 and 2022 turn negative with it, and are read
    # by nothing.
    turned = [
        AgentRow(
            Figure.INTEREST_EXPENSE,
            RowKind.READ_AS,
            (Term(_INTEREST, -1),),
            date(year, 12, 31),
            date(year, 12, 31),
        )
        for year in (2021, 2022, 2023)
    ]
    loaded, problems, _ = _state(filings, poc_mapping, turned)
    assert impossible(problems) == set()
    assert [_amount(loaded, Figure.INTEREST_EXPENSE, year) for year in (2021, 2022, 2023)] == [
        15,
        16,
        19,
    ]


# --- Gross profit printed in some years only (ADR 0100) -----------------------------------------


@pytest.mark.regression
def test_the_gross_margin_gates_read_the_operating_margin_where_some_years_print_no_cost(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Booking: a cost of revenues to 2017, none since; the ten years are read one way."""
    reports: list[Report] = []
    for year in range(2016, 2026):
        flows = {_REVENUE: (100, 200, 300, 400), _OPERATING: (20, 40, 60, 80)}
        if year <= 2017:
            flows[_COST] = (60, 120, 180, 240)
        reports.extend(poc_year(year, flows))
    filings = poc_filings(reports)

    _, _, gates = _state(filings, poc_mapping)
    assert (
        gates["gross_margin_steadiness"].why == "no gross profit for the fiscal year to 2018-12-31"
    )

    # The agent's answer: no gross profit is printed from 2018 on.
    answered = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED, (), date(2018, 1, 1))]
    _, _, gates = _state(filings, poc_mapping, answered)
    assert gates["gross_margin_steadiness"].ready
    assert gates["gross_margin"].ready

    # A year with neither an amount nor the answer keeps the gate open.
    in_part = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED, (), date(2019, 1, 1))]
    _, _, gates = _state(filings, poc_mapping, in_part)
    assert (
        gates["gross_margin_steadiness"].why == "no gross profit for the fiscal year to 2018-12-31"
    )
