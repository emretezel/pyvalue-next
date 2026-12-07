"""Tests for ``pyvalue universe load``.

The command reads and writes under the folder it is run from, so every test
runs it in a temporary folder. None touches the network: either the sample
filing is already in place, or the run stops before a download.

Author: Emre Tezel
"""

import shutil
from datetime import date
from pathlib import Path

import pytest

from pyvalue.cli import main
from pyvalue.universe import DEFAULT_FILINGS_DIR, DEFAULT_OUTPUT_DIR, FUNDS, Exclusion
from pyvalue.universe.decisions.added import read_additions


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, nport_samples: Path) -> Path:
    """Return a temporary working folder with a migrated database and the sample filing.

    It mirrors a checkout after ``pyvalue db migrate`` and one earlier download:
    ``data/pyvalue.db`` and ``data/sources/sec/funds/``. There is no ``private/config.toml``.

    The package's own hand-kept list is about real companies, and it acts
    whatever the filing holds. The sample list stands in for it, so that the
    numbers below are those of the samples alone.
    """
    monkeypatch.chdir(tmp_path)
    assert main(["db", "migrate"]) == 0
    filings = tmp_path / DEFAULT_FILINGS_DIR
    filings.mkdir(parents=True)
    for fund in FUNDS:
        shutil.copyfile(nport_samples / f"{fund.code}.xml", filings / fund.filing_file_name)
    sample_list = read_additions(nport_samples / "decisions" / "added.csv")
    monkeypatch.setattr("pyvalue.universe.pipeline.packaged_additions", lambda: sample_list)
    return tmp_path


