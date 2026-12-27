"""Tests for ``pyvalue.poc.overrides``: the agent's row.

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.poc.errors import PocError
from pyvalue.poc.mapping import Reading, Term
from pyvalue.poc.overrides import (
    FIRST_TRIAL_KINDS,
    ROWS_FILE,
    AgentRow,
    RowKind,
    StoredRow,
    read_rows,
    rows_of,
    says,
    tags_read,
    tags_text,
    write_rows,
)
from pyvalue.statements.figures import Figure

_TERM = Term("alph:InterestCost", -1)


def test_a_row_without_days_holds_for_every_period() -> None:
    """The company's reading, for as long as nothing says otherwise."""
    row = AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, (_TERM,))

    assert row.covers(date(2016, 3, 31))
    assert row.covers(date(2026, 12, 31))


def test_a_row_holds_for_the_periods_that_end_inside_its_days() -> None:
    """A company that changed a tag in 2022 has one row to 2021 and one from 2022."""
    row = AgentRow(
        Figure.INTEREST_EXPENSE, RowKind.READ_AS, (_TERM,), date(2022, 1, 1), date(2024, 12, 31)
    )

    assert not row.covers(date(2021, 12, 31))
    assert row.covers(date(2022, 1, 1))
    assert row.covers(date(2024, 12, 31))
    assert not row.covers(date(2025, 3, 31))


def test_says_finds_a_row_of_a_kind_for_a_figure_and_a_day() -> None:
    """What the check asks of a settled doubt, and the scorecard of a debt not printed."""
    rows = [
        AgentRow(Figure.TOTAL_DEBT, RowKind.NOT_PRINTED, (), None, date(2017, 1, 29)),
        AgentRow(Figure.CASH, RowKind.AS_LOADED),
    ]

    assert says(rows, Figure.TOTAL_DEBT, date(2016, 1, 31), RowKind.NOT_PRINTED)
    assert not says(rows, Figure.TOTAL_DEBT, date(2018, 1, 28), RowKind.NOT_PRINTED)
    assert not says(rows, Figure.TOTAL_DEBT, date(2016, 1, 31), RowKind.AS_LOADED)
    assert says(rows, Figure.CASH, date(2025, 12, 31), RowKind.NOT_PRINTED, RowKind.AS_LOADED)
    assert not says(rows, Figure.LONG_TERM_DEBT, date(2016, 1, 31), RowKind.NOT_PRINTED)


def test_a_row_that_reads_a_figure_is_the_sum_of_the_tags_a_report_states() -> None:
    """Any one of its tags is enough: a company prints the parts it has."""
    row = AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, (_TERM,))

    assert row.reading == Reading((_TERM,), 1)
    assert row.changes_reading


def test_a_row_for_working_capital_passes_over_a_line_the_meaning_leaves_out() -> None:
    """The author took income taxes out of the figure after rows were kept that name them.

    A row is the agent's reading of the page under the meaning of its day
    (ADR 0123). The tax line is passed over and every other line of the row
    counts as before; a row of another figure is read as it is written.
    """
    receivables = Term("us-gaap:IncreaseDecreaseInAccountsReceivable", 1)
    taxes = Term("us-gaap:IncreaseDecreaseInAccruedIncomeTaxesPayable", -1)
    row = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.READ_ALL, (receivables, taxes))

    assert row.counted_terms == (receivables,)
    assert row.reading == Reading((receivables,), 1)
    # A row that names nothing else is left for the check to raise.
    assert AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.READ_AS, (taxes,)).counted_terms == (
        taxes,
    )
    assert AgentRow(Figure.INCOME_TAX, RowKind.READ_AS, (taxes,)).counted_terms == (taxes,)


def test_a_row_takes_lending_out_of_the_one_line_that_holds_it() -> None:
    """General Motors: wholesale receivables inside its one line of working capital (ADR 0128).

    The author's choice: lending inside one line is taken out. A row that
    names the one line and the lending beside it keeps the lending's term,
    which reads the line less the lending. Beside lines of any other kind
    the lending is passed over, as everywhere, and an income-tax line is
    never kept: code takes it out of the line itself.
    """
    one_line = Term("us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet", 1)
    lending = Term("gm:Increasedecreaseinpurchasesofwholesalereceivablesnet", -1)
    receivables = Term("us-gaap:IncreaseDecreaseInAccountsReceivable", 1)
    taxes = Term("us-gaap:IncreaseDecreaseInAccruedIncomeTaxesPayable", 1)

    def row(*terms: Term) -> AgentRow:
        return AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.READ_ALL, terms)

    assert row(one_line, lending).counted_terms == (one_line, lending)
    assert row(one_line, lending, taxes).counted_terms == (one_line, lending)
    assert row(receivables, lending).counted_terms == (receivables,)
    # HP's row: lines of the section, a remainder under the tag of one line
    # among them, and lending printed as a line of its own (ADR 0135).
    assert row(receivables, one_line, lending).counted_terms == (receivables, one_line)


