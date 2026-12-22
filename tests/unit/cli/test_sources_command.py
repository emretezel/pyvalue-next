"""Tests for ``pyvalue sources download``.

The command is thin: it calls the download and prints what it did. So most
tests here hand it a prepared outcome and read what it prints. What the
download itself does is tested end to end in
``tests/integration/test_sources_download.py``.

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.cli import main
from pyvalue.db import Database
from pyvalue.poc import COMPANIES
from pyvalue.sources import (
    DEFAULT_REPORTS_DIR,
    DEFAULT_SOURCES_DIR,
    FilingStatus,
    SecDownload,
    report_of_a_us_company,
)
from pyvalue.sources.sec import (
    Filing,
    FilingOutcome,
    Finding,
    FoundBy,
    ReportFiles,
    Security,
)

# The SEC's numbers of the seven companies the proof of concept began with
# (ADR 0068). It has 30 more since ADR 0077.
_TRIAL: frozenset[str] = frozenset(
    {
        "0001045810",  # Nvidia
        "0000796343",  # Adobe
        "0000789019",  # Microsoft
        "0000320193",  # Apple
        "0000732717",  # AT&T
        "0000018230",  # Caterpillar
        "0001383312",  # Broadridge
    }
)

_REPORTS = ReportFiles(
    securities=DEFAULT_REPORTS_DIR / "sec" / "securities.csv",
    filings=DEFAULT_REPORTS_DIR / "sec" / "filings.csv",
)


def _filing(number: int) -> Filing:
    """Return a made-up report: a yearly one for an odd number, a quarterly one for an even."""
    return Filing(
        cik="0000001001",
        company="ALPHA CORP",
        form="10-K" if number % 2 else "10-Q",
        filed_on=date(2016, 2, 1),
        accession=f"0001001001-16-{number:06d}",
    )


# How many pages a made-up filing has, by its state. A filing with tagged
# statements has them only where the download was told to keep them (ADR 0046,
# ADR 0069): here, as if every such filing were one of those.
_PAGES: dict[FilingStatus, int] = {
    FilingStatus.SAVED: 7,
    FilingStatus.NO_TAGGED_STATEMENTS: 4,
    FilingStatus.NO_DATA_FILE: 2,
    FilingStatus.NO_TAGGED_DATA: 3,
}


def _outcome(statuses: list[FilingStatus], stopped_early: bool = False) -> SecDownload:
    """Return what a run would report for filings in the given states."""
    alpha = Security(isin="US00000A0001", company_id=1, company="Alpha Corp")
    beta = Security(isin="US00000B0002", company_id=2, company="Beta Plc")
    gamma = Security(isin="US00000C0003", company_id=3, company="Gamma Inc")
    return SecDownload(
        securities=3,
        companies=3,
        indexes=44,
        indexes_fetched=2,
        asked_of_openfigi=1,
        findings=(
            Finding(alpha, ("ALPH",), (("0000001001", FoundBy.TICKER),), ""),
            Finding(beta, (), (("0000001002", FoundBy.DECISION),), "OpenFIGI names no US ticker"),
            Finding(gamma, ("GAMM",), (), "the ticker is not in the SEC's list"),
        ),
        outcomes=tuple(
            FilingOutcome(_filing(number), status, 0, _PAGES.get(status, 0), "")
            for number, status in enumerate(statuses, start=1)
        ),
        chosen=len(statuses),
        downloaded=sum(1 for status in statuses if status is FilingStatus.SAVED),
        pages_added=3,
        stopped_early=stopped_early,
        reports=_REPORTS,
    )


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a temporary working folder with a migrated database and no settings file."""
    monkeypatch.chdir(tmp_path)
    assert main(["db", "migrate"]) == 0
    return tmp_path


def _stub(monkeypatch: pytest.MonkeyPatch, outcome: SecDownload) -> dict[str, object]:
    """Put a prepared outcome in place of the download and return what it was called with."""
    seen: dict[str, object] = {}

    def download(database: Database, **arguments: object) -> SecDownload:
        seen.update(arguments, database=database.path)
        return outcome

    monkeypatch.setattr("pyvalue.cli.app.download_sec", download)
    return seen


