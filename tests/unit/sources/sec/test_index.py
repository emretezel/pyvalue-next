"""Tests for ``pyvalue.sources.sec.index``: the SEC's quarterly index.

Author: Emre Tezel
"""

from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.sources import SourceError
from pyvalue.sources.sec.index import (
    FIRST_YEAR,
    Filing,
    Quarter,
    is_final,
    quarters,
    read_index,
)

_HEADER: str = (
    "Description:           Master Index of EDGAR Dissemination Feed\n"
    "Last Data Received:    {last}\n"
    "Comments:              webmaster@sec.gov\n"
    "Anonymous FTP:         ftp://ftp.sec.gov/edgar/\n"
    "Cloud HTTP:            https://www.sec.gov/Archives/\n"
    "\n\n\n\n"
    "CIK|Company Name|Form Type|Date Filed|Filename\n"
    "--------------------------------------------------------------------------------\n"
)


def _index(*rows: str, last: str = "March 31, 2016") -> bytes:
    """Return a made-up index with the SEC's header and the given rows."""
    return (_HEADER.format(last=last) + "".join(f"{row}\n" for row in rows)).encode("latin-1")


def test_the_quarters_run_from_the_first_collected_year_to_today() -> None:
    """ADR 0045, ADR 0054: yearly and quarterly reports filed since 1 January 2016."""
    assert FIRST_YEAR == 2016
    assert quarters(date(2016, 1, 1)) == (Quarter(2016, 1),)
    assert quarters(date(2016, 8, 10)) == (Quarter(2016, 1), Quarter(2016, 2), Quarter(2016, 3))
    every = quarters(date(2026, 12, 6))
    assert len(every) == 44
    assert every[0] == Quarter(2016, 1)
    assert every[-1] == Quarter(2026, 4)


def test_a_quarter_knows_its_last_day_its_name_and_its_address() -> None:
    """The saved file is named by the label; the address is the SEC's own."""
    assert [Quarter(2016, number).last_day for number in (1, 2, 3, 4)] == [
        date(2016, 3, 31),
        date(2016, 6, 30),
        date(2016, 9, 30),
        date(2016, 12, 31),
    ]
    assert Quarter(2026, 4).label == "2026-QTR4"
    assert (
        Quarter(2026, 4).address
        == "https://www.sec.gov/Archives/edgar/full-index/2026/QTR4/master.gz"
    )


@given(st.dates(min_value=date(2016, 1, 1), max_value=date(2100, 12, 31)))
def test_today_always_lies_in_the_last_quarter_and_no_quarter_is_skipped(today: date) -> None:
    """Every quarter from 2016 on, in order, ending with the one today is in."""
    every = quarters(today)
    last = every[-1]

    assert every[0] == Quarter(2016, 1)
    assert list(every) == sorted(set(every))
    assert len(every) == (today.year - 2016) * 4 + last.number
    assert last.last_day >= today
    # The day after a quarter's last day starts the next quarter.
    assert quarters(last.last_day + timedelta(days=1))[-1] != last


def test_the_yearly_and_quarterly_forms_are_read_and_everything_else_is_passed_over() -> None:
    """ADR 0045: 10-K, 10-KT, 20-F and 40-F; ADR 0054: 10-Q; and the amended form of each."""
    text = _index(
        "1001|ALPHA CORP|10-K|2016-02-01|edgar/data/1001/0001001001-16-000001.txt",
        "1001|ALPHA CORP|8-K|2016-02-02|edgar/data/1001/0001001001-16-000002.txt",
        "1002|BETA PLC|20-F|2016-03-01|edgar/data/1002/0001002002-16-000003.txt",
        "1003|GAMMA INC|NT 10-K|2016-03-02|edgar/data/1003/0001003003-16-000004.txt",
        "1004|DELTA LTD|40-F/A|2016-03-03|edgar/data/1004/0001004004-16-000005.txt",
        "1005|EPSILON CO|10-KT|2016-03-04|edgar/data/1005/0001005005-16-000006.txt",
        "1006|ZETA INC|10-K405|2016-03-05|edgar/data/1006/0001006006-16-000007.txt",
        "1007|ETA FUND|N-CSR|2016-03-06|edgar/data/1007/0001007007-16-000008.txt",
        "1008|THETA INC|10-Q|2016-03-07|edgar/data/1008/0001008008-16-000009.txt",
        "1009|IOTA INC|NT 10-Q|2016-03-08|edgar/data/1009/0001009009-16-000010.txt",
        "1010|KAPPA INC|10-Q/A|2016-03-09|edgar/data/1010/0001010010-16-000011.txt",
        "1011|LAMBDA PLC|6-K|2016-03-10|edgar/data/1011/0001011011-16-000012.txt",
        "1012|MU INC|10-QT|2016-03-11|edgar/data/1012/0001012012-16-000013.txt",
    )

    index = read_index(text, "the index")

    assert index.last_data == date(2016, 3, 31)
    assert index.filings == (
        Filing("0000001001", "ALPHA CORP", "10-K", date(2016, 2, 1), "0001001001-16-000001"),
        Filing("0000001002", "BETA PLC", "20-F", date(2016, 3, 1), "0001002002-16-000003"),
        Filing("0000001004", "DELTA LTD", "40-F/A", date(2016, 3, 3), "0001004004-16-000005"),
        Filing("0000001005", "EPSILON CO", "10-KT", date(2016, 3, 4), "0001005005-16-000006"),
        Filing("0000001008", "THETA INC", "10-Q", date(2016, 3, 7), "0001008008-16-000009"),
        Filing("0000001010", "KAPPA INC", "10-Q/A", date(2016, 3, 9), "0001010010-16-000011"),
    )


