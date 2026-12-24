"""Tests for ``pyvalue.poc.companies``: the trial's companies, and every US company (ADR 0091).

The list of US companies is made from what ``saved_at_sec`` finds. Here that
finding is given by hand, so each test says in a few lines which company is
on the list and why; the test of the download from end to end makes the list
from saved files.

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.db import Database
from pyvalue.poc.companies import (
    COMPANIES,
    DRAWN,
    FIRST_SEVEN,
    LEFT_OUT,
    Company,
    us_companies,
)
from pyvalue.sources.sec import Filing, FoundBy, SavedAtSec, SavedCompany, SavedFiling

_US: frozenset[str] = frozenset({"US00000A0001"})


def _company(
    company_id: int,
    name: str,
    *numbers: tuple[str, FoundBy],
    isins: frozenset[str] = _US,
) -> SavedCompany:
    """A company as the saved lists find it, a US one where nothing else is said."""
    return SavedCompany(company_id, tuple(sorted(numbers)), name, isins)


def _filing(form: str, *numbers: str, filed_on: date = date(2026, 2, 20)) -> SavedFiling:
    """A saved filing, under each of the numbers given."""
    accession = f"{numbers[0]}-{filed_on:%y}-{form.replace('/', '')}"
    return SavedFiling(
        Filing(numbers[0], "MADE UP", form, filed_on, accession),
        Path("sources") / "sec" / "filings" / numbers[0] / f"{accession}.zip",
        numbers,
    )


def _found(
    monkeypatch: pytest.MonkeyPatch, companies: list[SavedCompany], filings: list[SavedFiling]
) -> dict[str, object]:
    """Put a finding in place of the saved lists, and return what was asked of it."""
    seen: dict[str, object] = {}

    def saved_at_sec(database: Database, sources_dir: Path, **arguments: object) -> SavedAtSec:
        seen.update(arguments, database=database, sources_dir=sources_dir)
        return SavedAtSec(companies=tuple(companies), filings=tuple(filings))

    monkeypatch.setattr("pyvalue.poc.companies.saved_at_sec", saved_at_sec)
    return seen


def test_the_trial_is_the_seven_it_was_built_on_and_those_drawn() -> None:
    """ADR 0077, ADR 0082, ADR 0084: the seven first and unchanged, then 29 of the 30 drawn.

    Each company is named once and each number has ten digits.
    """
    assert [company.name for company in FIRST_SEVEN] == [
        "Nvidia",
        "Adobe",
        "Microsoft",
        "Apple",
        "AT&T",
        "Caterpillar",
        "Broadridge",
    ]
    assert len(DRAWN) == 29
    assert COMPANIES == FIRST_SEVEN + DRAWN
    assert len({company.name for company in COMPANIES}) == len(COMPANIES)
    assert len({company.number for company in COMPANIES}) == len(COMPANIES)
    assert all(len(each.number) == 10 and each.number.isdigit() for each in COMPANIES)
    # They were drawn in the order of the SEC's numbers, and stand so.
    drawn = [company.number for company in DRAWN]
    assert drawn == sorted(drawn)
    # None of them changed its number: each is read under one (ADR 0090).
    assert all(each.numbers == (each.number,) for each in COMPANIES)


def test_a_company_is_saved_under_the_number_that_names_it_and_its_former_ones() -> None:
    """ADR 0090: the number that names it first."""
    moved = Company("Moved Inc", "0000002002", ("0000001001", "0000001500"))

    assert moved.numbers == ("0000002002", "0000001001", "0000001500")


def test_the_us_companies_with_a_saved_yearly_report_are_listed_by_number(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0091: each with the universe's name, in the order of the SEC's numbers."""
    seen = _found(
        monkeypatch,
        [
            _company(1, "ZULU CORP", ("0000002002", FoundBy.TICKER)),
            _company(2, "ALPHA INC", ("0000001001", FoundBy.TICKER)),
        ],
        [_filing("10-K", "0000002002"), _filing("10-K/A", "0000001001")],
    )

    listed = us_companies(database, Path("sources"), today=date(2026, 12, 23), decisions=())

    assert listed == (Company("ALPHA INC", "0000001001"), Company("ZULU CORP", "0000002002"))
    # The finding is asked with what the list was asked with, and nothing else.
    assert seen == {
        "database": database,
        "sources_dir": Path("sources"),
        "today": date(2026, 12, 23),
        "decisions": (),
    }


