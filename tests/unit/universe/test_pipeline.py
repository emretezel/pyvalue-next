"""Tests for ``pyvalue.universe.pipeline``: obtaining the filing around a load.

What the load does with the lines is tested in ``test_load.py`` and, end to
end, in ``tests/integration/test_universe_load.py``. These tests are about the
files: which are downloaded, which are reused, what is asked of the SEC, and
which decisions reach the load.

Every run here passes its own hand-kept list, mostly an empty one. The four
other shipped decision files are about real securities and match nothing in
the sample filing, but the shipped list of ``added.csv`` acts whatever the
filing holds, so a test that left it to the default would count the real
rows.

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.db import Database
from pyvalue.sources import SourceError
from pyvalue.universe import (
    DEFAULT_FILINGS_DIR,
    DEFAULT_OUTPUT_DIR,
    FUNDS,
    Addition,
    Exclusion,
    FilingError,
    NameDecision,
    OrdinaryShare,
    UniverseError,
    load_universe,
)
from pyvalue.universe.decisions.added import packaged_additions
from pyvalue.universe.filing.pinned import filing_address

_CONTACT: str = "Sample Person sample@example.org"


def _never_asked() -> str:
    """Stand in for the settings; fails the test if the contact string is requested."""
    pytest.fail("the contact string was requested although nothing had to be downloaded")


def _never_fetched(url: str, user_agent: str) -> bytes:
    """Stand in for the network; fails the test if anything is fetched."""
    pytest.fail(f"{url} was fetched although the filing was already there")


def test_the_two_default_folders_sit_in_the_two_halves_of_the_data_folder() -> None:
    """ADR 0045: a download goes under ``sources``, what a run writes under ``reports``.

    Both are relative, like the database path: they belong to the folder
    pyvalue is run from.
    """
    assert Path("data") / "sources" / "sec" / "funds" == DEFAULT_FILINGS_DIR
    assert Path("data") / "reports" / "universe" == DEFAULT_OUTPUT_DIR
    assert not DEFAULT_FILINGS_DIR.is_absolute()
    assert not DEFAULT_OUTPUT_DIR.is_absolute()


def test_a_filing_that_is_there_is_used_without_asking_for_anything(
    database: Database, filings_dir: Path, tmp_path: Path
) -> None:
    """ADR 0009: a later run needs neither the network nor the contact line."""
    outcome = load_universe(
        database, filings_dir, tmp_path / "universe", _never_asked, _never_fetched, additions=()
    )

    assert outcome.downloaded == ()
    assert outcome.result.lines_read == 31
    assert outcome.output.lines_not_loaded == tmp_path / "universe" / "lines_not_loaded.csv"
    assert outcome.output.cases_for_agent.is_file()


def test_the_decisions_shipped_with_the_package_are_applied_by_default(
    database: Database, filings_dir: Path, tmp_path: Path
) -> None:
    """ADR 0010, 0012, 0013, 0015 and 0039: a caller that passes none gets the package's own.

    Four of the shipped files are about real securities, so on the sample
    filing they are read and match nothing. The hand-kept list acts whatever
    the filing holds, so its rows are all added. A caller's own decisions
    replace the shipped ones.
    """
    shipped = load_universe(
        database, filings_dir, tmp_path / "universe", _never_asked, _never_fetched
    )
    named = load_universe(
        database,
        filings_dir,
        tmp_path / "universe",
        _never_asked,
        _never_fetched,
        name_decisions=[
            NameDecision(
                isin="JP300000I006",
                name="Iota KK",
                decided_on=date(2026, 11, 21),
                evidence="Made up for a test",
            )
        ],
    )

    assert (shipped.result.lei_decisions_used, shipped.result.name_decisions_used) == (0, 0)
    assert (shipped.result.exclusions_used, shipped.result.ordinary_shares_used) == (0, 0)
    on_the_list = len(packaged_additions())
    assert shipped.result.added_by_hand == on_the_list
    assert (shipped.result.companies, shipped.result.instruments) == (
        14 + on_the_list,
        16 + on_the_list,
    )
    assert (named.result.name_decisions_used, named.result.companies_renamed) == (1, 1)


def test_a_callers_hand_kept_list_adds_its_securities(
    database: Database, filings_dir: Path, tmp_path: Path
) -> None:
    """ADR 0039: the list reaches the load, after every line of the fund."""
    outcome = load_universe(
        database,
        filings_dir,
        tmp_path / "universe",
        _never_asked,
        _never_fetched,
        additions=[
            Addition(
                isin="KR70000P0005",
                name="Pi Semiconductor Inc",
                lei="549300PI000000000010",
                decided_on=date(2026, 12, 6),
                evidence="Made up for a test",
            )
        ],
    )

    result = outcome.result
    assert (result.added_by_hand, result.companies, result.instruments) == (1, 15, 17)
    assert (result.holdings_stored, result.instruments_left_over) == (20, 0)


def test_a_callers_exclusions_keep_a_security_out(
    database: Database, filings_dir: Path, tmp_path: Path
) -> None:
    """ADR 0013: the exclusions reach the load, and an existing database is refused."""
    exclusions = [
        Exclusion(
            isin="US00000H0017",
            company="Eta Holdings Ltd",
            decided_on=date(2026, 11, 21),
            evidence="Made up for a test",
        )
    ]

    outcome = load_universe(
        database,
        filings_dir,
        tmp_path / "universe",
        _never_asked,
        _never_fetched,
        exclusions=exclusions,
        additions=(),
    )

    assert (outcome.result.exclusions_used, outcome.result.companies) == (1, 13)
    # The line is reported in the file of lines that were not loaded.
    assert "URTH,12,excluded_by_decision," in outcome.output.lines_not_loaded.read_text(
        encoding="utf-8"
    )


def test_an_exclusion_stops_the_run_on_a_database_that_holds_the_security(
    database: Database, filings_dir: Path, tmp_path: Path
) -> None:
    """Nothing is written, and the output files of the earlier run are left as they were."""
    first = load_universe(
        database, filings_dir, tmp_path / "universe", _never_asked, _never_fetched, additions=()
    )
    before = first.output.lines_not_loaded.read_bytes()
    exclusions = [
        Exclusion(
            isin="US00000H0017",
            company="Eta Holdings Ltd",
            decided_on=date(2026, 11, 21),
            evidence="Made up for a test",
        )
    ]

    with pytest.raises(UniverseError, match="has to be rebuilt"):
        load_universe(
            database,
            filings_dir,
            tmp_path / "universe",
            _never_asked,
            _never_fetched,
            exclusions=exclusions,
            additions=(),
        )

    assert first.output.lines_not_loaded.read_bytes() == before


def test_a_callers_swap_reads_a_receipt_as_its_ordinary_share(
    database: Database, filings_dir: Path, tmp_path: Path
) -> None:
    """ADR 0015: the swaps reach the load, and the receipt's lines are loaded under the share."""
    outcome = load_universe(
        database,
        filings_dir,
        tmp_path / "universe",
        _never_asked,
        _never_fetched,
        ordinary_shares=[
            OrdinaryShare(
                isin="US00000O0018",
                ordinary_isin="SG00000O0017",
                company="Omicron Ltd",
                decided_on=date(2026, 11, 21),
                evidence="Made up for a test",
            )
        ],
        additions=(),
    )

    result = outcome.result
    assert (result.ordinary_shares_used, result.companies, result.instruments) == (1, 14, 16)
    # One receipt fewer: the swapped line is an ordinary line.
    assert (result.receipts_recognised, result.receipts_kept) == (4, 1)