def test_load_fills_the_database_and_says_what_it_did(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The numbers of the sample filing and the sample hand-kept list.

    Both are described in ``tests/fixtures/nport/README.md``.
    """
    capsys.readouterr()

    status = main(["universe", "load"])

    output = capsys.readouterr()
    assert status == 0
    assert output.err == ""
    assert output.out.splitlines() == [
        f"Database: {Path('data') / 'pyvalue.db'}",
        "Filing URTH 0001004726-26-010092: already there",
        "Lines read: 31",
        "Lines not loaded: 11 (3 debt or derivative, 4 without a valid ISIN, "
        "4 receipt of a company already loaded, 0 kept out by decision)",
        "Securities: 19, of which 5 receipts (2 kept as the company's only line, 3 not loaded)",
        "Added: 15 companies and 17 instruments",
        "Joined to an existing company: 1 by legal-entity identifier, 1 by name",
        "Legal-entity identifiers filled in: 1",
        "Decisions on legal-entity identifiers used: 0; companies corrected: 0",
        "Decisions on company names used: 0; companies renamed: 0",
        "Securities kept out of the universe by decision: 0",
        "Receipts read as their ordinary share by decision: 0",
        "Securities on the hand-kept list: 1",
        "The database now holds 15 companies and 17 instruments",
        "Holding lines stored: 20, 15 with a SEDOL",
        "Instruments neither held by a fund nor on the hand-kept list: 0",
        f"Lines not loaded are listed in {DEFAULT_OUTPUT_DIR / 'lines_not_loaded.csv'}",
        f"Cases for the agent: 2, listed in {DEFAULT_OUTPUT_DIR / 'cases_for_agent.csv'}",
    ]
    assert (workspace / DEFAULT_OUTPUT_DIR / "lines_not_loaded.csv").is_file()
    assert (workspace / DEFAULT_OUTPUT_DIR / "cases_for_agent.csv").is_file()


def test_a_second_load_adds_nothing(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Running the command again is harmless and says so."""
    main(["universe", "load"])
    capsys.readouterr()

    status = main(["universe", "load"])

    lines = capsys.readouterr().out.splitlines()
    assert status == 0
    assert "Added: 0 companies and 0 instruments" in lines
    assert "Securities on the hand-kept list: 1" in lines
    assert "The database now holds 15 companies and 17 instruments" in lines
    assert "Instruments neither held by a fund nor on the hand-kept list: 0" in lines
    assert lines[-1].startswith("Cases for the agent: 2, ")


def test_a_database_that_holds_an_excluded_security_gives_one_line_and_status_one(
    workspace: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0013: the load does not delete; it says that the database has to be rebuilt."""
    main(["universe", "load"])
    # The package's own exclusions are about real securities. Stand in one
    # that names a sample security the first load has just put in.
    monkeypatch.setattr(
        "pyvalue.universe.pipeline.packaged_exclusions",
        lambda: (
            Exclusion(
                isin="US00000H0017",
                company="Eta Holdings Ltd",
                decided_on=date(2026, 11, 21),
                evidence="Made up for a test",
            ),
        ),
    )
    capsys.readouterr()

    status = main(["universe", "load"])

    output = capsys.readouterr()
    assert status == 1
    assert output.out == ""
    assert output.err.splitlines() == [
        f"pyvalue: error: {Path('data') / 'pyvalue.db'} holds securities that a decision keeps "
        "out of the universe: US00000H0017. The load does not delete rows, so the database has "
        "to be rebuilt: set the file aside, run `pyvalue db migrate`, then "
        "`pyvalue universe load`"
    ]


def test_the_database_option_points_the_load_elsewhere(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """--db works as it does for ``db migrate``; the filings stay where they are."""
    other = workspace / "elsewhere" / "other.db"
    assert main(["db", "migrate", "--db", str(other)]) == 0
    capsys.readouterr()

    status = main(["universe", "load", "--db", str(other)])

    assert status == 0
    assert capsys.readouterr().out.splitlines()[0] == f"Database: {other}"


def test_a_missing_database_gives_one_line_and_status_one(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The load does not create a database; it says which command does."""
    capsys.readouterr()

    status = main(["universe", "load", "--db", str(workspace / "absent.db")])

    output = capsys.readouterr()
    assert status == 1
    assert output.out == ""
    assert output.err.startswith("pyvalue: error: there is no database at ")
    assert "run `pyvalue db migrate`" in output.err
    assert len(output.err.splitlines()) == 1
    assert not (workspace / "absent.db").exists()


def test_a_missing_filing_without_the_contact_line_stops_before_any_download(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """ADR 0009: no contact line, no request; the message names the line to add."""
    (workspace / DEFAULT_FILINGS_DIR / FUNDS[0].filing_file_name).unlink()
    capsys.readouterr()

    status = main(["universe", "load"])

    output = capsys.readouterr()
    assert status == 1
    assert output.out == ""
    assert output.err.startswith(
        f"pyvalue: error: {Path('private') / 'config.toml'} does not exist; create it and add "
        "a section [sec]"
    )
    assert len(output.err.splitlines()) == 1
    # Nothing was fetched, and nothing was loaded.
    assert not (workspace / DEFAULT_FILINGS_DIR / FUNDS[0].filing_file_name).exists()
    assert not (workspace / DEFAULT_OUTPUT_DIR).exists()


def test_a_damaged_filing_gives_one_line_and_status_one(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A file that is not the pinned filing is named, and the database stays empty."""
    (workspace / DEFAULT_FILINGS_DIR / FUNDS[0].filing_file_name).write_text("<html></html>")
    capsys.readouterr()

    status = main(["universe", "load"])

    output = capsys.readouterr()
    assert status == 1
    assert output.err.startswith("pyvalue: error: ")
    assert "is not an N-PORT filing" in output.err
    assert len(output.err.splitlines()) == 1


def test_a_filing_whose_identifiers_are_no_sedols_gives_one_line_and_status_one(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """ADR 0044: the adapter's guard reaches the user as one line; nothing is loaded."""
    path = workspace / DEFAULT_FILINGS_DIR / FUNDS[0].filing_file_name
    # Every SEDOL of the sample starts with B000. With a vowel it is none.
    path.write_text(
        path.read_text(encoding="utf-8").replace('value="B000', 'value="A000'), encoding="utf-8"
    )
    capsys.readouterr()

    status = main(["universe", "load"])

    output = capsys.readouterr()
    assert status == 1
    assert output.out == ""
    assert output.err.splitlines() == [
        "pyvalue: error: URTH: only 0 of 12 share lines not held in US dollars carry a valid "
        "SEDOL as their internal identifier, fewer than 98 in a hundred; the identifier in "
        "this filing may no longer be a SEDOL"
    ]
    assert not (workspace / DEFAULT_OUTPUT_DIR).exists()


@pytest.mark.parametrize("arguments", [["universe"], ["universe", "nonsense"]])
def test_bad_usage_exits_with_status_two(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """argparse reports a missing or unknown action and exits with 2."""
    with pytest.raises(SystemExit) as raised:
        main(arguments)

    assert raised.value.code == 2
    assert "usage: pyvalue universe" in capsys.readouterr().err
