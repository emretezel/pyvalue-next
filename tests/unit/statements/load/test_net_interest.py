"""Tests for ``pyvalue.statements.load.net_interest``: what a report's own sums say of the line.

The reports are made up by hand, in the shape of the real ones of ADR 0061:
Emera's, whose net interest is a part of pretax income; TFI International's,
whose net line is the total of finance income less finance costs;
Burlington's, whose costs take the line away.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

import pytest

from pyvalue.sources.sec import SavedReport
from pyvalue.statements.decisions.mapping import (
    Direction,
    Kind,
    MappingRow,
    Shown,
    Sign,
    company_mapping,
)
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.reports import read_report

# The helper of tests/conftest.py that builds a small report by hand.
type MadeUpReport = Callable[
    [str, date, Mapping[int, Mapping[str, int]], Sequence[Mapping[str, Mapping[str, int]]]],
    SavedReport,
]

# One report's amounts by year and tag in millions, and its sections' sums.
type _Columns = Mapping[int, Mapping[str, int]]
type _Sums = Sequence[Mapping[str, Mapping[str, int]]]

_ALPHA: str = "0000001001"

_OPERATING: str = "us-gaap:OperatingIncomeLoss"
_OTHER: str = "us-gaap:OtherNonoperatingIncomeExpense"
_PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
_COSTS: str = "us-gaap:CostsAndExpenses"
_OTHER_COSTS: str = "us-gaap:OperatingExpenses"
_NONOPERATING: str = "us-gaap:NonoperatingIncomeExpense"
# Interest income less interest expense: the figure's reverse sign.
_INCOME_LESS_EXPENSE: str = "us-gaap:InterestIncomeExpenseNet"
_INCOME_LESS_EXPENSE_IFRS: str = "ifrs-full:FinanceIncomeCost"
# Interest expense less interest income: the figure's own sign.
_EXPENSE_LESS_INCOME: str = "us-gaap:InterestExpenseNet"
_FINANCE_INCOME: str = "ifrs-full:FinanceIncome"
_FINANCE_COSTS: str = "ifrs-full:FinanceCosts"


def _row(
    tag: str,
    figure: Figure,
    *,
    order: int = 1,
    direction: Direction = Direction.SAME,
    kind: Kind = Kind.STATES,
    company: str | None = None,
    sign: Sign | None = None,
    shown: Shown | None = None,
) -> MappingRow:
    """A row of the mapping file."""
    return MappingRow(
        tag, figure, kind, order, 1, direction, company, sign, shown, "", date(2026, 12, 9), "test"
    )


_NET: Figure = Figure.NET_INTEREST_EXPENSE
_ROWS: tuple[MappingRow, ...] = (
    _row(_INCOME_LESS_EXPENSE, _NET, direction=Direction.OPPOSITE, shown=Shown.ON_STATEMENT),
    _row(_INCOME_LESS_EXPENSE_IFRS, _NET, direction=Direction.OPPOSITE, shown=Shown.ON_STATEMENT),
    _row(_EXPENSE_LESS_INCOME, _NET, order=4, shown=Shown.ON_STATEMENT),
    _row(_FINANCE_COSTS, Figure.INTEREST_EXPENSE),
    _row(_FINANCE_INCOME, Figure.INTEREST_INCOME),
)

# Emera's shape: operating income and net interest give pretax income.
_INTO_PRETAX: _Sums = [{_PRETAX: {_OPERATING: 1, _INCOME_LESS_EXPENSE: 1}}]
# TFI International's: the net line is finance income less finance costs.
_OF_ITS_OWN: _Sums = [{_INCOME_LESS_EXPENSE_IFRS: {_FINANCE_INCOME: 1, _FINANCE_COSTS: -1}}]


def _says(report: SavedReport, rows: tuple[MappingRow, ...] = _ROWS) -> tuple[set[int], set[int]]:
    """The years whose column says "as typed", and those whose column says "turned"."""
    columns = read_report(report, company_mapping(rows, [_ALPHA]), "Alpha Corp").interest
    return {end.year for _, end in columns.as_typed}, {end.year for _, end in columns.turned}


@pytest.mark.parametrize(
    ("columns", "sums", "as_typed", "turned"),
    [
        # The made-up report of ADR 0061, typed right: 500 less 100 is 400.
        (
            {
                2021: {_OPERATING: 500, _INCOME_LESS_EXPENSE: -100, _PRETAX: 400},
                2020: {_OPERATING: 450, _INCOME_LESS_EXPENSE: -90, _PRETAX: 360},
            },
            _INTO_PRETAX,
            {2021, 2020},
            set(),
        ),
        # And typed reversed: 500 and 100 is not 400, in either column.
        (
            {
                2021: {_OPERATING: 500, _INCOME_LESS_EXPENSE: 100, _PRETAX: 400},
                2020: {_OPERATING: 450, _INCOME_LESS_EXPENSE: 90, _PRETAX: 360},
            },
            _INTO_PRETAX,
            set(),
            {2021, 2020},
        ),
        # One column of a report typed wrong, as Burlington's of March 2022.
        (
            {
                2021: {_OPERATING: 500, _INCOME_LESS_EXPENSE: 100, _PRETAX: 400},
                2020: {_OPERATING: 450, _INCOME_LESS_EXPENSE: -90, _PRETAX: 360},
            },
            _INTO_PRETAX,
            {2020},
            {2021},
        ),
        # The line as the total: income of 5 less costs of 78 is -73.
        (
            {2021: {_FINANCE_INCOME: 5, _FINANCE_COSTS: 78, _INCOME_LESS_EXPENSE_IFRS: -73}},
            _OF_ITS_OWN,
            {2021},
            set(),
        ),
        # TFI's report for 2021 types it +73.
        (
            {2021: {_FINANCE_INCOME: 5, _FINANCE_COSTS: 78, _INCOME_LESS_EXPENSE_IFRS: 73}},
            _OF_ITS_OWN,
            set(),
            {2021},
        ),
        # A part taken away, as in Burlington's costs: 1,000 less -128 is 1,128.
        (
            {2015: {_OTHER_COSTS: 1000, _INCOME_LESS_EXPENSE: -128, _COSTS: 1128}},
            [{_COSTS: {_OTHER_COSTS: 1, _INCOME_LESS_EXPENSE: -1}}],
            {2015},
            set(),
        ),
        (
            {2015: {_OTHER_COSTS: 1000, _INCOME_LESS_EXPENSE: 128, _COSTS: 1128}},
            [{_COSTS: {_OTHER_COSTS: 1, _INCOME_LESS_EXPENSE: -1}}],
            set(),
            {2015},
        ),
        # A tag in the figure's own sign, expense less income, typed as -100.
        (
            {2021: {_OPERATING: 500, _EXPENSE_LESS_INCOME: -100, _PRETAX: 400}},
            [{_PRETAX: {_OPERATING: 1, _EXPENSE_LESS_INCOME: -1}}],
            set(),
            {2021},
        ),
    ],
)
def test_a_sum_that_names_the_line_says_whether_it_is_typed_reversed(
    made_up_report: MadeUpReport,
    columns: _Columns,
    sums: _Sums,
    as_typed: set[int],
    turned: set[int],
) -> None:
    """A column says "as typed" where the sum holds, "turned" where only the line turned does."""
    report = made_up_report("0001001001-22-000001", date(2022, 2, 20), columns, sums)

    assert _says(report) == (as_typed, turned)


@pytest.mark.parametrize(
    ("columns", "sums"),
    [
        # The sum holds in no way: something else is wrong.
        ({2021: {_OPERATING: 500, _INCOME_LESS_EXPENSE: 100, _PRETAX: 450}}, _INTO_PRETAX),
        # Either line turned makes it hold: the sum does not say which is wrong.
        ({2021: {_OPERATING: 100, _INCOME_LESS_EXPENSE: 100, _PRETAX: 0}}, _INTO_PRETAX),
        # A line as small as the rounding of the sum holds both ways; so does none.
        ({2021: {_OPERATING: 500, _INCOME_LESS_EXPENSE: 1, _PRETAX: 500}}, _INTO_PRETAX),
        ({2021: {_OPERATING: 500, _INCOME_LESS_EXPENSE: 0, _PRETAX: 500}}, _INTO_PRETAX),
        # A part without an amount is not zero (ADR 0058): 500 and 100 would be the 600.
        (
            {2021: {_OPERATING: 500, _INCOME_LESS_EXPENSE: 100, _PRETAX: 600}},
            [{_PRETAX: {_OPERATING: 1, _INCOME_LESS_EXPENSE: 1, _OTHER: 1}}],
        ),
        # No sum names the line.
        (
            {2021: {_OPERATING: 500, _INCOME_LESS_EXPENSE: 100, _PRETAX: 400}},
            [{_PRETAX: {_OPERATING: 1}}],
        ),
        # Two sums that disagree: 500 less 100 is 400, and -100 and -20 is not the 80.
        (
            {
                2021: {
                    _OPERATING: 500,
                    _INCOME_LESS_EXPENSE: -100,
                    _PRETAX: 400,
                    _OTHER: -20,
                    _NONOPERATING: 80,
                }
            },
            [*_INTO_PRETAX, {_NONOPERATING: {_INCOME_LESS_EXPENSE: 1, _OTHER: 1}}],
        ),
    ],
)
def test_a_sum_that_cannot_tell_says_nothing(
    made_up_report: MadeUpReport, columns: _Columns, sums: _Sums
) -> None:
    """One column alone already proves little; a sum that is unclear proves nothing."""
    report = made_up_report("0001001001-22-000001", date(2022, 2, 20), columns, sums)

    assert _says(report) == (set(), set())


@pytest.mark.parametrize(
    "rows",
    [
        _ROWS,
        # With the company's sign row the load reads the costs as 78 (ADR 0049);
        # the report still typed them negative.
        (
            *_ROWS,
            _row(
                _FINANCE_COSTS,
                Figure.INTEREST_EXPENSE,
                company=f"SEC:{_ALPHA}",
                sign=Sign.NEGATIVE_IS_ERROR,
            ),
        ),
    ],
)
def test_a_sum_that_holds_beside_a_negative_interest_expense_proves_nothing(
    made_up_report: MadeUpReport, rows: tuple[MappingRow, ...]
) -> None:
    """TFI's report for 2022 types every finance line reversed: -5 less -78 is the +73."""
    report = made_up_report(
        "0001001001-23-000001",
        date(2023, 2, 20),
        {2022: {_FINANCE_INCOME: -5, _FINANCE_COSTS: -78, _INCOME_LESS_EXPENSE_IFRS: 73}},
        _OF_ITS_OWN,
    )

    assert _says(report, rows) == (set(), set())