@pytest.mark.parametrize(
    "isins",
    [
        # Accenture reports as a US company does, under an Irish ISIN.
        frozenset({"IE00000A0001"}),
        # One security of another country is enough.
        frozenset({"US00000A0001", "IE00000A0001"}),
    ],
)
def test_a_company_with_an_isin_of_another_country_is_not_listed(
    database: Database, monkeypatch: pytest.MonkeyPatch, isins: frozenset[str]
) -> None:
    """The rule of the trial's draw (ADR 0077): every ISIN begins with ``US``."""
    _found(
        monkeypatch,
        [_company(1, "ABROAD PLC", ("0000001001", FoundBy.TICKER), isins=isins)],
        [_filing("10-K", "0000001001")],
    )

    assert us_companies(database, Path("sources")) == ()


@pytest.mark.parametrize("forms", [["20-F"], ["40-F", "10-Q"], []])
def test_a_company_without_a_yearly_report_the_trial_reads_is_not_listed(
    database: Database, monkeypatch: pytest.MonkeyPatch, forms: list[str]
) -> None:
    """Sea Limited has a US ISIN and files a 20-F: the trial reads a 10-K and a 10-KT."""
    _found(
        monkeypatch,
        [_company(1, "OTHER FORM LTD", ("0000001001", FoundBy.TICKER))],
        [_filing(form, "0000001001") for form in forms],
    )

    assert us_companies(database, Path("sources")) == ()


def test_a_company_the_author_left_out_is_not_listed(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Liberty Media: the universe holds its Formula One tracking share (ADR 0116).

    Its reports are of the whole company, so the trial does not read it,
    though it is a US company with a yearly report saved.
    """
    (liberty_media,) = LEFT_OUT
    _found(
        monkeypatch,
        [
            _company(1, "TRACKING SHARE CORP", (liberty_media, FoundBy.TICKER)),
            _company(2, "WHOLE COMPANY INC", ("0000001002", FoundBy.TICKER)),
        ],
        [_filing("10-K", liberty_media), _filing("10-K", "0000001002")],
    )

    assert us_companies(database, Path("sources")) == (Company("WHOLE COMPANY INC", "0000001002"),)


def test_a_yearly_report_for_a_changed_fiscal_year_counts(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A 10-KT is a yearly report of a US company like a 10-K."""
    _found(
        monkeypatch,
        [_company(1, "NEW YEAR INC", ("0000001001", FoundBy.TICKER))],
        [_filing("10-KT", "0000001001")],
    )

    assert us_companies(database, Path("sources")) == (Company("NEW YEAR INC", "0000001001"),)


def test_a_company_that_changed_its_number_is_named_by_the_one_its_ticker_leads_to(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0090: the former number, a decision's, says only where the older reports are.

    Its yearly reports so far are all under the former number: the company
    is listed all the same, under the number it files under today.
    """
    _found(
        monkeypatch,
        [
            _company(
                1,
                "MOVED, INC.",
                ("0000001001", FoundBy.DECISION),
                ("0000002002", FoundBy.TICKER),
            )
        ],
        [_filing("10-K", "0000001001"), _filing("10-Q", "0000002002")],
    )

    assert us_companies(database, Path("sources")) == (
        Company("MOVED, INC.", "0000002002", ("0000001001",)),
    )


def test_a_company_no_ticker_leads_to_is_named_by_its_highest_number(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both numbers are a decision's: the one the SEC gave last names the company."""
    _found(
        monkeypatch,
        [
            _company(
                1,
                "BY HAND CORP",
                ("0000001001", FoundBy.DECISION),
                ("0000002002", FoundBy.DECISION),
            )
        ],
        [_filing("10-K", "0000001001")],
    )

    assert us_companies(database, Path("sources")) == (
        Company("BY HAND CORP", "0000002002", ("0000001001",)),
    )


def test_a_report_two_numbers_file_together_counts_for_both_companies(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A parent and a subsidiary of the universe that file one 10-K are both listed."""
    _found(
        monkeypatch,
        [
            _company(1, "PARENT INC", ("0000001001", FoundBy.TICKER)),
            _company(2, "CHILD CO", ("0000002002", FoundBy.TICKER)),
        ],
        [_filing("10-K", "0000001001", "0000002002")],
    )

    assert [each.name for each in us_companies(database, Path("sources"))] == [
        "PARENT INC",
        "CHILD CO",
    ]


def test_a_company_of_the_trial_keeps_the_name_the_trial_gives_it(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0091: it is called one thing in every run, found by its number."""
    apple = next(company for company in COMPANIES if company.name == "Apple")
    _found(
        monkeypatch,
        [_company(1, "APPLE INC.", (apple.number, FoundBy.TICKER))],
        [_filing("10-K", apple.number)],
    )

    assert us_companies(database, Path("sources")) == (apple,)
