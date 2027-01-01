"""Tests for ``pyvalue.poc.load``: one company's figures, one row per quarter.

The reports are Alpha Corp's, made up by hand (``tests/conftest.py``). Each
prints its year to date, so the quarters are made by subtraction, as from a
cash-flow statement.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.db import FoundAs
from pyvalue.poc.filings import CompanyFilings, Report, as_read
from pyvalue.poc.load import Negative, load, tagged_amount
from pyvalue.poc.mapping import PlainMapping, Reading, Term, packaged_plain_mapping
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.sources.xbrl import SHARES
from pyvalue.statements.figures import Figure
from pyvalue.statements.periods import Row

type PocReport = Callable[..., Report]
type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_REVENUE: str = "us-gaap:Revenues"
_COST: str = "us-gaap:CostOfRevenue"
_INTEREST: str = "us-gaap:InterestExpense"
_DEPRECIATION: str = "us-gaap:Depreciation"
_AMORTIZATION: str = "us-gaap:AmortizationOfIntangibleAssets"
_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
_CASH: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
_SHORT_DEBT: str = "us-gaap:DebtCurrent"
_COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
_LONG_DEBT: str = "us-gaap:LongTermDebtNoncurrent"


def _millions(rows: Sequence[Row]) -> list[int]:
    """Return rows' amounts in millions."""
    return [row.value // _M for row in rows]


def test_quarters_are_made_from_the_years_to_date(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """ADR 0068's example: 100, 210, 300 and 420 to date are 100, 110, 90 and 120."""
    loaded = load(poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)})), poc_mapping)

    rows = loaded.rows[Figure.REVENUE]
    assert [(row.first_day, row.last_day, row.value // _M) for row in rows] == [
        (date(2025, 1, 1), date(2025, 3, 31), 100),
        (date(2025, 4, 1), date(2025, 6, 30), 110),
        (date(2025, 7, 1), date(2025, 9, 30), 90),
        (date(2025, 10, 1), date(2025, 12, 31), 120),
    ]
    # The first quarter is printed; the others are differences.
    assert [row.found_as for row in rows] == [FoundAs.STATED, *[FoundAs.SUBTRACTED] * 3]


def test_a_fiscal_year_is_the_sum_of_its_quarters(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """No year to date is stored, so the year is a plain sum."""
    loaded = load(poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)})), poc_mapping)

    (year,) = loaded.closed
    amount = loaded.in_year(Figure.REVENUE, year)
    assert amount is not None
    assert amount.value == 420 * _M
    assert len(amount.rows) == 4