@pytest.mark.parametrize(
    ("form", "yearly"),
    [
        ("10-K", True),
        ("10-K/A", True),
        ("10-KT", True),
        ("20-F", True),
        ("40-F/A", True),
        ("10-Q", False),
        ("10-Q/A", False),
    ],
)
def test_a_filing_says_whether_it_is_a_yearly_report(form: str, yearly: bool) -> None:
    """A number counts by its yearly reports; its quarterly ones come with it (ADR 0054)."""
    filing = Filing("0000001001", "ALPHA CORP", form, date(2016, 2, 1), "0001001001-16-000001")

    assert filing.is_yearly is yearly


def test_a_company_name_with_a_bar_or_an_old_encoding_does_not_break_its_row() -> None:
    """The index is not UTF-8 throughout, and a name is free text."""
    text = _index(
        "1001|ALPHA | CORP|10-K|2016-02-01|edgar/data/1001/0001001001-16-000001.txt",
    ) + "1002|SOCI\xc9T\xc9 BETA|20-F|2016-03-01|edgar/data/1002/0001002002-16-000003.txt\n".encode(
        "latin-1"
    )

    first, second = read_index(text, "the index").filings

    assert first.company == "ALPHA | CORP"
    assert second.company == "SOCIÉTÉ BETA"


def test_a_filing_listed_twice_is_read_once() -> None:
    """The same company and filing number is one filing."""
    row = "1001|ALPHA CORP|10-K|2016-02-01|edgar/data/1001/0001001001-16-000001.txt"
    other_company = "1002|BETA PLC|10-K|2016-02-01|edgar/data/1002/0001001001-16-000001.txt"

    index = read_index(_index(row, row, other_company), "the index")

    # Two companies that file one report together are each listed with it.
    assert [(each.cik, each.accession) for each in index.filings] == [
        ("0000001001", "0001001001-16-000001"),
        ("0000001002", "0001001001-16-000001"),
    ]


@pytest.mark.parametrize(
    "row",
    [
        pytest.param(
            "1001|ALPHA|10-K|2016-02-01|edgar/data/1001/../../etc/passwd.txt", id="a path"
        ),
        pytest.param("1001|ALPHA|10-K|2016-02-01|edgar/data/1001/1-16-1.txt", id="short number"),
        pytest.param("ABC|ALPHA|10-K|2016-02-01|edgar/data/1/0001001001-16-000001.txt", id="cik"),
        pytest.param(
            "1001|ALPHA|10-K|2016-02-01|edgar/data/1001/0001001001-16-000001.htm", id="ending"
        ),
    ],
)
def test_a_row_whose_parts_do_not_have_their_shape_is_passed_over(row: str) -> None:
    """A filing's number is checked before it is ever used as a file name."""
    assert read_index(_index(row), "the index").filings == ()


def test_a_row_with_a_day_that_does_not_exist_is_an_error() -> None:
    """Such a row is a yearly report that cannot be placed; it is not dropped silently."""
    text = _index("1001|ALPHA|10-K|2016-02-31|edgar/data/1001/0001001001-16-000001.txt")

    with pytest.raises(SourceError, match="'2016-02-31' is not a date"):
        read_index(text, "the index")


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(b"<html><body>Request rate threshold exceeded</body></html>", id="a page"),
        pytest.param(b"", id="nothing"),
        pytest.param(
            _HEADER.format(last="March 31, 2016").replace("CIK|Company Name", "x").encode(),
            id="no column line",
        ),
        pytest.param(_HEADER.format(last="Marz 31, 2016").encode(), id="an unknown month"),
        pytest.param(_HEADER.format(last="February 31, 2016").encode(), id="no such day"),
    ],
)
def test_bytes_that_are_no_index_are_refused(text: bytes) -> None:
    """An error page must never be kept or trusted as an index."""
    with pytest.raises(SourceError, match="the index"):
        read_index(text, "the index")


def test_an_index_is_final_when_it_states_the_last_day_of_its_quarter() -> None:
    """ADR 0045: the file says of itself how far it reaches; no clock is read."""
    quarter = Quarter(2016, 4)
    finished = read_index(_index(last="December 31, 2016"), "the index")
    under_way = read_index(_index(last="December 5, 2016"), "the index")

    assert is_final(quarter, finished)
    assert not is_final(quarter, under_way)
    # A file saved in the last days of the quarter is not final either.
    assert not is_final(quarter, read_index(_index(last="December 30, 2016"), "the index"))
