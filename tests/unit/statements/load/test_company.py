"""Tests for ``pyvalue.statements.load.company``: a company's reports put together.

The reports are made up by hand. The load as a whole, with its tables, is
tested in ``tests/integration/test_statements_load.py``; here is what needs
reports with sums the sample report does not have.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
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
