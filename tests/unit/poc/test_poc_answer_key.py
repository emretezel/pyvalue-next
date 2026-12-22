"""Tests for ``pyvalue.poc.answer_key``: the known answers, and a state held against them.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date
from pathlib import Path

import pytest

from pyvalue.poc.answer_key import (
    KeyRow,
    Mark,
    Period,
    agrees,
    packaged_answer_key,
    read_answer_key,
    score,
)
from pyvalue.poc.companies import FIRST_SEVEN, Company
from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping
from pyvalue.poc.output import SCORE_FILE
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pipeline import score_companies
from pyvalue.statements.figures import Figure

type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]
type SaveSample = Callable[[Path, str, date, str, Mapping[bytes, bytes]], Path]

_M: int = 1_000_000
_REVENUE: str = "us-gaap:Revenues"
_CASH: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
_HEADER: str = (
    "company,number,figure,period,first_day,last_day,expected,amount,label,filing,read_on,note\n"
)


def _row(
    figure: Figure,
    period: Period,
    last_day: date,
    amount: int | None,
    first_day: date | None = None,
) -> KeyRow:
    """Make a known answer about Alpha, in millions."""
    return KeyRow(
        "Alpha",
        "0000001001",
        figure,
        period,
        first_day,
        last_day,
        None if amount is None else amount * _M,
        "",
        "",
        "",
    )


def test_the_shipped_key_is_about_the_trials_companies_and_names_where_each_answer_was_read() -> (
    None
):
    """Read in the pages the companies filed, with Nvidia and Adobe in each kind of period.

    It is about the seven companies the trial was built on, and none of the
    30 it was widened to (ADR 0077).
    """
    key = packaged_answer_key()
    numbers = {company.number for company in FIRST_SEVEN}

    assert len(key) == 36
    assert {row.number for row in key} == numbers
    assert all(row.filing for row in key)
    for number in ("0001045810", "0000796343"):
        periods = {row.period for row in key if row.number == number}
        assert {Period.FISCAL_YEAR, Period.TRAILING} <= periods
    assert any(row.period is Period.QUARTER for row in key)
    assert sum(1 for row in key if row.amount is None) == 1


def test_an_amount_agrees_within_a_thousandth_or_a_million() -> None:
    """Nvidia prints 96,221 for a quarter whose two years to date differ by 96,222."""
    assert agrees(96_222 * _M, 96_221 * _M)
    assert agrees(302_970 * _M + 300 * _M, 302_970 * _M)
    assert not agrees(39_000 * _M, 38_534 * _M)
    assert not agrees(-8 * _M, 8 * _M)


def test_a_state_is_marked_right_wrong_or_absent_against_each_row(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """By fiscal year, for the trailing twelve months, on the newest balance sheet, by quarter."""
    loaded = load(
        poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)}, balance={_CASH: (50,) * 4})),
        poc_mapping,
    )
    year_end = date(2025, 12, 31)
    rows = (
        _row(Figure.REVENUE, Period.FISCAL_YEAR, year_end, 420),
        _row(Figure.REVENUE, Period.FISCAL_YEAR, year_end, 400),
        _row(Figure.REVENUE, Period.FISCAL_YEAR, date(2024, 12, 31), 400),
        _row(Figure.REVENUE, Period.TRAILING, year_end, 420),
        _row(Figure.REVENUE, Period.TRAILING, date(2026, 3, 31), 450),
        _row(Figure.CASH, Period.TRAILING, year_end, 50),
        _row(Figure.REVENUE, Period.QUARTER, date(2025, 6, 30), 110, date(2025, 4, 1)),
        _row(Figure.REVENUE, Period.QUARTER, date(2025, 6, 30), 210, date(2025, 1, 1)),
        _row(Figure.CAPITAL_EXPENDITURE, Period.FISCAL_YEAR, year_end, 20),
        _row(Figure.CAPITAL_EXPENDITURE, Period.FISCAL_YEAR, year_end, None),
        _row(Figure.REVENUE, Period.FISCAL_YEAR, year_end, None),
    )

    scored = score(loaded, rows)

    assert [(each.mark, None if each.actual is None else each.actual // _M) for each in scored] == [
        (Mark.RIGHT, 420),
        (Mark.WRONG, 420),
        # A year the company has no reports for.
        (Mark.ABSENT, None),
        (Mark.RIGHT, 420),
        # Twelve months that end on another day than the state's newest period.
        (Mark.ABSENT, None),
        (Mark.RIGHT, 50),
        (Mark.RIGHT, 110),
        # No year to date is stored, so none is found.
        (Mark.ABSENT, None),
        (Mark.ABSENT, None),
        # The report prints no such line, and the state has none: right.
        (Mark.RIGHT, None),
        # It prints none, and the state has one: one too many.
        (Mark.WRONG, 420),
    ]


def test_a_gap_the_agent_settled_as_not_printed_is_told_from_one_still_open(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The report prints capital expenditure of 20; a row that says it prints none is wrong."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)}))
    key = (_row(Figure.CAPITAL_EXPENDITURE, Period.FISCAL_YEAR, date(2025, 12, 31), 20),)
    said = AgentRow(Figure.CAPITAL_EXPENDITURE, RowKind.NOT_PRINTED)
    for_2024 = AgentRow(Figure.CAPITAL_EXPENDITURE, RowKind.NOT_PRINTED, until=date(2024, 12, 31))
    other = AgentRow(Figure.REVENUE, RowKind.AS_LOADED)

    def mark(*rows: AgentRow) -> Mark:
        return score(load(filings, poc_mapping, rows), key, rows)[0].mark

    assert mark() is Mark.ABSENT
    assert mark(said) is Mark.SAID_NOT_PRINTED
    # A row for other years, or for another figure, settles nothing here.
    assert mark(for_2024, other) is Mark.ABSENT


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (
            "A,1,sales,fiscal_year,,2025-12-31,amount,1,,f,2026-12-17,\n",
            "is not a figure or a period",
        ),
        ("A,1,revenue,decade,,2025-12-31,amount,1,,f,2026-12-17,\n", "is not a figure or a period"),
        ("A,1,shares_outstanding,fiscal_year,,2025-12-31,amount,1,,f,2026-12-17,\n", "share count"),
        ("A,1,revenue,fiscal_year,,2025-12-31,amount,,,f,2026-12-17,\n", "expected is amount"),
        (
            "A,1,revenue,fiscal_year,,2025-12-31,not_printed,5,,f,2026-12-17,\n",
            "expected is amount",
        ),
        ("A,1,revenue,fiscal_year,,2025-12-31,maybe,5,,f,2026-12-17,\n", "expected is amount"),
        ("A,1,revenue,quarter,,2025-12-31,amount,5,,f,2026-12-17,\n", "a quarter has a first day"),
        (
            "A,1,revenue,fiscal_year,2025-01-01,2025-12-31,amount,5,,f,2026-12-17,\n",
            "a quarter has",
        ),
        ("A,1,revenue,fiscal_year,,2025,amount,5,,f,2026-12-17,\n", "last_day must be a day"),
        ("A,1,revenue,fiscal_year,,2025-12-31,amount,5.5,,f,2026-12-17,\n", "whole units"),
        ("A,1,revenue,fiscal_year,,2025-12-31,amount,5,,f,today,\n", "read_on must be a day"),
    ],
)
def test_a_row_of_the_key_that_cannot_be_meant_is_refused(
    tmp_path: Path, row: str, message: str
) -> None:
    """A key that is read wrong would mark every state wrong."""
    path = tmp_path / "answer_key.csv"
    path.write_text(_HEADER + row, encoding="utf-8")

    with pytest.raises(PocError, match=message):
        read_answer_key(path)


def test_the_companies_are_scored_from_their_saved_reports_and_the_marks_are_written(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """The sample's revenue of 1,000 against a key of three rows."""
    alpha = Company("Alpha", "0000001001")
    sources = tmp_path / "sources"
    save_sample(
        sources / "sec" / "filings" / alpha.number,
        "10-K",
        date(2026, 2, 20),
        "0001001001-26-000003",
        {},
    )
    year_end = date(2025, 12, 31)
    key = (
        _row(Figure.REVENUE, Period.FISCAL_YEAR, year_end, 1000),
        _row(Figure.REVENUE, Period.FISCAL_YEAR, year_end, 900),
        _row(Figure.INTEREST_EXPENSE, Period.FISCAL_YEAR, year_end, 8),
    )

    outcome = score_companies(sources, tmp_path / "poc", companies=[alpha], key=key)

    assert outcome.marks == {Mark.RIGHT: 1, Mark.WRONG: 1, Mark.ABSENT: 1}
    assert outcome.agent_rows == 0
    assert outcome.file == tmp_path / "poc" / SCORE_FILE
    assert outcome.file.read_text(encoding="utf-8").splitlines()[:2] == [
        "company,number,figure,period,first_day,last_day,mark,expected,actual,label,filing,note",
        "Alpha,0000001001,revenue,fiscal_year,,2025-12-31,right,1000000000,1000000000,,,",
    ]
