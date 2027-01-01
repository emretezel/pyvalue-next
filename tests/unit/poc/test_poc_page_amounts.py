"""Tests for ``pyvalue.poc.page_amounts``: a figure read from the page of a report (ADR 0070).

Author: Emre Tezel
"""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.poc.errors import PocError
from pyvalue.poc.page_amounts import (
    AMOUNTS_FILE,
    PageAmount,
    PrintedNumber,
    Scale,
    StoredAmount,
    amounts_of,
    numbers_read,
    numbers_text,
    printed_value,
    read_amounts,
    stands_in,
    write_amounts,
)
from pyvalue.statements.figures import Figure

_YEAR = (date(2015, 1, 1), date(2015, 12, 31))
_FILING: str = "0001001001-16-020100"


def _amount(
    *numbers: PrintedNumber,
    figure: Figure = Figure.COST_OF_REVENUE,
    scale: Scale = Scale.MILLIONS,
    period: tuple[date | None, date] = _YEAR,
) -> PageAmount:
    """Make a page amount of Alpha's annual report of 2015."""
    return PageAmount(figure, _FILING, period[0], period[1], numbers, scale)


# --- A number as a page prints it --------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("25,424", "25424"),
        ("7", "7"),
        ("1350", "1350"),
        ("$1,350", "1350"),
        ("(6,804)", "-6804"),
        ("$(7)", "-7"),
        ("($7)", "-7"),
        ("1,423.5", "1423.5"),
        ("(0.25)", "-0.25"),
        ("-41", "-41"),
        ("\u221241", "-41"),
        ("\u20ac12,000,000", "12000000"),
    ],
)
def test_a_number_is_read_as_a_page_prints_it(text: str, value: str) -> None:
    """Commas between the thousands, a currency sign passed over, brackets for a negative."""
    assert printed_value(text) == Decimal(value)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "--",
        "\u2014\u2014",
        "40%",
        "1 000",
        "(41",
        "41)",
        "5,9",
        "1,23",
        "12,3456",
        "abc",
        "1.5.2",
        "$",
    ],
)
def test_what_is_no_number_is_refused(text: str) -> None:
    """Two dashes, a percentage, a bracket left open, digits a footnote joined with a comma."""
    with pytest.raises(PocError, match="is not a number as a page prints one"):
        printed_value(text)


@pytest.mark.parametrize("dash", ["-", "\u2012", "\u2013", "\u2014", "\u2212"])
def test_a_dash_by_itself_is_nothing(dash: str) -> None:
    """What a table prints where an amount is none: Fox's borrowings of June 2017 (ADR 0097)."""
    assert printed_value(dash) == 0


@pytest.mark.parametrize(
    ("line", "dash"),
    [
        ("Borrowings | 6,751 | - | - | - | -", "-"),
        ("Borrowings | 6,751 | \u2014 | \u2014", "\u2014"),
        ("Cash dividend per share | $0.23 | $- | $-", "-"),
    ],
)
def test_a_dash_stands_in_a_line_where_it_is_a_cell_by_itself(line: str, dash: str) -> None:
    """A cell of a table's row, with or without the currency sign before it."""
    assert stands_in(line, dash) is None


@pytest.mark.parametrize(
    ("line", "dash"),
    [
        ("Long-term debt | 6,751 | 6,750", "-"),
        ("Borrowings | 6,751 | 6,750", "-"),
        ("Total debt was nil at the end of 2017 - see the note.", "-"),
        ("Borrowings | 6,751 | -", "\u2014"),
    ],
)
def test_a_hyphen_in_a_label_or_in_a_sentence_is_no_amount(line: str, dash: str) -> None:
    """Only a cell that is the dash and nothing else is a statement of none."""
    reason = stands_in(line, dash)

    assert reason == f"'{dash}' is not a cell of this line by itself, as a table prints nothing"


# --- A quote and the line it is quoted from ----------------------------------------------------


@pytest.mark.parametrize(
    ("line", "printed"),
    [
        ("Other cost of services | 35,782 | 37,124 | 31,239", "35,782"),
        ("Other cost of services | 35,782 | 37,124 | 31,239", "31,239"),
        ("Interest expense | (41) | (36)", "(41)"),
        ("Operating revenues | $800 | $760", "$800"),
        ("Operating revenues | $800 | $760", "760"),
        ("Total debt was $1,350 at the end of 2015.", "1,350"),
        ("Total debt was $1,350 at the end of 2015.", "2015"),
        ("Net sales $ 1,000 $ 900", "900"),
        ("Margin | 1.7 | 13.8", "1.7"),
    ],
)
def test_a_number_stands_in_a_line_as_a_number_of_its_own(line: str, printed: str) -> None:
    """A row of a table or a line of a PDF: the quote is one of its numbers."""
    assert stands_in(line, printed) is None