def test_the_rows_that_only_settle_a_question_leave_the_reading_alone() -> None:
    """ "Not printed" takes the figure's amount away; the two other kinds change nothing."""
    until = date(2026, 9, 30)
    assert AgentRow(Figure.COST_OF_REVENUE, RowKind.NOT_PRINTED).changes_reading
    assert not AgentRow(Figure.COST_OF_REVENUE, RowKind.AS_LOADED).changes_reading
    assert not AgentRow(
        Figure.COST_OF_REVENUE, RowKind.QUARTERS_MISSING, (), None, until
    ).changes_reading


@pytest.mark.parametrize("kind", [RowKind.NOT_PRINTED, RowKind.AS_LOADED, RowKind.QUARTERS_MISSING])
def test_only_a_row_that_reads_a_figure_names_tags(kind: RowKind) -> None:
    """A row that names a tag and says the line is not printed contradicts itself."""
    with pytest.raises(PocError, match="only a row that reads the figure from tags"):
        AgentRow(Figure.COST_OF_REVENUE, kind, (_TERM,), None, date(2026, 9, 30))


def test_a_row_that_says_quarters_are_missing_names_its_last_day() -> None:
    """Without one it would answer for every later period, which nobody has looked at (ADR 0092)."""
    with pytest.raises(PocError, match="names in 'until' the last day of the newest period"):
        AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.QUARTERS_MISSING, (), date(2026, 9, 30))

    row = AgentRow(
        Figure.WORKING_CAPITAL_ADDED, RowKind.QUARTERS_MISSING, (), None, date(2026, 9, 30)
    )
    assert row.covers(date(2026, 9, 30))
    # The next quarterly report moves the newest period on, and the row does not follow.
    assert not row.covers(date(2026, 12, 31))


def test_a_row_that_reads_a_figure_names_at_least_one_tag() -> None:
    """A reading from nothing is "not printed", and has to say so."""
    with pytest.raises(PocError, match="names at least one"):
        AgentRow(Figure.COST_OF_REVENUE, RowKind.READ_AS)


def test_a_rows_days_are_in_order() -> None:
    """A row from 2025 to 2022 holds for no period: it is a mistake."""
    with pytest.raises(PocError, match="first day is after its last"):
        AgentRow(
            Figure.COST_OF_REVENUE, RowKind.NOT_PRINTED, (), date(2025, 1, 1), date(2022, 1, 1)
        )


# --- The file of the rows code kept ------------------------------------------------------------

_HEADER: str = (
    "company,number,figure,kind,tags,since,until,case,decided_by,decided_on,label,filing,reason\n"
)


def _stored(row: AgentRow, reason: str = "the company's own line") -> StoredRow:
    """Make a kept row of Alpha, decided by a model on the day of the trial."""
    return StoredRow(
        "Alpha",
        "0000001001",
        row,
        f"0000001001-{row.figure.value}",
        "claude-opus-5-5",
        date(2026, 12, 17),
        "Interest, net of amounts capitalised",
        "0001001001-26-000003",
        reason,
    )


def test_the_rows_come_back_from_their_file_as_they_were_written(tmp_path: Path) -> None:
    """Every kind, with and without days; a reason may hold a comma and a quote."""
    stored = [
        _stored(
            AgentRow(
                Figure.INTEREST_EXPENSE,
                RowKind.READ_AS,
                (_TERM, Term("us-gaap:InterestExpense", 1)),
                date(2022, 1, 1),
                date(2024, 12, 31),
            ),
            'labelled "Interest, net"',
        ),
        _stored(AgentRow(Figure.COST_OF_REVENUE, RowKind.NOT_PRINTED)),
        _stored(AgentRow(Figure.CASH, RowKind.AS_LOADED, since=date(2025, 1, 1))),
        _stored(
            AgentRow(
                Figure.WORKING_CAPITAL_ADDED,
                RowKind.QUARTERS_MISSING,
                (),
                date(2026, 9, 30),
                date(2026, 9, 30),
            )
        ),
    ]
    path = tmp_path / "poc" / ROWS_FILE

    write_rows(path, stored)

    assert read_rows(path) == tuple(stored)
    assert path.read_text(encoding="utf-8").splitlines()[1].split(",")[4] == (
        "-alph:InterestCost +us-gaap:InterestExpense"
    )