def test_the_trailing_twelve_months_are_the_newest_four_quarters(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """After the next first quarter of 130: 110 + 90 + 120 + 130 = 450."""
    reports = poc_year(2025, {_REVENUE: (100, 210, 300, 420)})
    reports.append(
        poc_report(
            "10-Q", date(2026, 4, 1), {(date(2026, 1, 1), date(2026, 3, 31)): {_REVENUE: 130}}
        )
    )

    loaded = load(poc_filings(reports), poc_mapping)

    assert loaded.as_of == date(2026, 3, 31)
    trailing = loaded.trailing(Figure.REVENUE)
    assert trailing is not None
    assert trailing.value == 450 * _M
    assert trailing.rows[0].first_day == date(2025, 4, 1)
    assert loaded.trailing_first_day() == date(2025, 4, 1)
    # The running year has no end yet, and is no closed year.
    assert loaded.years[-1].last_day is None
    assert len(loaded.closed) == 1


def test_a_figure_without_its_newest_quarter_has_no_trailing_twelve_months(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A quarter nobody states is not zero: three quarters are not twelve months."""
    reports = poc_year(2025, {_REVENUE: (100, 210, 300, 420), _INTEREST: (2, 4, 6, 8)})
    reports.append(
        poc_report(
            "10-Q", date(2026, 4, 1), {(date(2026, 1, 1), date(2026, 3, 31)): {_REVENUE: 130}}
        )
    )

    loaded = load(poc_filings(reports), poc_mapping)

    assert loaded.trailing(Figure.INTEREST_EXPENSE) is None
    assert loaded.trailing(Figure.REVENUE) is not None


def test_a_figure_stated_by_year_only_is_one_row_of_a_year(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Interest a company gives once a year: the year, and the newest twelve months at its end."""
    reports = poc_year(2025, {_REVENUE: (100, 210, 300, 420)})
    yearly = reports.pop()
    reports.append(
        poc_report(
            "10-K",
            yearly.printed.report.filed_on,
            {(date(2025, 1, 1), date(2025, 12, 31)): {_REVENUE: 420, _INTEREST: 8}},
        )
    )

    loaded = load(poc_filings(reports), poc_mapping)

    (row,) = loaded.rows[Figure.INTEREST_EXPENSE]
    assert (row.first_day, row.last_day, row.value) == (
        date(2025, 1, 1),
        date(2025, 12, 31),
        8 * _M,
    )
    trailing = loaded.trailing(Figure.INTEREST_EXPENSE)
    assert trailing is not None
    assert trailing.value == 8 * _M


def test_a_year_a_newer_report_restates_takes_the_newer_amount(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The newer report wins (ADR 0050); it does not split the year, so the year is one row."""
    reports = poc_year(2025, {_REVENUE: (100, 210, 300, 420)})
    reports.append(
        poc_report(
            "10-K",
            date(2027, 1, 1),
            {
                (date(2026, 1, 1), date(2026, 12, 31)): {_REVENUE: 500},
                (date(2025, 1, 1), date(2025, 12, 31)): {_REVENUE: 430},
            },
        )
    )

    loaded = load(poc_filings(reports), poc_mapping)

    year_2025 = loaded.closed[0]
    amount = loaded.in_year(Figure.REVENUE, year_2025)
    assert amount is not None
    assert amount.value == 430 * _M
    assert len(amount.rows) == 1


def test_a_balance_is_stored_on_each_quarters_last_day(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The state on a day: the newest is what the trailing gates read."""
    reports = poc_year(2025, {_REVENUE: (100, 210, 300, 420)}, balance={_CASH: (50, 60, 70, 80)})

    loaded = load(poc_filings(reports), poc_mapping)

    assert [(row.first_day, row.last_day, row.value // _M) for row in loaded.rows[Figure.CASH]] == [
        (None, date(2025, 3, 31), 50),
        (None, date(2025, 6, 30), 60),
        (None, date(2025, 9, 30), 70),
        (None, date(2025, 12, 31), 80),
    ]
    assert loaded.balance_day == date(2025, 12, 31)
    newest = loaded.trailing(Figure.CASH)
    in_year = loaded.in_year(Figure.CASH, loaded.closed[0])
    assert newest is not None and in_year is not None
    assert newest.value == in_year.value == 80 * _M


def test_a_way_with_several_tags_counts_only_with_enough_of_them(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Depreciation and amortisation together; depreciation alone by the next way."""
    both = load(
        poc_filings(poc_year(2025, {_DEPRECIATION: (3, 6, 9, 12), _AMORTIZATION: (1, 2, 3, 4)})),
        poc_mapping,
    )
    alone = load(poc_filings(poc_year(2025, {_DEPRECIATION: (3, 6, 9, 12)})), poc_mapping)
    only_amortization = load(
        poc_filings(poc_year(2025, {_AMORTIZATION: (1, 2, 3, 4)})), poc_mapping
    )

    assert _millions(both.rows[Figure.DEPRECIATION_AMORTIZATION]) == [4, 4, 4, 4]
    assert _millions(alone.rows[Figure.DEPRECIATION_AMORTIZATION]) == [3, 3, 3, 3]
    # Amortisation alone is not depreciation and amortisation: no way reads it.
    assert Figure.DEPRECIATION_AMORTIZATION not in only_amortization.rows


def test_lines_a_company_may_print_apart_are_added_where_they_are_there(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Short-term debt: the current part of debt, commercial paper, or both."""
    reports = poc_year(
        2025,
        {_REVENUE: (100, 210, 300, 420)},
        balance={_SHORT_DEBT: (10, 10, 10, 10), _COMMERCIAL_PAPER: (5, 5, 5, 5)},
    )

    loaded = load(poc_filings(reports), poc_mapping)

    assert _millions(loaded.rows[Figure.SHORT_TERM_DEBT]) == [15, 15, 15, 15]
    assert loaded.rows[Figure.SHORT_TERM_DEBT][0].found_as is FoundAs.SUM_OF_PARTS


def test_a_companys_own_tag_is_read_under_any_prefix(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """A company whose prefix changed states one line under two names."""
    mapping: PlainMapping = {Figure.REVENUE: (Reading((Term("alph:Sales", 1),)),)}
    reports = [
        poc_report(
            "10-K", date(2025, 2, 1), {(date(2024, 1, 1), date(2024, 12, 31)): {"alph:Sales": 400}}
        ),
        poc_report(
            "10-K", date(2026, 2, 1), {(date(2025, 1, 1), date(2025, 12, 31)): {"alpha:Sales": 420}}
        ),
    ]

    loaded = load(poc_filings(reports), mapping)

    assert _millions(loaded.rows[Figure.REVENUE]) == [400, 420]


def test_what_no_tag_states_is_worked_out(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Gross profit by quarter, and the debt total on each day (ADR 0049)."""
    reports = poc_year(
        2025,
        {_REVENUE: (100, 210, 300, 420), _COST: (60, 126, 180, 252)},
        balance={_SHORT_DEBT: (10, 10, 10, 10), _LONG_DEBT: (90, 90, 90, 90)},
    )

    loaded = load(poc_filings(reports), poc_mapping)

    assert _millions(loaded.rows[Figure.GROSS_PROFIT]) == [40, 44, 36, 48]
    assert {row.found_as for row in loaded.rows[Figure.GROSS_PROFIT]} == {FoundAs.WORKED_OUT}
    assert _millions(loaded.rows[Figure.TOTAL_DEBT]) == [100, 100, 100, 100]
    amount = loaded.in_year(Figure.GROSS_PROFIT, loaded.closed[0])
    assert amount is not None and amount.worked_out


def test_every_amount_names_the_fact_and_the_report_it_rests_on(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A subtracted quarter rests on the two years to date, each from its report."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)}))

    loaded = load(filings, poc_mapping)

    second_quarter = loaded.rows[Figure.REVENUE][1]
    sources = [loaded.sources[fact] for fact in second_quarter.facts]
    facts = [source.fact for source in sources if source.fact is not None]
    assert {source.written for source in sources} == {_REVENUE}
    assert sorted(fact.value // _M for fact in facts) == [100, 210]
    assert sorted(source.report for source in sources) == [0, 1]


# --- The newest period a gate reads (ADR 0092) --------------------------------------------------


def test_the_newest_period_is_the_twelve_months_or_the_newest_fiscal_year(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A line printed once a year has no newer amount than its last fiscal year."""
    reports = [
        *poc_year(2025, {_REVENUE: (100, 210, 300, 420), _CAPEX: (5, 10, 15, 20)}),
        # The first quarter of 2026 prints revenue and no capital expenditure.
        poc_report(
            "10-Q", date(2026, 4, 1), {(date(2026, 1, 1), date(2026, 3, 31)): {_REVENUE: 130}}
        ),
    ]

    loaded = load(poc_filings(reports), poc_mapping)

    # Revenue makes twelve months: three quarters of 2025 and one of 2026.
    revenue = loaded.newest(Figure.REVENUE)
    assert revenue is not None and revenue.value == 450 * _M
    assert revenue == loaded.trailing(Figure.REVENUE)
    # Capital expenditure does not, and is read for the year 2025.
    assert loaded.trailing(Figure.CAPITAL_EXPENDITURE) is None
    capex = loaded.newest(Figure.CAPITAL_EXPENDITURE)
    assert capex is not None and capex.value == 20 * _M
    assert capex == loaded.in_year(Figure.CAPITAL_EXPENDITURE, loaded.closed[-1])


def test_the_newest_period_has_no_amount_where_the_fiscal_year_has_none_either(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Nothing is made up: a figure no year states stays absent, and so does a balance."""
    reports = [
        *poc_year(2025, {_REVENUE: (100, 210, 300, 420)}, balance={_CASH: (50, 55, 60, 65)}),
        poc_report(
            "10-Q", date(2026, 4, 1), {(date(2026, 1, 1), date(2026, 3, 31)): {_REVENUE: 130}}
        ),
    ]

    loaded = load(poc_filings(reports), poc_mapping)

    assert loaded.newest(Figure.CAPITAL_EXPENDITURE) is None
    # A balance is a state on one day. Cash was last printed at the end of
    # 2025, which is the newest day any balance has, so it is read there.
    cash = loaded.newest(Figure.CASH)
    assert cash is not None and cash.value == 65 * _M
    assert loaded.newest(Figure.TOTAL_DEBT) is None


def test_before_the_first_yearly_report_there_is_no_fiscal_year_to_read(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A company with one quarterly report has neither twelve months nor a closed year."""
    report = poc_report(
        "10-Q", date(2026, 4, 1), {(date(2026, 1, 1), date(2026, 3, 31)): {_REVENUE: 130}}
    )

    assert load(poc_filings([report]), poc_mapping).newest(Figure.REVENUE) is None


# --- EBIT where interest income is answered not printed (ADR 0093) ------------------------------

_PRETAX: str = "us-gaap:PretaxIncome"
_INTEREST_INCOME: str = "us-gaap:InvestmentIncomeInterest"

# A company that prints pretax income and interest expense, no operating
# line and no interest income, to date by quarter.
_NO_OPERATING_LINE: dict[str, tuple[int, int, int, int]] = {
    _PRETAX: (18, 36, 54, 72),
    _INTEREST: (2, 4, 6, 8),
}
_NO_INTEREST_INCOME: AgentRow = AgentRow(Figure.INTEREST_INCOME, RowKind.NOT_PRINTED)


def test_ebit_is_not_worked_out_while_interest_income_is_only_absent(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A line a report leaves out is not none: until the agent has looked, there is no EBIT."""
    loaded = load(poc_filings(poc_year(2025, _NO_OPERATING_LINE)), poc_mapping)

    assert Figure.EBIT not in loaded.rows


def test_ebit_is_pretax_income_plus_interest_expense_where_no_interest_income_is_printed(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """HCA, MasTec: the agent answered that no interest income is printed, so none is taken off."""
    filings = poc_filings(poc_year(2025, _NO_OPERATING_LINE))

    loaded = load(filings, poc_mapping, [_NO_INTEREST_INCOME])

    assert _millions(loaded.rows[Figure.EBIT]) == [20, 20, 20, 20]
    assert {row.found_as for row in loaded.rows[Figure.EBIT]} == {FoundAs.WORKED_OUT}
    # Interest income itself stays absent: nothing says that it is zero.
    assert Figure.INTEREST_INCOME not in loaded.rows
    # EBIT is traced to the two lines it was made of.
    sources = {
        loaded.sources[fact].written for row in loaded.rows[Figure.EBIT] for fact in row.facts
    }
    assert sources == {_PRETAX, _INTEREST}


def test_interest_income_is_none_only_for_the_periods_the_answer_holds_for(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """An answer for the years to 2024 leaves 2025 as it was: without EBIT."""
    filings = poc_filings(
        [*poc_year(2024, _NO_OPERATING_LINE), *poc_year(2025, _NO_OPERATING_LINE)]
    )
    to_2024 = AgentRow(Figure.INTEREST_INCOME, RowKind.NOT_PRINTED, (), None, date(2024, 12, 31))

    loaded = load(filings, poc_mapping, [to_2024])

    assert {row.last_day.year for row in loaded.rows[Figure.EBIT]} == {2024}


def test_an_interest_income_that_has_an_amount_is_taken_off_as_stated(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The rule fills in only where the figure has nothing: a printed income is read as printed."""
    mapping = {
        **poc_mapping,
        Figure.INTEREST_INCOME: (Reading((Term(_INTEREST_INCOME, 1),)),),
    }
    filings = poc_filings(poc_year(2025, {**_NO_OPERATING_LINE, _INTEREST_INCOME: (1, 2, 3, 4)}))
    # An answer for the years before, which does not reach the year 2025.
    earlier = AgentRow(Figure.INTEREST_INCOME, RowKind.NOT_PRINTED, (), None, date(2024, 12, 31))

    loaded = load(filings, mapping, [earlier])

    assert _millions(loaded.rows[Figure.EBIT]) == [19, 19, 19, 19]
    assert _millions(loaded.rows[Figure.INTEREST_INCOME]) == [1, 1, 1, 1]


def test_an_ebit_made_from_the_net_interest_line_is_not_made_again_without_interest_income(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Devon, 2016: the net line holds the interest income, and none is assumed beside it."""
    net_line = "us-gaap:InterestIncomeExpenseNonoperatingNet"
    mapping = {
        **poc_mapping,
        # The net line is typed as income, so it is read with the reverse sign.
        Figure.NET_INTEREST_EXPENSE: (Reading((Term(net_line, -1),)),),
    }
    # Interest expense of 8 for the year, and a net line of 5: income of 3.
    filings = poc_filings(poc_year(2025, {**_NO_OPERATING_LINE, net_line: (-1, -2, -4, -5)}))

    loaded = load(filings, mapping, [_NO_INTEREST_INCOME])

    year = loaded.in_year(Figure.EBIT, loaded.closed[-1])
    assert year is not None and year.value == (72 + 5) * _M
    assert load(filings, mapping).rows[Figure.EBIT] == loaded.rows[Figure.EBIT]


# --- The agent's rows --------------------------------------------------------------------------


def test_a_negative_amount_of_a_figure_that_cannot_be_negative_is_kept_out_and_told(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A company that types its interest expense with a minus: no row, and the amounts returned."""
    loaded = load(poc_filings(poc_year(2025, {_INTEREST: (-2, -4, -6, -8)})), poc_mapping)

    assert Figure.INTEREST_EXPENSE not in loaded.rows or not loaded.rows[Figure.INTEREST_EXPENSE]
    assert (
        Negative(Figure.INTEREST_EXPENSE, date(2025, 1, 1), date(2025, 12, 31), -8 * _M, True)
        in loaded.negatives
    )
    assert len(loaded.negatives) == 4


def test_a_row_of_the_agent_reads_the_figure_its_own_way(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """ "The company types it with a minus. Turn it." """
    filings = poc_filings(poc_year(2025, {_INTEREST: (-2, -4, -6, -8)}))
    row = AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, (Term(_INTEREST, -1),))

    loaded = load(filings, poc_mapping, [row])

    assert _millions(loaded.rows[Figure.INTEREST_EXPENSE]) == [2, 2, 2, 2]
    assert loaded.negatives == ()


def test_not_printed_leaves_the_figure_without_an_amount_also_a_worked_out_one(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A cost-of-revenue tag on "cost of equipment": no cost of revenue and no gross profit."""
    filings = poc_filings(
        poc_year(2025, {_REVENUE: (100, 210, 300, 420), _COST: (60, 126, 180, 252)})
    )

    without_cost = load(
        filings, poc_mapping, [AgentRow(Figure.COST_OF_REVENUE, RowKind.NOT_PRINTED)]
    )
    without_gross = load(filings, poc_mapping, [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)])

    assert Figure.COST_OF_REVENUE not in without_cost.rows
    assert Figure.GROSS_PROFIT not in without_cost.rows
    # The cost stays; only the figure the row names loses its amount.
    assert Figure.COST_OF_REVENUE in without_gross.rows
    assert not without_gross.rows.get(Figure.GROSS_PROFIT)


def test_quarters_missing_changes_no_amount(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The row settles that twelve months cannot be formed, and the mapping reads on (ADR 0092)."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)}))
    row = AgentRow(Figure.REVENUE, RowKind.QUARTERS_MISSING, (), None, date(2025, 12, 31))

    assert load(filings, poc_mapping, [row]) == load(filings, poc_mapping)


def test_right_as_loaded_changes_no_amount(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The row settles a doubt and nothing else."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)}))

    assert load(filings, poc_mapping, [AgentRow(Figure.REVENUE, RowKind.AS_LOADED)]) == load(
        filings, poc_mapping
    )


def test_a_row_holds_only_for_its_days_and_the_later_of_two_wins(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A company that changed a tag in 2025: the plain reading before, the row's from then."""
    filings = poc_filings(
        [
            *poc_year(2024, {_CAPEX: (5, 10, 15, 20)}),
            *poc_year(2025, {"alph:PurchasesOfEquipment": (6, 12, 18, 24)}),
        ]
    )
    everywhere = AgentRow(
        Figure.CAPITAL_EXPENDITURE, RowKind.READ_AS, (Term("alph:PurchasesOfEquipment", 1),)
    )
    from_2025 = AgentRow(
        Figure.CAPITAL_EXPENDITURE,
        RowKind.READ_AS,
        (Term("alph:PurchasesOfEquipment", 1),),
        since=date(2025, 1, 1),
    )

    # Without days the row stands in the mapping's place in 2024 too, where
    # the company did not use its own tag yet.
    assert _millions(load(filings, poc_mapping, [everywhere]).rows[Figure.CAPITAL_EXPENDITURE]) == [
        6,
        6,
        6,
        6,
    ]
    assert _millions(load(filings, poc_mapping, [from_2025]).rows[Figure.CAPITAL_EXPENDITURE]) == [
        *[5] * 4,
        *[6] * 4,
    ]
    # Of two rows for one period, the later in the file is the one that holds.
    not_printed = AgentRow(Figure.CAPITAL_EXPENDITURE, RowKind.NOT_PRINTED, since=date(2025, 1, 1))
    assert _millions(
        load(filings, poc_mapping, [from_2025, not_printed]).rows[Figure.CAPITAL_EXPENDITURE]
    ) == [5, 5, 5, 5]


def test_a_quarter_that_would_be_negative_has_no_row_of_its_own_and_is_told(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Capital expenditure of 30 to June and 25 to September: the load's own rule (ADR 0064)."""
    loaded = load(poc_filings(poc_year(2025, {_CAPEX: (10, 30, 25, 50)})), poc_mapping)

    rows = loaded.rows[Figure.CAPITAL_EXPENDITURE]
    assert all(row.value >= 0 for row in rows)
    assert sum(row.value for row in rows) == 50 * _M
    assert loaded.negatives == (
        Negative(Figure.CAPITAL_EXPENDITURE, date(2025, 7, 1), date(2025, 9, 30), -5 * _M, False),
    )


@settings(max_examples=60, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(quarters=st.lists(st.integers(min_value=0, max_value=10**6), min_size=4, max_size=4))
def test_a_years_quarter_rows_add_up_to_the_year_the_report_prints(
    poc_year: PocYear,
    poc_filings: PocFilings,
    poc_mapping: PlainMapping,
    quarters: list[int],
) -> None:
    """Whatever the quarters are, the rows are those quarters and their sum is the year."""
    to_date = [sum(quarters[: index + 1]) for index in range(4)]

    loaded = load(poc_filings(poc_year(2025, {_REVENUE: to_date})), poc_mapping)

    rows = loaded.rows[Figure.REVENUE]
    assert _millions(rows) == quarters
    amount = loaded.in_year(Figure.REVENUE, loaded.closed[0])
    assert amount is not None
    assert amount.value == to_date[3] * _M
    # No two rows overlap: each starts the day after the one before ends.
    assert all(
        later.first_day is not None and (later.first_day - earlier.last_day).days == 1
        for earlier, later in zip(rows, rows[1:], strict=False)
    )


# --- The newest twelve months from the years to date (ADR 0095) ---------------------------------


# Amounts in tens of millions. The made-up facts are rounded to a million, and
# a year to date one million below the one before it is the rounding, not a
# fall (ADR 0063): with tens, every fall is a fall.
_TENS = st.integers(min_value=0, max_value=10**5).map(lambda tens: tens * 10)


@settings(max_examples=200, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    to_date_2025=st.lists(_TENS, min_size=4, max_size=4),
    quarters_2026=st.lists(_TENS, min_size=1, max_size=3),
)
def test_the_twelve_months_are_the_year_plus_this_year_to_date_less_last_years(
    poc_year: PocYear,
    poc_filings: PocFilings,
    poc_mapping: PlainMapping,
    to_date_2025: list[int],
    quarters_2026: list[int],
) -> None:
    """Whatever a company's years to date are, also where one is above a later one.

    Capital expenditure cannot be negative, so a year to date that a later
    one falls below leaves a quarter without a row, and the four newest
    quarters cannot be formed. Either way the twelve months are one sum: the
    fiscal year, plus this year to date, less the same stretch a year before.
    Where the four quarters can be formed they give the same amount.
    """
    newest = len(quarters_2026)
    to_date_2026 = [sum(quarters_2026[: index + 1]) for index in range(newest)]
    reports = [
        *poc_year(2025, {_CAPEX: to_date_2025}),
        *poc_year(2026, {_CAPEX: [*to_date_2026, 0, 0, 0][:4]})[:newest],
    ]

    loaded = load(poc_filings(reports), poc_mapping)

    expected = to_date_2025[3] + to_date_2026[-1] - to_date_2025[newest - 1]
    twelve_months = loaded.trailing(Figure.CAPITAL_EXPENDITURE)
    if expected < 0:
        # More was taken back than the year and this year to date hold.
        assert twelve_months is None
    else:
        assert twelve_months is not None
        assert twelve_months.value == expected * _M
        by_quarters = loaded.four_quarters(Figure.CAPITAL_EXPENDITURE)
        assert by_quarters is None or by_quarters.value == expected * _M


def test_the_yearly_report_as_the_newest_gives_the_year_and_no_sum_of_stretches(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """With no quarter after the newest fiscal year, the year is the twelve months."""
    loaded = load(poc_filings(poc_year(2025, {_CAPEX: (5, 15, 12, 20)})), poc_mapping)

    assert loaded.twelve_months == {}
    twelve_months = loaded.trailing(Figure.CAPITAL_EXPENDITURE)
    assert twelve_months is not None and twelve_months.value == 20 * _M


# --- A line a report gives only by a breakdown (ADR 0070) ---------------------------------------

_PRODUCT: str = "srt:ProductOrServiceAxis=us-gaap:ProductMember"
_EQUIPMENT: str = "us-gaap:CostOfGoodsAndServicesSold"
_OTHER_COST: str = "us-gaap:OtherCostOfOperatingRevenue"
_BY_PRODUCT = AgentRow(
    Figure.COST_OF_REVENUE,
    RowKind.READ_AS,
    (Term(_OTHER_COST, 1), Term(_EQUIPMENT, 1, _PRODUCT)),
)


def test_a_row_reads_a_line_the_reports_give_only_by_a_breakdown(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The other cost for the whole company, and the cost of equipment by product."""
    filings = poc_filings(
        poc_year(
            2025,
            {_REVENUE: (100, 200, 300, 400), _OTHER_COST: (15, 30, 45, 60)},
            parts={(_EQUIPMENT, _PRODUCT): (10, 20, 30, 40)},
        )
    )

    plain = load(filings, poc_mapping)
    loaded = load(filings, poc_mapping, [_BY_PRODUCT])

    # The plain mapping reads a tag for the company as a whole, and never a part.
    assert Figure.COST_OF_REVENUE not in plain.rows
    assert _millions(loaded.rows[Figure.COST_OF_REVENUE]) == [25, 25, 25, 25]
    # What is worked out from the figure follows it.
    assert _millions(loaded.rows[Figure.GROSS_PROFIT]) == [75, 75, 75, 75]
    row = loaded.rows[Figure.COST_OF_REVENUE][0]
    assert row.found_as is FoundAs.SUM_OF_PARTS
    assert {loaded.sources[fact].written for fact in row.facts} == {
        _OTHER_COST,
        f"{_EQUIPMENT}[{_PRODUCT}]",
    }


def test_a_row_that_names_a_part_gives_no_amount_where_a_report_leaves_a_tag_out(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A part left out never gives a smaller sum without a word: the year stays absent."""
    filings = poc_filings(
        [
            # In 2024 the reports state the other cost and not the equipment's.
            *poc_year(2024, {_REVENUE: (100, 200, 300, 400), _OTHER_COST: (15, 30, 45, 60)}),
            *poc_year(
                2025,
                {_REVENUE: (100, 200, 300, 400), _OTHER_COST: (15, 30, 45, 60)},
                parts={(_EQUIPMENT, _PRODUCT): (10, 20, 30, 40)},
            ),
        ]
    )

    loaded = load(filings, poc_mapping, [_BY_PRODUCT])

    first, second = loaded.closed
    assert loaded.in_year(Figure.COST_OF_REVENUE, first) is None
    amount = loaded.in_year(Figure.COST_OF_REVENUE, second)
    assert amount is not None
    assert amount.value == 100 * _M


def test_a_tag_is_read_for_the_part_named_and_no_other(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Two businesses state one tag; a row adds those it names."""
    machines = "srt:ConsolidationItemsAxis=alph:MachinesMember"
    finance = "srt:ConsolidationItemsAxis=alph:FinanceMember"
    filings = poc_filings(
        poc_year(
            2025,
            {_REVENUE: (100, 200, 300, 400)},
            parts={(_INTEREST, machines): (1, 2, 3, 4), (_INTEREST, finance): (5, 10, 15, 20)},
        )
    )
    one = AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, (Term(_INTEREST, 1, machines),))
    # A later report may write the company's own member under another prefix.
    both = AgentRow(
        Figure.INTEREST_EXPENSE,
        RowKind.READ_AS,
        (
            Term(_INTEREST, 1, machines),
            Term(_INTEREST, 1, "srt:ConsolidationItemsAxis=alpha:FinanceMember"),
        ),
    )

    assert _millions(load(filings, poc_mapping, [one]).rows[Figure.INTEREST_EXPENSE]) == [1] * 4
    assert _millions(load(filings, poc_mapping, [both]).rows[Figure.INTEREST_EXPENSE]) == [6] * 4


# --- A figure read from a report's page (ADR 0070) ----------------------------------------------

# The reports ``poc_year`` makes for 2025: three quarterly ones and the yearly one.
_FILINGS_2025: tuple[str, ...] = (
    "0001001001-25-040100",
    "0001001001-25-070100",
    "0001001001-25-100100",
    "0001001001-26-010100",
)
_TO_DATE_2025: tuple[tuple[date, date], ...] = (
    (date(2025, 1, 1), date(2025, 3, 31)),
    (date(2025, 1, 1), date(2025, 6, 30)),
    (date(2025, 1, 1), date(2025, 9, 30)),
    (date(2025, 1, 1), date(2025, 12, 31)),
)


def _cost_from_page(report: int, *printed: str) -> PageAmount:
    """A cost of revenue read from the page of one of the reports of 2025, in millions."""
    first_day, last_day = _TO_DATE_2025[report]
    numbers = tuple(
        PrintedNumber("report.htm", 7 + place, each, 1) for place, each in enumerate(printed)
    )
    return PageAmount(
        Figure.COST_OF_REVENUE, _FILINGS_2025[report], first_day, last_day, numbers, Scale.MILLIONS
    )


def test_a_page_amount_stands_where_a_reports_tags_give_the_figure_nothing(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """What the yearly report's page prints is what the report states for the year."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 200, 300, 400)}))

    loaded = load(filings, poc_mapping, amounts=[_cost_from_page(3, "240")])

    (row,) = loaded.rows[Figure.COST_OF_REVENUE]
    assert (row.first_day, row.last_day, row.value) == (*_TO_DATE_2025[3], 240 * _M)
    assert row.found_as is FoundAs.STATED
    (source,) = (loaded.sources[fact] for fact in row.facts)
    assert (source.report, source.fact, source.written) == (3, None, "page:report.htm#7")
    # What is worked out from the figure follows it, for the year and the newest period.
    gross = loaded.in_year(Figure.GROSS_PROFIT, loaded.closed[-1])
    newest = loaded.trailing(Figure.GROSS_PROFIT)
    assert gross is not None and newest is not None
    assert (gross.value, newest.value) == (160 * _M, 160 * _M)


def test_page_amounts_of_the_years_to_date_make_quarters_as_tagged_ones_do(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A page amount goes through the same arithmetic: a quarter is a difference."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 200, 300, 400)}))
    amounts = [
        _cost_from_page(report, printed)
        for report, printed in enumerate(("60", "130", "180", "240"))
    ]

    loaded = load(filings, poc_mapping, amounts=amounts)

    assert _millions(loaded.rows[Figure.COST_OF_REVENUE]) == [60, 70, 50, 60]
    assert _millions(loaded.rows[Figure.GROSS_PROFIT]) == [40, 30, 50, 40]


def test_numbers_of_a_page_added_up_are_a_sum_of_parts(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Two lines of the page make the figure, and the row names both."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 200, 300, 400)}))

    loaded = load(filings, poc_mapping, amounts=[_cost_from_page(3, "190", "50")])

    (row,) = loaded.rows[Figure.COST_OF_REVENUE]
    assert row.value == 240 * _M
    assert row.found_as is FoundAs.SUM_OF_PARTS
    assert [loaded.sources[fact].written for fact in row.facts] == [
        "page:report.htm#7",
        "page:report.htm#8",
    ]


def test_a_tagged_amount_comes_before_a_page_amount(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """ADR 0070: tags first. Where a report's tags give the figure, its page is not read."""
    filings = poc_filings(
        poc_year(2025, {_REVENUE: (100, 200, 300, 400), _COST: (60, 120, 180, 240)})
    )
    yearly = filings.reports[3]

    loaded = load(filings, poc_mapping, amounts=[_cost_from_page(3, "999")])

    assert _millions(loaded.rows[Figure.COST_OF_REVENUE]) == [60, 60, 60, 60]
    assert tagged_amount(yearly, Figure.COST_OF_REVENUE, *_TO_DATE_2025[3], poc_mapping, ()) == (
        240 * _M
    )
    assert (
        tagged_amount(yearly, Figure.INTEREST_EXPENSE, *_TO_DATE_2025[3], poc_mapping, ()) is None
    )
    # A row of the agent that takes the tag away leaves the page amount to stand.
    not_it = AgentRow(Figure.COST_OF_REVENUE, RowKind.NOT_PRINTED)
    assert (
        tagged_amount(yearly, Figure.COST_OF_REVENUE, *_TO_DATE_2025[3], poc_mapping, [not_it])
        is None
    )


def test_a_page_amount_for_a_period_the_report_does_not_show_is_not_read(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The load takes a report's amounts for the periods its statements show, and no other."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 200, 300, 400)}))
    of_another_year = PageAmount(
        Figure.COST_OF_REVENUE,
        _FILINGS_2025[3],
        date(2024, 1, 1),
        date(2024, 12, 31),
        (PrintedNumber("report.htm", 7, "230", 1),),
        Scale.MILLIONS,
    )

    loaded = load(filings, poc_mapping, amounts=[of_another_year])

    assert Figure.COST_OF_REVENUE not in loaded.rows


# --- A way of the mapping is read from its statement first (ADR 0071) ---------------------------

_DAY: date = date(2025, 12, 31)
_YEAR: tuple[date, date] = (date(2025, 1, 1), _DAY)
_BORROWINGS: str = "us-gaap:ShortTermBorrowings"
_CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
_ALL_IN_ONE: str = "us-gaap:DepreciationDepletionAndAmortization"

# Short-term debt as the shipped file reads it: lines a company may print
# apart, of which one is enough.
_DEBT_LINES: PlainMapping = {
    Figure.SHORT_TERM_DEBT: (
        Reading((Term(_BORROWINGS, 1), Term(_CURRENT_PART, 1), Term(_COMMERCIAL_PAPER, 1)), 1),
    )
}


def test_a_sum_adds_only_its_lines_on_the_statement(poc_report: PocReport) -> None:
    """ADR 0071's example: a note states again, as commercial paper, the borrowings of a line."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {(None, _DAY): {_BORROWINGS: 50, _CURRENT_PART: 20}},
        notes={(None, _DAY): {_COMMERCIAL_PAPER: 50}},
    )

    amount = tagged_amount(report, Figure.SHORT_TERM_DEBT, None, _DAY, _DEBT_LINES, ())

    assert amount == 70 * _M


def test_a_sum_with_no_line_on_the_statement_adds_what_the_notes_state(
    poc_report: PocReport,
) -> None:
    """A balance sheet that prints none of the lines: the notes are read, as before."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {(None, _DAY): {_CASH: 10}},
        notes={(None, _DAY): {_CURRENT_PART: 20, _COMMERCIAL_PAPER: 5}},
    )

    amount = tagged_amount(report, Figure.SHORT_TERM_DEBT, None, _DAY, _DEBT_LINES, ())

    assert amount == 25 * _M


def test_a_sum_that_needs_all_its_tags_still_takes_one_from_a_note(
    poc_report: PocReport, poc_mapping: PlainMapping
) -> None:
    """Depreciation on the statement alone is not enough for the way that needs both."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: {_DEPRECIATION: 60}},
        notes={_YEAR: {_AMORTIZATION: 40}},
    )

    amount = tagged_amount(report, Figure.DEPRECIATION_AMORTIZATION, *_YEAR, poc_mapping, ())

    assert amount == 100 * _M


def test_one_tag_is_read_from_a_note_as_before(
    poc_report: PocReport, poc_mapping: PlainMapping
) -> None:
    """Many companies state their interest expense only in a note."""
    report = poc_report(
        "10-K", date(2026, 2, 1), {_YEAR: {_REVENUE: 400}}, notes={_YEAR: {_INTEREST: 8}}
    )

    amount = tagged_amount(report, Figure.INTEREST_EXPENSE, *_YEAR, poc_mapping, ())

    assert amount == 8 * _M


def test_an_earlier_way_in_a_note_is_not_passed_over_for_a_later_one_on_the_statement(
    poc_report: PocReport,
) -> None:
    """The rule works inside one way: a note's total still comes before a statement's part."""
    mapping: PlainMapping = {
        Figure.DEPRECIATION_AMORTIZATION: (
            Reading((Term(_ALL_IN_ONE, 1),)),
            Reading((Term(_DEPRECIATION, 1),)),
        )
    }
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: {_DEPRECIATION: 60}},
        notes={_YEAR: {_ALL_IN_ONE: 100}},
    )

    amount = tagged_amount(report, Figure.DEPRECIATION_AMORTIZATION, *_YEAR, mapping, ())

    assert amount == 100 * _M


def test_a_row_of_the_agent_is_read_as_written(poc_report: PocReport) -> None:
    """The agent named a line of the statement and a line of a note: both are added."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {(None, _DAY): {_BORROWINGS: 50}},
        notes={(None, _DAY): {_COMMERCIAL_PAPER: 30}},
    )
    row = AgentRow(
        Figure.SHORT_TERM_DEBT,
        RowKind.READ_AS,
        (Term(_BORROWINGS, 1), Term(_COMMERCIAL_PAPER, 1)),
    )

    by_the_mapping = tagged_amount(report, Figure.SHORT_TERM_DEBT, None, _DAY, _DEBT_LINES, ())
    by_the_row = tagged_amount(report, Figure.SHORT_TERM_DEBT, None, _DAY, _DEBT_LINES, (row,))

    assert by_the_mapping == 50 * _M
    assert by_the_row == 80 * _M


# Where a line of the sum stands in a made-up report, and its amount.
_PLACES = st.sampled_from(("statement", "note", "nowhere"))
_LINE = st.tuples(_PLACES, st.integers(min_value=1, max_value=10**6))


@settings(max_examples=80, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(lines=st.tuples(_LINE, _LINE, _LINE))
def test_a_sum_is_its_statement_lines_or_where_there_are_none_its_note_lines(
    poc_report: PocReport, lines: tuple[tuple[str, int], ...]
) -> None:
    """However three lines are split between the balance sheet and a note."""
    tags = (_BORROWINGS, _CURRENT_PART, _COMMERCIAL_PAPER)
    placed = list(zip(tags, lines, strict=True))
    on_statement = {tag: amount for tag, (place, amount) in placed if place == "statement"}
    in_note = {tag: amount for tag, (place, amount) in placed if place == "note"}
    # Cash keeps the balance sheet's day shown when no debt line stands on it.
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {(None, _DAY): {_CASH: 10, **on_statement}},
        notes={(None, _DAY): in_note},
    )

    amount = tagged_amount(report, Figure.SHORT_TERM_DEBT, None, _DAY, _DEBT_LINES, ())

    counted = on_statement or in_note
    assert amount == (sum(counted.values()) * _M if counted else None)


# --- working capital added from the cash-flow statement (ADR 0085) --------------


def test_working_capital_added_adds_up_the_lines_by_their_sign_and_makes_quarters(
    poc_year: PocYear, poc_filings: PocFilings
) -> None:
    """Receivables up 8 and payables up 3 in a year: 5 of working capital added.

    Read with the shipped mapping. The cash-flow statement prints the year to
    date, so the quarters are differences, and the year is their sum.
    """
    receivables, payables = (
        "us-gaap:IncreaseDecreaseInAccountsReceivable",
        "us-gaap:IncreaseDecreaseInAccountsPayable",
    )
    filings = poc_filings(poc_year(2025, {receivables: (2, 4, 6, 8), payables: (1, 2, 2, 3)}))
    loaded = load(filings, packaged_plain_mapping())

    (year,) = loaded.closed
    amount = loaded.in_year(Figure.WORKING_CAPITAL_ADDED, year)
    assert amount is not None
    assert amount.value == 5 * _M
    assert [row.value for row in amount.rows] == [1 * _M, 1 * _M, 2 * _M, 1 * _M]


def test_working_capital_added_reads_a_stated_total_before_its_lines(
    poc_year: PocYear, poc_filings: PocFilings
) -> None:
    """Where a report tags the total, its lines are not added a second time."""
    filings = poc_filings(
        poc_year(
            2025,
            {
                "us-gaap:IncreaseDecreaseInOperatingCapital": (1, 2, 3, 4),
                "us-gaap:IncreaseDecreaseInAccountsReceivable": (2, 4, 6, 8),
            },
        )
    )
    loaded = load(filings, packaged_plain_mapping())

    amount = loaded.in_year(Figure.WORKING_CAPITAL_ADDED, loaded.closed[0])
    assert amount is not None
    assert amount.value == 4 * _M


def test_income_taxes_inside_one_line_of_working_capital_are_taken_out(
    poc_year: PocYear, poc_filings: PocFilings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Coca-Cola prints one line for all its changes and gives the parts in a note (ADR 0126).

    Income taxes are never working capital added (ADR 0123). Alpha's line
    ties up 4 by the year, and its note says taxes payable rose by 3 inside
    it, which released cash: without them 7 was tied up. What the page
    calls the note's line decides: Chevron's "income and other taxes
    payable" holds other taxes too and stays, and a line no page names
    stays as well. A tax line the statement itself prints stands beside
    the one line and is no part of it, and a figure of several lines holds
    no tax line to take out.
    """
    one_line = "us-gaap:IncreaseDecreaseInOperatingCapital"
    taxes = "us-gaap:IncreaseDecreaseInAccruedIncomeTaxesPayable"
    receivables = "us-gaap:IncreaseDecreaseInAccountsReceivable"
    in_a_note = {taxes: (0, 1, 2, 3)}

    def year_of(
        to_date: Mapping[str, tuple[int, ...]],
        notes: Mapping[str, tuple[int, ...]],
        name: str | None = "Accrued income taxes",
    ) -> int:
        monkeypatch.setattr(
            "pyvalue.poc.load.printed_name",
            lambda _, tag: name if tag == taxes else None,
        )
        loaded = load(poc_filings(poc_year(2025, to_date, notes=notes)), packaged_plain_mapping())
        amount = loaded.in_year(Figure.WORKING_CAPITAL_ADDED, loaded.closed[0])
        assert amount is not None
        return amount.value

    assert year_of({one_line: (1, 2, 3, 4)}, in_a_note) == 7 * _M
    assert year_of({one_line: (1, 2, 3, 4)}, {}) == 4 * _M
    # What the page calls the line decides, and a line no page names stays.
    other_taxes = "Increase (decrease) in income and other taxes payable"
    assert year_of({one_line: (1, 2, 3, 4)}, in_a_note, other_taxes) == 4 * _M
    assert year_of({one_line: (1, 2, 3, 4)}, in_a_note, None) == 4 * _M
    # Printed on the statement, the tax line is beside the one line.
    assert year_of({one_line: (1, 2, 3, 4), taxes: (0, 1, 2, 3)}, {}) == 4 * _M
    # Unless the report's own sums make it a part of the line: Darden prints
    # the parts of its total under the statement.
    with_parts = load(
        poc_filings(
            poc_year(
                2025,
                {one_line: (1, 2, 3, 4), taxes: (0, 1, 2, 3)},
                sums={one_line: [taxes]},
            )
        ),
        packaged_plain_mapping(),
    )
    part_taken_out = with_parts.in_year(Figure.WORKING_CAPITAL_ADDED, with_parts.closed[0])
    assert part_taken_out is not None
    assert part_taken_out.value == 7 * _M
    # Several lines: nothing to take a tax line out of.
    assert year_of({receivables: (2, 4, 6, 8)}, in_a_note) == 8 * _M


def test_a_row_takes_lending_out_of_one_line_and_the_taxes_go_too(
    poc_year: PocYear, poc_filings: PocFilings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """General Motors 2024: 1,529 as printed, 1,241 without taxes, -5,100 without lending too.

    Alpha's one line ties up 4 by the year. Its note gives taxes payable
    that rose by 3 and lending to dealers that rose by 9 inside it. The row
    names the line and the lending (ADR 0128); code takes the taxes out
    (ADR 0126): 4 + 3 - 9 = -2.
    """
    one_line = "us-gaap:IncreaseDecreaseInOperatingCapital"
    taxes = "us-gaap:IncreaseDecreaseInAccruedIncomeTaxesPayable"
    lending = "alph:IncreaseDecreaseInWholesaleReceivablesFundedByFinance"
    monkeypatch.setattr(
        "pyvalue.poc.load.printed_name",
        lambda _, tag: "Income taxes payable" if tag == taxes else None,
    )
    reports = poc_year(
        2025, {one_line: (1, 2, 3, 4)}, notes={taxes: (0, 1, 2, 3), lending: (2, 4, 6, 9)}
    )
    row = AgentRow(
        Figure.WORKING_CAPITAL_ADDED,
        RowKind.READ_ALL,
        (Term(one_line, 1), Term(lending, -1)),
        since=date(2025, 12, 31),
        until=date(2025, 12, 31),
    )

    loaded = load(poc_filings(reports), packaged_plain_mapping(), [row])

    amount = loaded.in_year(Figure.WORKING_CAPITAL_ADDED, loaded.closed[0])
    assert amount is not None
    assert amount.value == -2 * _M
    # The quarters hold the lending the year does not: the figure has no
    # twelve months, and the newest period is read by the year (ADR 0131).
    assert loaded.by_year_only == {Figure.WORKING_CAPITAL_ADDED}
    assert loaded.trailing(Figure.WORKING_CAPITAL_ADDED) is None
    newest = loaded.newest(Figure.WORKING_CAPITAL_ADDED)
    assert newest is not None
    assert newest.value == -2 * _M


def test_the_year_of_a_fresh_start_is_its_two_periods_together(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Expand Energy's 2021 runs to 9 February and from 10 February (ADR 0127).

    The author's choice: the year's flows are the old company's and the new
    company's periods together. Alpha's revenue of 40 and of 360 make a
    year of 400; a line printed for one period only counts with that
    amount. A report that prints the whole year beside its parts, and a
    quarterly report, are left as they are.
    """
    revenue = "us-gaap:Revenues"
    capex = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
    before = (date(2025, 1, 1), date(2025, 2, 9))
    after = (date(2025, 2, 10), date(2025, 12, 31))
    year = (date(2025, 1, 1), date(2025, 12, 31))
    two_periods = {before: {revenue: 40}, after: {revenue: 360, capex: 30}}

    fresh_start = poc_report("10-K", date(2026, 2, 1), two_periods)
    whole_too = poc_report("10-K", date(2026, 2, 1), {**two_periods, year: {revenue: 400}})
    quarterly = poc_report("10-Q", date(2025, 11, 1), two_periods)

    assert fresh_start.joined == {year}
    assert fresh_start.own_year == year
    assert year in fresh_start.flow_periods
    assert fresh_start.facts[(revenue, *year)].value == 400 * _M
    assert fresh_start.facts[(capex, *year)].value == 30 * _M
    assert whole_too.joined == frozenset()
    assert quarterly.joined == frozenset()

    loaded = load(poc_filings([fresh_start]), packaged_plain_mapping())
    (closed,) = loaded.closed
    assert (closed.first_day, closed.last_day) == year
    amount = loaded.in_year(Figure.REVENUE, closed)
    assert amount is not None
    assert amount.value == 400 * _M


def test_what_was_collected_on_sold_receivables_counts_as_operating_cash(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Archer-Daniels-Midland and T-Mobile: collections shown under investing (ADR 0137).

    The author's rule. Alpha sold receivables: its statement prints an
    operating cash flow of 20, receivables that took 80, and under investing
    90 collected on the receivables it sold and 10 paid into them. Operating
    cash flow is 100 and working capital added is nothing. The line is told
    by the name the statement prints: PG&E files a trust's purchases and
    sales of investments under the same tags, and is left as it is, as is a
    report without the two lines.
    """
    total = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    receivables = "us-gaap:IncreaseDecreaseInAccountsReceivable"
    collected = "us-gaap:ProceedsFromCollectionOfRetainedInterestInSecuritizedReceivables"
    paid_in = "us-gaap:PaymentsToAcquireRetainedInterestInSecuritizedReceivables"
    year = (date(2025, 1, 1), date(2025, 12, 31))
    plain = {total: 20, receivables: 80, "us-gaap:Revenues": 500}
    sold = {**plain, collected: 90, paid_in: 10}

    def figures(flows: Mapping[str, int], labels: Mapping[str, str]) -> tuple[int, int]:
        report = poc_report(
            "10-K",
            date(2026, 2, 1),
            {year: flows},
            on_cash_flow=(collected, paid_in),
            labels=labels,
        )
        loaded = load(poc_filings([report]), packaged_plain_mapping())
        (closed,) = loaded.closed
        cash = loaded.in_year(Figure.OPERATING_CASH_FLOW, closed)
        tied_up = loaded.in_year(Figure.WORKING_CAPITAL_ADDED, closed)
        assert cash is not None and tied_up is not None
        return cash.value, tied_up.value

    as_sold = {
        collected: "Cash receipts on sold receivables",
        paid_in: "Investments in retained interest in securitized receivables",
    }
    a_trust = {
        collected: "Proceeds from sales and maturities of customer credit trust investments",
        paid_in: "Purchases of customer credit investments",
    }
    assert figures(plain, {}) == (20 * _M, 80 * _M)
    assert figures(sold, as_sold) == (100 * _M, 0)
    assert figures(sold, a_trust) == (20 * _M, 80 * _M)
    # AT&T files its collections under a tag for payments net of proceeds:
    # cash paid is positive there, so 10 collected is stated as -10.
    as_collections = {**as_sold, paid_in: "Cash collections of deferred purchase price"}
    assert figures({**plain, collected: 70, paid_in: -10}, as_collections) == (100 * _M, 0)


def test_a_first_stub_year_gives_way_to_the_year_a_newer_report_prints(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Rocket Lab files under the number of the shell it merged into (ADR 0130).

    The shell's first report covers its months from its founding to the end
    of 2024 and has no revenue. The report for 2025 is the operating
    company's and prints 2024 whole: that is the year, and its revenue of
    35 is the year's. A company whose first report covers a whole year is
    left as it is.
    """
    revenue = "us-gaap:Revenues"
    costs = "us-gaap:OperatingExpenses"
    stub = (date(2024, 7, 28), date(2024, 12, 31))
    year_2024 = (date(2024, 1, 1), date(2024, 12, 31))
    year_2025 = (date(2025, 1, 1), date(2025, 12, 31))
    shell = poc_report("10-K", date(2025, 3, 1), {stub: {costs: 2}})
    # The shell amended its report, which states the same months again.
    amended = poc_report("10-K/A", date(2025, 5, 1), {stub: {costs: 3}})
    operating = poc_report(
        "10-K", date(2026, 3, 1), {year_2025: {revenue: 62}, year_2024: {revenue: 35}}
    )

    loaded = load(poc_filings([shell, amended, operating]), packaged_plain_mapping())

    assert [(year.first_day, year.last_day) for year in loaded.closed] == [year_2024, year_2025]
    amount = loaded.in_year(Figure.REVENUE, loaded.closed[0])
    assert amount is not None
    assert amount.value == 35 * _M


def test_working_capital_added_is_read_from_the_reports_own_sum_before_the_rows(
    poc_year: PocYear, poc_filings: PocFilings
) -> None:
    """ADR 0086: the sum names Alpha's own lease line, which no row can name.

    With the sum: receivables up 8, payables up 3, lease liability up 1 by
    the year: 4 tied up. Without it the rows read the two standard lines: 5.
    """
    operating = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    receivables = "us-gaap:IncreaseDecreaseInAccountsReceivable"
    payables = "us-gaap:IncreaseDecreaseInAccountsPayable"
    leases = "alph:IncreaseDecreaseInLeaseLiability"
    to_date = {
        operating: (15, 30, 45, 60),
        receivables: (2, 4, 6, 8),
        payables: (1, 2, 2, 3),
        leases: (1, 1, 1, 1),
    }
    sums = {operating: [f"-{receivables}", payables, leases]}

    with_sum = load(poc_filings(poc_year(2025, to_date, sums=sums)), packaged_plain_mapping())
    without = load(poc_filings(poc_year(2025, to_date)), packaged_plain_mapping())

    amount = with_sum.in_year(Figure.WORKING_CAPITAL_ADDED, with_sum.closed[0])
    assert amount is not None
    assert amount.value == 4 * _M
    fallback = without.in_year(Figure.WORKING_CAPITAL_ADDED, without.closed[0])
    assert fallback is not None
    assert fallback.value == 5 * _M


# --- A share count (ADR 0168) ------------------------------------------------------------------

_DILUTED: str = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"


def _counting(poc_report: PocReport, poc_filings: PocFilings, unit: str | None) -> CompanyFilings:
    """Two yearly reports that each state the year's diluted average, read in one unit."""
    reports = []
    for year, shares in ((2024, 100 * _M), (2025, 104 * _M)):
        period = (date(year, 1, 1), date(year, 12, 31))
        report = poc_report(
            "10-K",
            date(year + 1, 2, 1),
            {period: {_REVENUE: 400}},
            counts={period: {_DILUTED: shares}},
        )
        reports.append(report if unit is None else as_read(report.printed, "Alpha", None, unit))
    return poc_filings(reports)


def test_a_share_count_is_kept_as_the_reports_state_it_and_makes_no_row(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """An average is neither a flow to subtract nor a balance (ADR 0052).

    Read in shares, each report's statement is kept with its unit, and no
    row, no fiscal year's sum and no twelve months are made of it.
    """
    filings = _counting(poc_report, poc_filings, SHARES)
    row = AgentRow(Figure.DILUTED_SHARES_AVERAGE, RowKind.READ_ANY, (Term(_DILUTED, 1),))

    loaded = load(filings, {}, (row,))

    stated = loaded.counts[Figure.DILUTED_SHARES_AVERAGE]
    assert [(each.rank, each.value, each.currency) for each in stated] == [
        (0, 100 * _M, SHARES),
        (1, 104 * _M, SHARES),
    ]
    assert Figure.DILUTED_SHARES_AVERAGE not in loaded.rows
    assert not loaded.twelve_months
    assert [loaded.sources[place].fact for each in stated for place in each.facts] == [
        fact for report in filings.reports for fact in report.facts.values()
    ]


def test_a_report_read_in_its_currency_states_no_share_count(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """A report is read in one unit: money, unless it is read for a share count."""
    filings = _counting(poc_report, poc_filings, None)
    row = AgentRow(Figure.DILUTED_SHARES_AVERAGE, RowKind.READ_ANY, (Term(_DILUTED, 1),))

    loaded = load(filings, {}, (row,))

    assert not loaded.counts
    assert all(report.unit is None for report in filings.reports)
    assert {fact.unit for report in filings.reports for fact in report.facts.values()} == {"USD"}


def test_a_year_printed_as_two_periods_has_no_share_count(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Two halves of a year are added up where they are money, and only there (ADR 0127)."""
    first = (date(2025, 1, 1), date(2025, 2, 9))
    second = (date(2025, 2, 10), date(2025, 12, 31))
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {first: {_REVENUE: 40}, second: {_REVENUE: 360}},
        counts={first: {_DILUTED: 90 * _M}, second: {_DILUTED: 100 * _M}},
    )

    counted = as_read(report.printed, "Alpha", None, SHARES)

    assert report.joined == {(date(2025, 1, 1), date(2025, 12, 31))}
    assert counted.joined == frozenset()
    assert {key[1:] for key in counted.facts} == {first, second}