@pytest.mark.parametrize(
    ("line", "printed"),
    [
        ("Other cost of services | 35,782 | 37,124", "5,782"),
        ("Other cost of services | 35,782 | 37,124", "35,78"),
        ("Other cost of services | 35,782 | 37,124", "35"),
        ("Other cost of services | 35,782 | 37,124", "782"),
        ("Margin | 1.7 | 13.8", "7"),
        ("Margin | 1.7 | 13.8", "13"),
        ("Equipment | 190 | 185", "191"),
        ("Equipment | 190 | 185", "19"),
    ],
)
def test_a_piece_of_a_longer_number_does_not_stand_in_the_line(line: str, printed: str) -> None:
    """A mistyped or shortened number is not found."""
    reason = stands_in(line, printed)

    assert reason == f"'{printed}' does not stand in the line as a number of its own"


def test_a_number_in_brackets_is_quoted_with_its_brackets() -> None:
    """The brackets are the number's sign: without them the amount would turn."""
    assert stands_in("Interest expense | (41) | (36)", "41") == (
        "the line prints (41): quote the number with its brackets"
    )
    # The same digits printed once in brackets and once without are told apart.
    assert stands_in("Net | (41) | 41", "41") is None


@given(st.integers(min_value=10_000, max_value=10**12))
def test_a_number_stands_in_its_own_row_and_no_shortened_form_does(value: int) -> None:
    """Whatever the amount, the whole number is found and a number missing a digit is not."""
    printed = f"{value:,}"
    line = f"Total revenue | {printed} | 7"

    assert stands_in(line, printed) is None
    assert stands_in(line, printed[1:].lstrip(",")) is not None
    assert stands_in(line, printed[:-1]) is not None


# --- A page amount ------------------------------------------------------------------------------


def test_the_amount_is_the_numbers_as_printed_added_up_and_brought_to_units() -> None:
    """ADR 0070: three lines of an old annual report, in millions."""
    amount = _amount(
        PrintedNumber("ex13.htm", 53, "19,268", 1),
        PrintedNumber("ex13.htm", 54, "11,996", 1),
        PrintedNumber("ex13.htm", 55, "35,782", 1),
    )

    assert amount.value == 67_046_000_000
    assert amount.period == _YEAR
    assert amount.place == (_FILING, Figure.COST_OF_REVENUE, *_YEAR)


def test_brackets_are_a_negative_and_the_sign_says_whether_it_is_taken_away() -> None:
    """A cost the page prints in brackets is a positive figure with the sign minus."""
    printed_as_deduction = _amount(
        PrintedNumber("ex13.htm", 60, "(4,120)", -1), figure=Figure.INTEREST_EXPENSE
    )
    net = _amount(
        PrintedNumber("r.htm", 5, "$800", 1),
        PrintedNumber("r.htm", 9, "(41)", 1),
        figure=Figure.PRETAX_INCOME,
    )

    assert printed_as_deduction.value == 4_120_000_000
    assert net.value == 759_000_000


@pytest.mark.parametrize(
    ("scale", "printed", "value"),
    [
        (Scale.UNITS, "1,350", 1_350),
        (Scale.THOUSANDS, "1,383,335", 1_383_335_000),
        (Scale.MILLIONS, "4,795.5", 4_795_500_000),
        (Scale.BILLIONS, "45.201", 45_201_000_000),
    ],
)
def test_the_scale_brings_a_printed_number_to_whole_units(
    scale: Scale, printed: str, value: int
) -> None:
    """A page prints in units, thousands, millions or billions; a fraction of those is fine."""
    assert _amount(PrintedNumber("r.htm", 1, printed, 1), scale=scale).value == value


def test_a_balance_sheet_figure_is_for_a_day() -> None:
    """Cash on the last day of the year has no first day."""
    cash = _amount(
        PrintedNumber("r.htm", 3, "5,121", 1), figure=Figure.CASH, period=(None, date(2015, 12, 31))
    )

    assert cash.period == (None, date(2015, 12, 31))
    assert cash.value == 5_121_000_000


def test_the_average_diluted_share_count_may_be_quoted_from_a_page() -> None:
    """The one share count an answer of the second trial reads (ADR 0168)."""
    quoted = _amount(PrintedNumber("r.htm", 1, "104.3", 1), figure=Figure.DILUTED_SHARES_AVERAGE)

    assert quoted.value == 104_300_000


@pytest.mark.parametrize(
    ("build", "message"),
    [
        (lambda: _amount(), "names no number of a page"),
        (
            lambda: _amount(PrintedNumber("r.htm", 1, "5", 1), period=(None, date(2015, 12, 31))),
            "a balance-sheet figure is for a day",
        ),
        (
            lambda: _amount(PrintedNumber("r.htm", 1, "5", 1), figure=Figure.CASH),
            "a balance-sheet figure is for a day",
        ),
        (
            lambda: _amount(
                PrintedNumber("r.htm", 1, "5", 1), period=(date(2015, 12, 31), date(2015, 1, 1))
            ),
            "its first day is not before its last",
        ),
        (lambda: _amount(PrintedNumber("r.htm", 0, "5", 1)), "a line from 1"),
        (lambda: _amount(PrintedNumber("r.htm", 1, "5", 2)), "a sign"),
        (lambda: _amount(PrintedNumber("", 1, "5", 1)), "names a page"),
        (
            lambda: _amount(PrintedNumber("r.htm", 1, "n/a", 1)),
            "is not a number as a page prints",
        ),
        (
            lambda: _amount(PrintedNumber("r.htm", 1, "1.5", 1), scale=Scale.UNITS),
            "is not a whole number of units",
        ),
        (
            lambda: _amount(PrintedNumber("r.htm", 1, "5", 1), figure=Figure.SHARES_OUTSTANDING),
            "a share count is not read by the trial",
        ),
    ],
)
def test_an_amount_that_cannot_be_meant_is_refused(build: object, message: str) -> None:
    """No number, a period for a balance, days out of order, half a dollar."""
    assert callable(build)
    with pytest.raises(PocError, match=message):
        build()


