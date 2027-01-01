"""Tests for ``pyvalue.poc.screen``: the gates, and that the document says the same.

Author: Emre Tezel
"""

import re
from pathlib import Path

from pyvalue.poc.screen import GATES, TEN_YEARS, Gate, needs, read_trailing, years_read
from pyvalue.statements.figures import SHARE_COUNTS, Figure

# tests/unit/poc/test_screen.py -> tests/unit/poc -> tests/unit -> tests -> root.
_DOCUMENT: Path = Path(__file__).resolve().parents[3] / "docs" / "qarp-screen.md"

# A row of the document's table of gates: its number, then the gate's name.
_ROW: re.Pattern[str] = re.compile(r"^\| (\d+) \| `([a-z_]+)` \|")


def _document_rows() -> dict[str, list[str]]:
    """Return the cells of each gate's row in the document, by the gate's name."""
    rows: dict[str, list[str]] = {}
    for line in _DOCUMENT.read_text(encoding="utf-8").splitlines():
        found = _ROW.match(line)
        if found:
            rows[found.group(2)] = [cell.strip() for cell in line.strip("|").split("|")]
    return rows


def _figures_cell(rows: dict[str, list[str]], gate: Gate) -> str:
    """Return the figures a gate's row names, following "As gate 1" to that gate's row."""
    cell = rows[gate.key][5].lower()
    referred = re.fullmatch(r"as gate (\d+)", cell)
    if referred:
        return rows[GATES[int(referred.group(1)) - 1].key][5].lower()
    return cell


def test_there_are_fourteen_gates_each_named_once() -> None:
    """The legacy screen has 14 gates; the ranking metrics are left out."""
    keys = [gate.key for gate in GATES]

    assert len(keys) == 14
    assert len(set(keys)) == 14


def test_the_document_lists_the_same_gates_in_the_same_order() -> None:
    """The document is what a person reads, and the table what the check reads."""
    assert list(_document_rows()) == [gate.key for gate in GATES]


def test_the_document_names_every_input_of_every_checked_gate() -> None:
    """A gate's row names what the table says it reads, in the same words."""
    rows = _document_rows()

    for gate in GATES:
        if not gate.checked:
            continue
        named = _figures_cell(rows, gate)
        missing = [need.name for need in gate.needs if need.name not in named]
        assert missing == [], f"{gate.key}: the document does not name {missing}"


def test_the_document_gives_each_gate_the_periods_the_table_gives_it() -> None:
    """Ten fiscal years, fewer, or the trailing twelve months."""
    rows = _document_rows()

    for gate in GATES:
        periods = rows[gate.key][6].lower()
        # Gate 11 too, which the first trial does not check: the second
        # works it out from the years the table names (ADR 0170).
        if gate.fiscal_years:
            assert f"{gate.fiscal_years} fiscal years" in periods, gate.key
        assert ("trailing twelve months" in periods) == gate.trailing, gate.key


def test_no_gate_reads_more_than_ten_years() -> None:
    """Ten fiscal years is the window for every metric (ADR 0040, ADR 0048)."""
    assert max(gate.fiscal_years for gate in GATES) == TEN_YEARS


def test_a_gate_that_is_not_checked_reads_nothing_of_the_statements() -> None:
    """The share count is left out of the trial, with its gate."""
    unchecked = [gate for gate in GATES if not gate.checked]

    assert [gate.key for gate in unchecked] == ["share_count_growth"]
    assert all(gate.needs == () for gate in unchecked)
    # A change over five years needs both ends, as gate 13 (ADR 0170).
    assert [gate.fiscal_years for gate in unchecked] == [6]


def test_no_input_is_a_share_count() -> None:
    """Share counts have a table and rules of their own, and are not loaded here."""
    read = {figure for need in needs() for figure in need.any_of}

    assert not read & SHARE_COUNTS


def test_an_input_is_listed_once_with_its_longest_window() -> None:
    """Operating profit is read by nine gates: for ten years, and for twelve months."""
    by_name = {need.name: need for need in needs()}

    assert len(by_name) == len(needs())
    operating = by_name["operating profit"]
    assert operating.any_of == (Figure.OPERATING_INCOME, Figure.EBIT)
    assert years_read(operating) == TEN_YEARS
    assert read_trailing(operating)


def test_interest_is_read_for_the_trailing_twelve_months_only() -> None:
    """Only the debt-service gate reads it, and that gate reads no fiscal year."""
    interest = next(need for need in needs() if need.name == "interest expense")

    assert years_read(interest) == 0
    assert read_trailing(interest)