def test_no_file_yet_is_no_rows(tmp_path: Path) -> None:
    """Before the agent has run, the load reads the plain mapping alone."""
    assert read_rows(tmp_path / ROWS_FILE) == ()


def test_the_rows_of_one_company_are_taken_by_its_number_in_the_order_of_the_file() -> None:
    """Of two rows for one period the later is read, so the order is kept."""
    first = _stored(AgentRow(Figure.CASH, RowKind.AS_LOADED))
    second = _stored(AgentRow(Figure.CASH, RowKind.NOT_PRINTED))
    other = StoredRow(
        "Beta", "0000002002", first.row, "c", "author", date(2026, 12, 17), "", "", ""
    )

    assert rows_of([first, other, second], "0000001001") == (first.row, second.row)
    assert rows_of([first, other, second], "0000003003") == ()


def test_a_rows_tags_are_written_with_their_signs_and_read_back() -> None:
    """`+` where the amount is added, `-` where it is taken away."""
    terms = (Term("us-gaap:Depreciation", 1), Term("alph:Recoveries", -1))

    assert tags_text(terms) == "+us-gaap:Depreciation -alph:Recoveries"
    assert tags_read("+us-gaap:Depreciation -alph:Recoveries", "row 2") == terms
    assert tags_read("", "row 2") == ()


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (
            "Alpha,0000001001,revenue,read_as,us-gaap:Revenues,,,c,author,2026-12-17,,,\n",
            "is not a tag with its sign",
        ),
        (
            "Alpha,0000001001,revenue,read_as,+Revenues,,,c,author,2026-12-17,,,\n",
            "is not a tag with its sign",
        ),
        (
            "Alpha,0000001001,sales,read_as,+us-gaap:Revenues,,,c,author,2026-12-17,,,\n",
            "is not a figure or a kind of row",
        ),
        (
            "Alpha,0000001001,revenue,guess,,,,c,author,2026-12-17,,,\n",
            "is not a figure or a kind of row",
        ),
        (
            "Alpha,0000001001,shares_outstanding,not_printed,,,,c,author,2026-12-17,,,\n",
            "a share count is not read",
        ),
        (
            "Alpha,0000001001,revenue,not_printed,,2026,,c,author,2026-12-17,,,\n",
            "since must be a day",
        ),
        (
            "Alpha,0000001001,revenue,not_printed,,,,c,author,,,,\n",
            "names its company, its case, who decided it and when",
        ),
        (
            "Alpha,0000001001,revenue,not_printed,+us-gaap:Revenues,,,c,author,2026-12-17,,,\n",
            "only a row that reads the figure from tags",
        ),
    ],
)
def test_a_row_of_the_file_that_cannot_be_meant_is_refused(
    tmp_path: Path, row: str, message: str
) -> None:
    """The file can be edited by a person, so it is checked like every committed file."""
    path = tmp_path / ROWS_FILE
    path.write_text(_HEADER + row, encoding="utf-8")

    with pytest.raises(PocError, match=message):
        read_rows(path)


_PRODUCT: str = "srt:ProductOrServiceAxis=us-gaap:ProductMember"


def test_a_tag_read_for_a_part_is_written_with_the_part_and_read_back() -> None:
    """ADR 0070: the part stands in square brackets after its tag."""
    terms = (
        Term("us-gaap:OtherCostOfOperatingRevenue", 1),
        Term("us-gaap:CostOfGoodsAndServicesSold", 1, _PRODUCT),
        Term("alph:Rebates", -1, "srt:ConsolidationItemsAxis=alph:FinanceMember|a:B=2030"),
    )
    text = (
        "+us-gaap:OtherCostOfOperatingRevenue "
        f"+us-gaap:CostOfGoodsAndServicesSold[{_PRODUCT}] "
        "-alph:Rebates[srt:ConsolidationItemsAxis=alph:FinanceMember|a:B=2030]"
    )

    assert tags_text(terms) == text
    assert tags_read(text, "row 2") == terms