def test_a_sum_that_names_another_tag_than_the_columns_line_says_nothing_of_it(
    made_up_report: MadeUpReport,
) -> None:
    """A report states the figure under one tag in one column and another in the next.

    The sum names the second tag. In 2021 the figure is the first tag's
    line, which no sum names, so the column says nothing.
    """
    sums: _Sums = [{_NONOPERATING: {_EXPENSE_LESS_INCOME: -1, _OTHER: 1}}]
    report = made_up_report(
        "0001001001-22-000001",
        date(2022, 2, 20),
        {
            2021: {
                _INCOME_LESS_EXPENSE: -100,
                _EXPENSE_LESS_INCOME: 30,
                _OTHER: 10,
                _NONOPERATING: -20,
            },
            2020: {_EXPENSE_LESS_INCOME: 25, _OTHER: 5, _NONOPERATING: -20},
        },
        sums,
    )

    assert _says(report) == ({2020}, set())


def test_a_figure_added_up_from_parts_has_no_one_line_to_judge(
    made_up_report: MadeUpReport,
) -> None:
    """Where the mapping adds net interest up from two lines, no sum says anything of it."""
    parts = (
        _row(_FINANCE_COSTS, _NET, kind=Kind.PART),
        _row(_FINANCE_INCOME, _NET, kind=Kind.PART, direction=Direction.OPPOSITE),
    )
    report = made_up_report(
        "0001001001-22-000001",
        date(2022, 2, 20),
        {2021: {_FINANCE_INCOME: 5, _FINANCE_COSTS: 78, _INCOME_LESS_EXPENSE_IFRS: -73}},
        _OF_ITS_OWN,
    )

    assert _says(report, parts) == (set(), set())