def test_a_missing_filing_is_downloaded_once_and_kept(
    database: Database, nport_samples: Path, tmp_path: Path
) -> None:
    """The pinned filing is fetched at its own address, with the contact string.

    The address is on ``www.sec.gov``, the one place the contact string may
    go. Nothing else is fetched: the fund's adapter reads the filing alone
    (ADR 0044).
    """
    filings_dir = tmp_path / "sec"
    by_url = {filing_address(fund): nport_samples / f"{fund.code}.xml" for fund in FUNDS}
    calls: list[tuple[str, str]] = []

    def fetch(url: str, user_agent: str) -> bytes:
        calls.append((url, user_agent))
        return by_url[url].read_bytes()

    outcome = load_universe(
        database, filings_dir, tmp_path / "universe", lambda: _CONTACT, fetch, additions=()
    )

    assert outcome.downloaded == FUNDS
    assert calls == [(filing_address(fund), _CONTACT) for fund in FUNDS]
    assert [url.split("/")[2] for url, _ in calls] == ["www.sec.gov"]
    assert sorted(path.name for path in filings_dir.iterdir()) == sorted(
        fund.filing_file_name for fund in FUNDS
    )

    # The second run finds it and fetches nothing.
    again = load_universe(
        database, filings_dir, tmp_path / "universe", _never_asked, _never_fetched, additions=()
    )

    assert again.downloaded == ()
    assert again.result.instruments_added == 0


def test_a_failed_download_stops_the_run_before_the_database_is_touched(
    database: Database, tmp_path: Path
) -> None:
    """No filing, no load: the tables stay empty and no output is written."""

    def fetch(url: str, user_agent: str) -> bytes:
        raise SourceError(f"cannot download {url}: no network")

    with pytest.raises(SourceError, match="no network"):
        load_universe(
            database, tmp_path / "sec", tmp_path / "universe", lambda: _CONTACT, fetch, additions=()
        )

    with database.unit_of_work() as work:
        assert work.companies.all() == ()
    assert not (tmp_path / "universe").exists()


def test_a_wrong_file_under_the_pinned_name_stops_the_run(
    database: Database, filings_dir: Path, tmp_path: Path
) -> None:
    """A file that is there is trusted only as far as its own content confirms the pin."""
    (fund,) = FUNDS
    path = filings_dir / fund.filing_file_name
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "<seriesId>S000035395</seriesId>", "<seriesId>S000099999</seriesId>"
        ),
        encoding="utf-8",
    )

    with pytest.raises(FilingError, match="is not the pinned URTH filing"):
        load_universe(
            database, filings_dir, tmp_path / "universe", _never_asked, _never_fetched, additions=()
        )

    with database.unit_of_work() as work:
        assert work.companies.all() == ()


def test_a_filing_the_adapter_no_longer_understands_stops_the_run(
    database: Database, filings_dir: Path, tmp_path: Path
) -> None:
    """ADR 0044: the internal identifiers stop being SEDOLs, and nothing is loaded.

    Every SEDOL of the sample starts with ``B0000``. Spelled with a vowel in
    that place they are no SEDOLs any more, which is what a change of
    iShares' habit would look like.
    """
    (fund,) = FUNDS
    path = filings_dir / fund.filing_file_name
    text = path.read_text(encoding="utf-8")
    assert text.count('value="B000') == 16
    path.write_text(text.replace('value="B000', 'value="A000'), encoding="utf-8")

    with pytest.raises(UniverseError, match="URTH: only 0 of 12 share lines") as raised:
        load_universe(
            database, filings_dir, tmp_path / "universe", _never_asked, _never_fetched, additions=()
        )

    assert "may no longer be a SEDOL" in str(raised.value)
    with database.unit_of_work() as work:
        assert work.companies.all() == ()
    assert not (tmp_path / "universe").exists()