# --- The file ----------------------------------------------------------------------------------


def test_the_numbers_are_written_with_their_sign_page_and_line_and_read_back() -> None:
    """`+` where the number is added, then the page, the line and the quote."""
    numbers = (
        PrintedNumber("ex13.htm", 53, "19,268", 1),
        PrintedNumber("d705958dex13.htm", 2625, "(4,120)", -1),
    )
    text = "+ex13.htm#53=19,268 -d705958dex13.htm#2625=(4,120)"

    assert numbers_text(numbers) == text
    assert numbers_read(text, "row 2") == numbers
    assert numbers_read("", "row 2") == ()
    assert numbers[0].written == "page:ex13.htm#53"


@pytest.mark.parametrize(
    "word", ["ex13.htm#53=19,268", "+ex13.htm=19,268", "+ex13.htm#x=1", "+#5=1"]
)
def test_a_number_that_names_no_place_is_refused(word: str) -> None:
    """A file edited by hand is read as strictly as one code wrote."""
    with pytest.raises(PocError, match="is not a number of a page with its sign"):
        numbers_read(word, "row 2")


def _stored(amount: PageAmount, number: str = "0000001001") -> StoredAmount:
    return StoredAmount(
        "Alpha",
        number,
        amount,
        "0000001001-gross_profit",
        "claude-haiku-5-5",
        date(2026, 12, 18),
        "why",
    )


def test_the_file_of_page_amounts_is_written_and_read_back(tmp_path: Path) -> None:
    """Every amount with who decided it on what, and the amount code worked out."""
    first = _stored(
        _amount(
            PrintedNumber("ex13.htm", 53, "19,268", 1), PrintedNumber("ex13.htm", 55, "35,782", 1)
        )
    )
    second = _stored(
        _amount(
            PrintedNumber("r.htm", 3, "5,121", 1),
            figure=Figure.CASH,
            period=(None, date(2015, 12, 31)),
        ),
        number="0000002002",
    )
    path = tmp_path / AMOUNTS_FILE

    write_amounts(path, [first, second])

    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == (
        "company,number,figure,filing,first_day,last_day,numbers,scale,amount,case,decided_by,"
        "decided_on,reason"
    )
    assert lines[1] == (
        "Alpha,0000001001,cost_of_revenue,0001001001-16-020100,2015-01-01,2015-12-31,"
        '"+ex13.htm#53=19,268 +ex13.htm#55=35,782",millions,55050000000,0000001001-gross_profit,'
        "claude-haiku-5-5,2026-12-18,why"
    )
    assert read_amounts(path) == (first, second)
    assert amounts_of([first, second], "0000001001") == (first.amount,)
    assert amounts_of([first, second], "0000003003") == ()


def test_no_file_is_no_page_amount(tmp_path: Path) -> None:
    """A run that kept none writes no file, and a check reads none."""
    assert read_amounts(tmp_path / AMOUNTS_FILE) == ()


def test_a_file_whose_amount_is_not_what_its_numbers_give_is_refused(tmp_path: Path) -> None:
    """The amount is written for a person; a row edited by hand must still add up."""
    path = tmp_path / AMOUNTS_FILE
    write_amounts(path, [_stored(_amount(PrintedNumber("ex13.htm", 53, "19,268", 1)))])
    path.write_text(
        path.read_text(encoding="utf-8").replace("19268000000", "19268"), encoding="utf-8"
    )

    with pytest.raises(PocError, match="the numbers give 19268000000, and the row states 19268"):
        read_amounts(path)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("cost_of_revenue", "cost_of_everything", "is not a figure or a scale"),
        ("millions", "dozens", "is not a figure or a scale"),
        ("2015-12-31", "31 December", "must be a day"),
        ("+ex13.htm#53=19,268", "ex13.htm line 53", "is not a number of a page"),
        ("0001001001-16-020100", "", "names its company, its report"),
        ("2015-01-01,", ",", "a balance-sheet figure is for a day"),
    ],
)
def test_a_row_of_the_file_that_is_not_valid_is_refused(
    tmp_path: Path, old: str, new: str, message: str
) -> None:
    """Each with the place of the row in the file."""
    path = tmp_path / AMOUNTS_FILE
    write_amounts(path, [_stored(_amount(PrintedNumber("ex13.htm", 53, "19,268", 1)))])
    path.write_text(path.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")

    with pytest.raises(PocError, match=message):
        read_amounts(path)