def test_interest_has_the_non_operating_line_as_its_last_resort() -> None:
    """ADR 0076: a company that prints no interest line is read from its non-operating line."""
    by_name = {need.name: need for need in needs()}
    interest = by_name["interest expense"]

    assert interest.any_of == (Figure.INTEREST_EXPENSE, Figure.NET_INTEREST_EXPENSE)
    assert interest.last_resort == (Figure.NONOPERATING_INCOME,)
    assert interest.served_by == (
        Figure.INTEREST_EXPENSE,
        Figure.NET_INTEREST_EXPENSE,
        Figure.NONOPERATING_INCOME,
    )
    # No other input has one: an input without it is served by what it means, and no more.
    assert [name for name, need in by_name.items() if need.last_resort] == ["interest expense"]
    assert by_name["revenue"].served_by == by_name["revenue"].any_of


def test_the_document_says_what_the_debt_service_gate_falls_back_on() -> None:
    """Gate 9's row names the line read last, and the rule that keeps a division out."""
    row = _document_rows()["debt_service"]

    assert "zero or below" in row[3].lower()
    assert "non-operating" in row[5].lower()


def test_debt_and_interest_are_zero_where_the_agent_answered_no_debt_is_printed() -> None:
    """ADR 0079, ADR 0080: no borrowings, no debt, no interest; no other input is made zero."""
    by_name = {need.name: need for need in needs()}

    assert by_name["debt"].zero_without == (Figure.TOTAL_DEBT,)
    assert by_name["interest expense"].zero_without == (Figure.TOTAL_DEBT,)
    assert sorted(name for name, need in by_name.items() if need.zero_without) == [
        "debt",
        "interest expense",
    ]


def test_the_document_says_that_debt_answered_not_printed_is_zero() -> None:
    """The rule stands beside the one that an absent figure is not zero."""
    text = _DOCUMENT.read_text(encoding="utf-8")

    assert "An absent figure is not zero." in text
    assert "debt answered" in text.lower()
    assert "ADR 0079" in text
    assert "ADR 0080" in text


def test_operating_profit_serves_in_place_of_a_gross_profit_answered_not_printed() -> None:
    """ADR 0083: a company that sells nothing at a cost is read by its operating margin.

    Gross profit is the one input that names another to serve in its place,
    and that input is the screen's own operating profit.
    """
    by_name = {need.name: need for need in needs()}

    assert by_name["gross profit"].in_place_where_not_printed is by_name["operating profit"]
    assert [name for name, need in by_name.items() if need.in_place_where_not_printed] == [
        "gross profit"
    ]


def test_the_check_asks_for_what_serves_in_place_for_every_period_its_gates_read() -> None:
    """The check asks for an input by the gates that read it, not by the gates it serves.

    Operating profit is asked for because other gates read it. Were they to
    stop, the gross-margin gates would read an operating profit nobody
    checked; this says so first.
    """
    for gate in GATES:
        for need in gate.needs:
            stand_in = need.in_place_where_not_printed
            if gate.checked and stand_in is not None:
                assert years_read(stand_in) >= gate.fiscal_years, gate.key
                assert read_trailing(stand_in) or not gate.trailing, gate.key


def test_the_document_says_what_the_gross_margin_gates_read_where_no_gross_profit_is_printed() -> (
    None
):
    """Gates 3 and 4 name operating profit and keep their own limits (ADR 0083)."""
    rows = _document_rows()

    for key in ("gross_margin", "gross_margin_steadiness"):
        assert "operating profit" in rows[key][5].lower(), key
        assert "operating margin" in rows[key][4].lower(), key
    assert "35%" in rows["gross_margin"][4]
    assert "7 points" in rows["gross_margin_steadiness"][4]
    assert "ADR 0083" in _DOCUMENT.read_text(encoding="utf-8")


def test_owner_earnings_read_working_capital_added_and_no_balance_sheet_split() -> None:
    """ADR 0085: gates 12 and 14 read the cash-flow statement's change, not current items.

    A balance sheet without a split between current and non-current items
    leaves current assets absent; no gate reads them any more. Gate 12 still
    reads cash, for enterprise value.
    """
    by_key = {gate.key: gate for gate in GATES}
    read = {figure for need in needs() for figure in need.served_by}

    for key in ("reasonable_price", "owner_earnings_growth"):
        assert "working capital added" in [need.name for need in by_key[key].needs], key
    assert "cash" in [need.name for need in by_key["reasonable_price"].needs]
    assert "cash" not in [need.name for need in by_key["owner_earnings_growth"].needs]
    assert Figure.WORKING_CAPITAL_ADDED in read
    assert Figure.CURRENT_ASSETS not in read
    assert Figure.CURRENT_LIABILITIES not in read
    assert "ADR 0085" in _DOCUMENT.read_text(encoding="utf-8")


def test_a_balance_is_told_from_a_flow() -> None:
    """Cash is the state on a day; revenue is the flow of a period."""
    by_name = {need.name: need for need in needs()}

    assert by_name["cash"].is_balance
    assert by_name["equity"].is_balance
    assert not by_name["revenue"].is_balance
