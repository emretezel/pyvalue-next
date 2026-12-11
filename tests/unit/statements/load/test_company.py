"""Tests for ``pyvalue.statements.load.company``: a company's reports put together.

The reports are made up by hand. The load as a whole, with its tables, is
tested in ``tests/integration/test_statements_load.py``; here is what needs
reports with sums the sample report does not have.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date

import pytest

from pyvalue.db import FoundAs
from pyvalue.sources.sec import FoundBy, SavedReport
from pyvalue.statements.decisions.mapping import (
    Direction,
    Kind,
    MappingRow,
    Shown,
    company_mapping,
)
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.company import CompanyReports, CompanyRows, load_company
from pyvalue.statements.load.result import FindingKind

# The helper of tests/conftest.py that builds a small report by hand.
type MadeUpReport = Callable[
    [str, date, Mapping[int, Mapping[str, int]], Sequence[Mapping[str, Mapping[str, int]]]],
    SavedReport,
]

_ALPHA: str = "0000001001"
_M: int = 1_000_000

_OPERATING: str = "us-gaap:OperatingIncomeLoss"
# Interest income less interest expense: the reverse of the figure's sign.
_NET_INTEREST: str = "us-gaap:InterestIncomeExpenseNet"
_PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)

_ROWS: tuple[MappingRow, ...] = (
    MappingRow(
        _NET_INTEREST,
        Figure.NET_INTEREST_EXPENSE,
        Kind.STATES,
        1,
        1,
        Direction.OPPOSITE,
        None,
        None,
        Shown.ON_STATEMENT,
        "",
        date(2026, 12, 9),
        "test",
    ),
)

# Operating income and net interest give pretax income.
_SUMS: Mapping[str, Mapping[str, int]] = {_PRETAX: {_OPERATING: 1, _NET_INTEREST: 1}}


def _loaded(*reports: SavedReport) -> CompanyRows:
    """Put Alpha Corp's reports together."""
    company = CompanyReports(1, "Alpha Corp", ((_ALPHA, FoundBy.TICKER),), reports)
    return load_company(company, company_mapping(_ROWS, [_ALPHA]), 1, 1)