def test_the_command_prints_its_counts_once(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The author's rule: counts once at the end, never a line per step."""
    statuses = [
        FilingStatus.SAVED,
        FilingStatus.SAVED,
        FilingStatus.NO_TAGGED_STATEMENTS,
        FilingStatus.NO_DATA_FILE,
        FilingStatus.NO_TAGGED_DATA,
        FilingStatus.NO_TAGGED_DATA,
        FilingStatus.NOT_DOWNLOADED,
    ]
    _stub(monkeypatch, _outcome(statuses))
    capsys.readouterr()

    status = main(["sources", "download"])

    output = capsys.readouterr()
    assert status == 0
    assert output.err == ""
    assert output.out.splitlines() == [
        f"Database: {Path('data') / 'pyvalue.db'}",
        "Securities of the universe: 3 in 3 companies",
        "Quarterly indexes: 44, fetched this run: 2",
        "Securities asked of OpenFIGI this run: 1",
        "Securities found at the SEC: 2, of them 1 by a decision alone",
        "Companies found at the SEC: 2, under 2 of the SEC's numbers",
        # ADR 0054: the yearly and the quarterly reports apart.
        "Filings listed: 7: 4 yearly, 3 quarterly",
        "Filings this run was to have: 7",
        "Downloaded in this run: 2",
        # ADR 0088: apart from the downloads, of which none was saved before.
        "Saved before, and given their pages in this run: 3",
        "Saved with tagged statements: 2",
        "Saved with a data file that tags no statement: 1",
        "Saved without a data file: 1",
        "Saved without tagged data: 2",
        # ADR 0046: 4 for the cover page, 2 without a data file, 3 and 3.
        "Pages saved for the filings without tagged statements: 12",
        # ADR 0069: counted apart, 7 and 7 for the two reports that are saved.
        "Pages saved for the filings with tagged statements: 14",
        "Failed in this run: 0",
        "Not downloaded yet: 1",
        f"How each security was found: {_REPORTS.securities}",
        f"Every filing: {_REPORTS.filings}",
    ]


def test_the_command_hands_the_download_its_folders_and_the_settings_reader(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0045: the two halves of ``data``; the contact string is not read here."""
    seen = _stub(monkeypatch, _outcome([FilingStatus.SAVED]))

    assert main(["sources", "download", "--limit", "20"]) == 0

    assert seen["sources_dir"] == DEFAULT_SOURCES_DIR
    assert seen["reports_dir"] == DEFAULT_REPORTS_DIR
    assert seen["limit"] == 20
    assert seen["database"] == Path("data") / "pyvalue.db"
    # A function, not a value: the download asks for the string itself.
    assert callable(seen["user_agent"])
    assert callable(seen["lists_progress"])
    assert callable(seen["filings_progress"])


def test_the_command_tells_the_download_the_rule_of_us_companies(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0088: their reports are saved with their pages, on every run and without a flag."""
    seen = _stub(monkeypatch, _outcome([FilingStatus.SAVED]))

    assert main(["sources", "download"]) == 0

    assert seen["keep_pages"] is report_of_a_us_company
    # Without the flag the run is for every company found.
    assert seen["only"] is None


def test_with_the_flag_the_run_is_for_the_trials_companies_alone(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The author's word of 2026-12-18: nothing of the other companies while the trial runs."""
    seen = _stub(monkeypatch, _outcome([FilingStatus.SAVED]))

    assert main(["sources", "download", "--poc-only"]) == 0

    told = seen["only"]
    assert isinstance(told, frozenset)
    assert told == frozenset(each.number for each in COMPANIES)
    # The seven it began with, and 29 of the 30 it was widened to (ADR 0077,
    # ADR 0082, ADR 0084).
    assert told > _TRIAL
    assert len(told) == 36
    # Their pages are kept with the flag as without it.
    assert seen["keep_pages"] is report_of_a_us_company
    assert seen["limit"] is None


def test_without_a_limit_every_company_is_downloaded(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The limit is for a trial run only."""
    seen = _stub(monkeypatch, _outcome([FilingStatus.SAVED]))

    main(["sources", "download"])

    assert seen["limit"] is None


def test_another_database_can_be_named(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """--db works as it does for the other commands."""
    seen = _stub(monkeypatch, _outcome([FilingStatus.SAVED]))

    main(["sources", "download", "--db", "elsewhere.db"])

    assert seen["database"] == Path("elsewhere.db")


def test_a_run_that_left_a_filing_behind_ends_as_failed(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The counts are printed all the same; the next run tries the filing again."""
    _stub(monkeypatch, _outcome([FilingStatus.SAVED, FilingStatus.FAILED]))

    status = main(["sources", "download"])

    output = capsys.readouterr()
    assert status == 1
    assert "Failed in this run: 1" in output.out
    assert output.err == ""


def test_a_run_that_gave_up_says_so(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """ADR 0045: after too many failures in a row the run stops and says what to do."""
    _stub(monkeypatch, _outcome([FilingStatus.FAILED, FilingStatus.NOT_DOWNLOADED], True))

    status = main(["sources", "download"])

    output = capsys.readouterr()
    assert status == 1
    assert "Not downloaded yet: 1" in output.out
    assert output.err.startswith(
        "pyvalue: error: the run stopped because too many filings in a row"
    )
    assert "Run the command again later" in output.err


def test_an_empty_universe_is_reported_as_one_line(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The real download, on a database without a universe: nothing is asked of anyone."""
    capsys.readouterr()

    status = main(["sources", "download"])

    output = capsys.readouterr()
    assert status == 1
    assert output.out == ""
    assert output.err == (
        "pyvalue: error: the universe is empty; run `pyvalue universe load` first\n"
    )
    assert not (workspace / "data" / "sources").exists()


def test_without_the_contact_line_nothing_is_requested(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The real download, with a universe and no settings file.

    It stops at the settings, before any request: the fixture that guards the
    network would fail the test otherwise.
    """
    with Database(Path("data") / "pyvalue.db").unit_of_work() as work:
        company = work.companies.add(name="Alpha Corp", lei=None)
        work.instruments.add(company_id=company.company_id, isin="US00000A0001")
    capsys.readouterr()

    status = main(["sources", "download"])

    output = capsys.readouterr()
    assert status == 1
    assert "private/config.toml does not exist" in output.err
    assert not (workspace / "data" / "sources").exists()


def test_a_missing_database_is_reported_as_one_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """As for every command that reads the database."""
    monkeypatch.chdir(tmp_path)

    status = main(["sources", "download"])

    assert status == 1
    assert capsys.readouterr().err.startswith("pyvalue: error: ")


@pytest.mark.parametrize("limit", ["0", "-3", "many", "1.5"])
def test_a_limit_that_is_no_number_of_companies_is_a_usage_error(
    limit: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """argparse ends with status 2 and says what is wrong."""
    with pytest.raises(SystemExit) as raised:
        main(["sources", "download", "--limit", limit])

    assert raised.value.code == 2
    assert "is not a number of companies (1 or more)" in capsys.readouterr().err


@pytest.mark.parametrize("arguments", [["sources"], ["sources", "nonsense"]])
def test_sources_requires_a_known_action(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """As for the other command groups."""
    with pytest.raises(SystemExit) as raised:
        main(arguments)

    assert raised.value.code == 2
    assert "usage: pyvalue sources" in capsys.readouterr().err
