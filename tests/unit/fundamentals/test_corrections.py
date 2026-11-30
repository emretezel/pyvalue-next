"""Tests for ``pyvalue.fundamentals.corrections``: reading the corrections file of ADR 0036.

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.fundamentals.corrections import (
    Action,
    Correction,
    packaged_corrections,
    read_corrections,
)
from pyvalue.fundamentals.errors import FundamentalsError
from pyvalue.providers.statements import Figure, Statement

_HEADER: str = (
    "isin,statement,period_end,months,action,figure,value,replaces,company,decided_on,"
    "decided_by,evidence\n"
)

# A negative short-term investment that the report prints as positive.
_SET: str = (
    "US0378331005,balance_sheet,2019-09-28,,set,short_term_investments,51713000000,"
    "-51713000000,Apple Inc,2026-12-28,agent,10-K 2019 p. 31: marketable securities 51713\n"
)
# A first year that the annual report shows is twelve months long.
_KEEP: str = (
    "US5949181045,income_statement,2016-06-30,12,keep,,,,Microsoft Corp,2026-12-28,author,"
    "10-K 2016 p. 52: year ended June 30\n"
)


def _write(tmp_path: Path, *rows: str) -> Path:
    """Write a corrections file with the given rows and return its path."""
    path = tmp_path / "correction.csv"
    path.write_text(_HEADER + "".join(rows), encoding="utf-8")
    return path


def _row(**cells: str) -> str:
    """Return the line of a valid ``set`` row with some cells replaced."""
    row = {
        "isin": "US0378331005",
        "statement": "cash_flow_statement",
        "period_end": "2024-09-28",
        "months": "3",
        "action": "set",
        "figure": "capital_expenditure",
        "value": "2908000000",
        "replaces": "2900000000",
        "company": "Apple Inc",
        "decided_on": "2026-12-28",
        "decided_by": "agent",
        "evidence": "10-Q p. 5",
    }
    row.update(cells)
    return ",".join(row.values()) + "\n"


def test_a_row_reads_into_a_correction(tmp_path: Path) -> None:
    """Every column, in the order of the file."""
    assert read_corrections(_write(tmp_path, _SET, _KEEP)) == (
        Correction(
            isin="US0378331005",
            statement=Statement.BALANCE_SHEET,
            period_end=date(2019, 9, 28),
            months=None,
            action=Action.SET,
            figure=Figure.SHORT_TERM_INVESTMENTS,
            value=51_713_000_000,
            replaces=-51_713_000_000,
            company="Apple Inc",
            decided_on=date(2026, 12, 28),
            decided_by="agent",
            evidence="10-K 2019 p. 31: marketable securities 51713",
        ),
        Correction(
            isin="US5949181045",
            statement=Statement.INCOME,
            period_end=date(2016, 6, 30),
            months=12,
            action=Action.KEEP,
            figure=None,
            value=None,
            replaces=None,
            company="Microsoft Corp",
            decided_on=date(2026, 12, 28),
            decided_by="author",
            evidence="10-K 2016 p. 52: year ended June 30",
        ),
    )


def test_a_correction_names_its_row(tmp_path: Path) -> None:
    """The statement, the date and the length: what the tables and the report name."""
    (correction,) = read_corrections(_write(tmp_path, _row()))

    assert correction.row == (Statement.CASH_FLOW, date(2024, 9, 28), 3)


def test_a_file_with_only_the_header_corrects_nothing(tmp_path: Path) -> None:
    """That is how the file starts."""
    assert read_corrections(_write(tmp_path)) == ()


def test_the_shipped_file_is_read() -> None:
    """It is package data, and every row in it is valid."""
    assert isinstance(packaged_corrections(), tuple)


@pytest.mark.parametrize(
    ("cells", "read"),
    [
        pytest.param({"action": "empty", "value": ""}, (Action.EMPTY, None, 2_900_000_000)),
        pytest.param({"replaces": ""}, (Action.SET, 2_908_000_000, None)),
        pytest.param(
            {"action": "leave_out", "figure": "", "value": "", "replaces": ""},
            (Action.LEAVE_OUT, None, None),
        ),
        pytest.param({"value": "-120", "months": "9"}, (Action.SET, -120, 2_900_000_000)),
        pytest.param({"value": "0", "replaces": "0"}, (Action.SET, 0, 0)),
    ],
    ids=[
        "empty names what it empties",
        "set fills a figure the payload lacks",
        "leave out a whole row",
        "an interim capex may be negative",
        "set the value the payload gives, so that no check empties it",
    ],
)
def test_each_action_reads_what_it_needs(
    tmp_path: Path, cells: dict[str, str], read: tuple[Action, int | None, int | None]
) -> None:
    """``set`` has a value, ``empty`` the value it empties, a whole-row action neither."""
    (correction,) = read_corrections(_write(tmp_path, _row(**cells)))

    assert (correction.action, correction.value, correction.replaces) == read


@pytest.mark.parametrize(
    ("cells", "message"),
    [
        pytest.param({"isin": "US0378331006"}, "is not a valid ISIN", id="a wrong check digit"),
        pytest.param(
            {"statement": "income"}, "the statement must be one of", id="a statement not a table"
        ),
        pytest.param({"period_end": "2024-9-28"}, "is not a date", id="a date not ISO"),
        pytest.param({"months": "12.0"}, "3, 6, 9 or 12 months long", id="months not a length"),
        pytest.param({"months": ""}, "3, 6, 9 or 12 months long", id="a flow without months"),
        pytest.param(
            {"statement": "balance_sheet", "figure": "cash", "months": "3"},
            "a balance sheet has no length",
            id="a balance sheet with months",
        ),
        pytest.param({"action": "fix"}, "the action must be one of", id="an unknown action"),
        pytest.param(
            {"action": "keep", "figure": "", "value": "", "replaces": ""},
            "no check leaves out an interim",
            id="keep on an interim flow row",
        ),
        pytest.param({"figure": "revenue"}, "not a figure of the cash_flow", id="another table"),
        pytest.param({"figure": "capex"}, "the figure must be one of", id="an unknown figure"),
        pytest.param(
            {"action": "leave_out", "value": "", "replaces": ""},
            "leave the figure empty",
            id="a whole-row action with a figure",
        ),
        pytest.param({"value": ""}, "needs the value to store", id="set without a value"),
        # Quoted, as a spreadsheet writes it.
        pytest.param({"value": '"1,200"'}, "is not a whole number", id="a thousands separator"),
        pytest.param({"value": "1200.5"}, "is not a whole number", id="decimals"),
        pytest.param({"value": "+1200"}, "is not a whole number", id="a plus sign"),
        pytest.param({"replaces": "1e9"}, "is not a whole number", id="an exponent"),
        pytest.param(
            {"value": "-5", "months": "12"},
            "capital_expenditure cannot be -5",
            id="a yearly capex below zero",
        ),
        pytest.param(
            {"statement": "balance_sheet", "months": "", "figure": "total_assets", "value": "0"},
            "total_assets cannot be 0",
            id="total assets of zero",
        ),
        pytest.param(
            {"value": "100000000000000000"}, "too large to be a figure", id="an absurd value"
        ),
        pytest.param({"action": "empty"}, "only 'set' stores a value", id="empty with a value"),
        pytest.param(
            {"action": "empty", "value": "", "replaces": ""},
            "must say which value it empties",
            id="empty without what it empties",
        ),
        pytest.param(
            {"action": "leave_out", "figure": "", "value": ""},
            "replaces no value",
            id="a whole-row action that replaces a value",
        ),
        pytest.param({"company": " "}, "must both be filled in", id="no company"),
        pytest.param({"evidence": ""}, "must both be filled in", id="no evidence"),
        pytest.param({"decided_by": "claude"}, "must be 'agent' or 'author'", id="who decided"),
        pytest.param({"decided_on": "28.12.2026"}, "is not a date", id="the day not ISO"),
    ],
)
def test_an_invalid_row_is_refused_by_its_number(
    tmp_path: Path, cells: dict[str, str], message: str
) -> None:
    """A file has no constraints of its own, so each row is checked; row 1 is the header."""
    with pytest.raises(FundamentalsError, match=message) as refused:
        read_corrections(_write(tmp_path, _SET, _row(**cells)))

    assert "row 3" in str(refused.value)


def test_a_row_with_another_number_of_cells_is_refused(tmp_path: Path) -> None:
    """The shared reader of committed files checks it."""
    with pytest.raises(FundamentalsError, match="has 11 cells where 12 are expected"):
        read_corrections(_write(tmp_path, _row().replace(",10-Q p. 5", "")))


def test_a_wrong_header_is_refused(tmp_path: Path) -> None:
    """A column moved or renamed would read every row wrongly."""
    path = tmp_path / "correction.csv"
    path.write_text(_HEADER.replace("replaces", "was"), encoding="utf-8")

    with pytest.raises(FundamentalsError, match="the first row must be"):
        read_corrections(path)


def test_two_rows_on_one_figure_are_refused(tmp_path: Path) -> None:
    """The file must say which value holds."""
    with pytest.raises(FundamentalsError, match="row 2 already corrects capital_expenditure"):
        read_corrections(_write(tmp_path, _row(), _row(value="1")))


def test_two_whole_row_actions_on_one_row_are_refused(tmp_path: Path) -> None:
    """A row cannot be both kept and left out."""
    keep = _row(months="12", action="keep", figure="", value="", replaces="")
    leave = _row(months="12", action="leave_out", figure="", value="", replaces="")

    with pytest.raises(FundamentalsError, match="row 2 already corrects this row"):
        read_corrections(_write(tmp_path, keep, leave))


@pytest.mark.parametrize("leave_first", [True, False], ids=["leave out first", "set first"])
def test_a_row_left_out_has_no_figure_to_correct(tmp_path: Path, leave_first: bool) -> None:
    """Setting a figure of a row that is left out says two things about one row."""
    leave = _row(action="leave_out", figure="", value="", replaces="")
    rows = (leave, _row()) if leave_first else (_row(), leave)

    with pytest.raises(FundamentalsError, match="one of them leaves it out"):
        read_corrections(_write(tmp_path, *rows))


def test_rows_of_one_security_on_different_figures_and_rows_are_read(tmp_path: Path) -> None:
    """A security has a row per correction; a row kept may have figures set too."""
    keep = _row(months="12", action="keep", figure="", value="", replaces="")
    yearly = _row(months="12", value="9000000000", replaces="")
    other_figure = _row(figure="dividends_paid", value="3800000000", replaces="")
    other_length = _row(months="6")

    assert (
        len(read_corrections(_write(tmp_path, keep, yearly, _row(), other_figure, other_length)))
        == 5
    )