def _net_interest(rows: CompanyRows) -> dict[int, tuple[int, FoundAs]]:
    """The stored net interest expense by year, in millions, with how it was found."""
    return {
        each.last_day.year: (each.amount // _M, each.found_as)
        for each in rows.figures
        if each.figure == Figure.NET_INTEREST_EXPENSE.value
    }


def _sign_differs(rows: CompanyRows) -> list[int]:
    """The years two reports state with opposite signs, where nothing settled which is right."""
    return [
        each.last_day.year
        for each in rows.findings
        if each.kind is FindingKind.SIGN_DIFFERS and each.last_day is not None
    ]


@pytest.mark.parametrize(
    ("sums", "stored", "differs"),
    [
        # The newer report's own sums say "turned" in both columns: 500 and
        # 100 is not 400. It is turned, and agrees with the older report.
        (
            [_SUMS],
            {
                2023: (80, FoundAs.STATED),
                2024: (90, FoundAs.SIGN_CORRECTED),
                2025: (100, FoundAs.SIGN_CORRECTED),
            },
            [],
        ),
        # Without a sum nothing settles it: the newer report wins with its
        # sign, and the year the two disagree on is reported.
        (
            [{}],
            {
                2023: (80, FoundAs.STATED),
                2024: (-90, FoundAs.STATED),
                2025: (-100, FoundAs.STATED),
            },
            [2024],
        ),
    ],
)
def test_a_newer_report_that_types_net_interest_reversed_does_not_win_with_it(
    made_up_report: MadeUpReport,
    sums: Sequence[Mapping[str, Mapping[str, int]]],
    stored: dict[int, tuple[int, FoundAs]],
    differs: list[int],
) -> None:
    """ADR 0061: a report's own sums tell a net-interest line typed with the reverse sign."""
    older = made_up_report(
        "0001001001-25-000001",
        date(2025, 2, 20),
        {
            2024: {_OPERATING: 450, _NET_INTEREST: -90, _PRETAX: 360},
            2023: {_OPERATING: 400, _NET_INTEREST: -80, _PRETAX: 320},
        },
        sums,
    )
    newer = made_up_report(
        "0001001001-26-000001",
        date(2026, 2, 20),
        {
            2025: {_OPERATING: 500, _NET_INTEREST: 100, _PRETAX: 400},
            2024: {_OPERATING: 450, _NET_INTEREST: 90, _PRETAX: 360},
        },
        sums,
    )

    rows = _loaded(older, newer)

    assert _net_interest(rows) == stored
    assert _sign_differs(rows) == differs


_BUYBACKS: str = "us-gaap:PaymentsForRepurchaseOfCommonStock"
_INCOME_TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
_INTEREST_EXPENSE: str = "us-gaap:InterestExpense"


def _states(tag: str, figure: Figure) -> MappingRow:
    """A row by which a tag states a figure."""
    return MappingRow(
        tag,
        figure,
        Kind.STATES,
        1,
        1,
        Direction.SAME,
        None,
        None,
        None,
        "",
        date(2026, 12, 10),
        "test",
    )


def _to_date(report: SavedReport, end: date) -> SavedReport:
    """A made-up yearly report as a quarterly one: its column is the year to date of a day."""
    facts = tuple(replace(fact, end=end) for fact in report.instance.facts)
    return replace(report, form="10-Q", instance=replace(report.instance, facts=facts))


def test_a_negative_fourth_quarter_within_rounding_is_zero_only_where_the_figure_cannot_be_negative(
    made_up_report: MadeUpReport,
) -> None:
    """ADR 0063: 2,013 for nine months and 2,012 for the year, of buybacks and of income tax."""
    amounts = {_BUYBACKS: 2013, _INCOME_TAX: 2013}
    nine_months = _to_date(
        made_up_report("0001001001-25-000009", date(2025, 11, 5), {2025: amounts}, [{}]),
        date(2025, 9, 30),
    )
    yearly = made_up_report(
        "0001001001-26-000001",
        date(2026, 2, 20),
        {2025: {_BUYBACKS: 2012, _INCOME_TAX: 2012}},
        [{}],
    )
    mapping = company_mapping(
        (_states(_BUYBACKS, Figure.SHARE_REPURCHASES), _states(_INCOME_TAX, Figure.INCOME_TAX)),
        [_ALPHA],
    )
    company = CompanyReports(1, "Alpha Corp", ((_ALPHA, FoundBy.TICKER),), (nine_months, yearly))

    rows = load_company(company, mapping, 1, 1)

    fourth_quarter = {
        each.figure: each.amount // _M
        for each in rows.figures
        if each.first_day == date(2025, 10, 1)
    }
    assert fourth_quarter == {
        Figure.SHARE_REPURCHASES.value: 0,
        Figure.INCOME_TAX.value: -1,
    }
    assert not [each for each in rows.findings if each.kind is FindingKind.SUBTRACTED_NEGATIVE]


def test_a_quarter_that_would_be_negative_is_inside_a_longer_row_and_still_reported(
    made_up_report: MadeUpReport,
) -> None:
    """ADR 0064, CF Industries' interest expense of 2022: 323, 369 and 344 to date.

    Income tax is given the same amounts: it can be negative, and keeps its
    fourth quarter of -25.
    """

    def report(filing: str, filed_on: date, amount: int) -> SavedReport:
        amounts = {_INTEREST_EXPENSE: amount, _INCOME_TAX: amount}
        return made_up_report(filing, filed_on, {2025: amounts}, [{}])

    half_year = _to_date(report("0001001001-25-000006", date(2025, 8, 5), 323), date(2025, 6, 30))
    nine_months = _to_date(
        report("0001001001-25-000009", date(2025, 11, 5), 369), date(2025, 9, 30)
    )
    yearly = report("0001001001-26-000001", date(2026, 2, 20), 344)
    mapping = company_mapping(
        (
            _states(_INTEREST_EXPENSE, Figure.INTEREST_EXPENSE),
            _states(_INCOME_TAX, Figure.INCOME_TAX),
        ),
        [_ALPHA],
    )
    reports = (half_year, nine_months, yearly)
    company = CompanyReports(1, "Alpha Corp", ((_ALPHA, FoundBy.TICKER),), reports)

    rows = load_company(company, mapping, 1, 1)

    stored: dict[str, list[tuple[date | None, int, FoundAs]]] = {}
    for each in rows.figures:
        stored.setdefault(each.figure, []).append(
            (each.first_day, each.amount // _M, each.found_as)
        )
    assert stored == {
        # The nine months are not used: the second half is one row.
        Figure.INTEREST_EXPENSE.value: [
            (date(2025, 1, 1), 323, FoundAs.STATED),
            (date(2025, 7, 1), 21, FoundAs.SUBTRACTED),
        ],
        Figure.INCOME_TAX.value: [
            (date(2025, 1, 1), 323, FoundAs.STATED),
            (date(2025, 7, 1), 46, FoundAs.SUBTRACTED),
            (date(2025, 10, 1), -25, FoundAs.SUBTRACTED),
        ],
    }
    # The fourth quarter has no row of its own, and is told as before.
    assert [
        (each.figure, each.first_day, each.last_day, each.amount)
        for each in rows.findings
        if each.kind is FindingKind.SUBTRACTED_NEGATIVE
    ] == [(Figure.INTEREST_EXPENSE.value, date(2025, 10, 1), date(2025, 12, 31), -25 * _M)]


def test_a_company_that_prints_interest_as_one_net_line_gets_its_ebit(
    made_up_report: MadeUpReport,
) -> None:
    """ADR 0066: pretax income of 400 and a net interest expense of 100 give an EBIT of 500.

    The report types the line as interest income less interest expense, so
    as -100. The stored row is traced to both lines.
    """
    report = made_up_report(
        "0001001001-26-000001",
        date(2026, 2, 20),
        {2025: {_NET_INTEREST: -100, _PRETAX: 400}},
        [{}],
    )
    mapping = company_mapping((*_ROWS, _states(_PRETAX, Figure.PRETAX_INCOME)), [_ALPHA])
    company = CompanyReports(1, "Alpha Corp", ((_ALPHA, FoundBy.TICKER),), (report,))

    rows = load_company(company, mapping, 1, 1)

    assert [
        (each.first_day, each.last_day, each.amount // _M, each.found_as)
        for each in rows.figures
        if each.figure == Figure.EBIT.value
    ] == [(date(2025, 1, 1), date(2025, 12, 31), 500, FoundAs.WORKED_OUT)]
    tag_of = {fact.fact_id: fact.tag for fact in rows.facts}
    assert sorted(
        tag_of[each.fact_id] for each in rows.sources if each.figure == Figure.EBIT.value
    ) == sorted([_NET_INTEREST, _PRETAX])