@pytest.mark.parametrize(
    "word",
    ["+us-gaap:Cost[", "+us-gaap:Cost[]", "+us-gaap:Cost[a=b]tail", "+us-gaap:Cost[a=b][c=d]"],
)
def test_a_tag_whose_part_is_not_closed_is_refused(word: str) -> None:
    """A file a person edited by hand is read as strictly as one code wrote."""
    with pytest.raises(PocError, match="is not a tag with its sign"):
        tags_read(word, "row 2")


@pytest.mark.parametrize("part", ["no equals", "a=b c", "a=b]", "=b", "a=", "a=b|", "a=b||c=d"])
def test_a_part_that_is_not_an_axis_and_a_member_is_refused(part: str) -> None:
    """A row is written to a file and read back: what the file cannot write is no part."""
    with pytest.raises(PocError, match="is not a part as a tool shows one"):
        AgentRow(Figure.COST_OF_REVENUE, RowKind.READ_AS, (Term("us-gaap:Cost", 1, part),))


def test_a_row_says_whether_it_counts_only_with_every_one_of_its_tags() -> None:
    """ADR 0070: parts of one sum only together; lines printed apart, whichever are there."""
    tags = (Term("us-gaap:OtherCost", 1), Term("us-gaap:Cost", 1))
    with_a_part = (Term("us-gaap:OtherCost", 1), Term("us-gaap:Cost", 1, _PRODUCT))

    assert AgentRow(Figure.COST_OF_REVENUE, RowKind.READ_ALL, tags).reading == Reading(tags, 2)
    assert AgentRow(Figure.COST_OF_REVENUE, RowKind.READ_AS, tags).reading == Reading(tags, 1)
    # A part of the company is a part of a line: all of them, whichever kind the row is.
    for kind in (RowKind.READ_AS, RowKind.READ_ALL):
        assert AgentRow(Figure.COST_OF_REVENUE, kind, with_a_part).reading == Reading(
            with_a_part, 2
        )


def test_a_row_of_the_second_trial_adds_whichever_tags_are_stated_also_for_a_part() -> None:
    """ADR 0140: every spelling of a part in one row, and a report states only its own."""
    tags = (Term("us-gaap:OtherCost", 1), Term("us-gaap:Cost", 1))
    with_a_part = (Term("us-gaap:OtherCost", 1), Term("us-gaap:Cost", 1, _PRODUCT))

    assert AgentRow(Figure.COST_OF_REVENUE, RowKind.READ_ANY, tags).reading == Reading(tags, 1)
    assert AgentRow(Figure.COST_OF_REVENUE, RowKind.READ_ANY, with_a_part).reading == Reading(
        with_a_part, 1
    )
    with pytest.raises(PocError, match="names at least one"):
        AgentRow(Figure.CASH, RowKind.READ_ANY)


def test_no_answer_of_the_first_trial_can_give_the_second_trials_kind() -> None:
    """The first trial's rows stay as they were decided: its form lists the kinds it had."""
    assert RowKind.READ_ANY not in FIRST_TRIAL_KINDS
    assert set(FIRST_TRIAL_KINDS) == set(RowKind) - {RowKind.READ_ANY}


def test_a_row_that_reads_tags_names_at_least_one_and_no_other_row_names_any() -> None:
    """Both kinds that read tags, and the two that do not."""
    for kind in (RowKind.READ_AS, RowKind.READ_ALL):
        with pytest.raises(PocError, match="names at least one"):
            AgentRow(Figure.CASH, kind)
    for kind in (RowKind.NOT_PRINTED, RowKind.AS_LOADED):
        with pytest.raises(PocError, match="only a row that reads the figure from tags"):
            AgentRow(Figure.CASH, kind, (Term("us-gaap:Cash", 1),))


def test_a_difference_is_told_apart_from_a_sum_and_from_a_sign_turned() -> None:
    """A row that adds some tags and takes others away cannot be read with a line missing."""
    difference = (Term("us-gaap:Revenues", 1), Term("us-gaap:Cost", -1))
    turned = (Term("us-gaap:InterestExpense", -1),)
    both_taken_away = (Term("us-gaap:A", -1), Term("us-gaap:B", -1))

    assert AgentRow(Figure.GROSS_PROFIT, RowKind.READ_AS, difference).takes_a_tag_away
    assert not AgentRow(Figure.GROSS_PROFIT, RowKind.READ_ALL, difference).takes_a_tag_away
    assert not AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, turned).takes_a_tag_away
    assert not AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, both_taken_away).takes_a_tag_away
