"""Fixtures shared by the whole pyvalue test suite.

No test touches the real database (``data/pyvalue.db``): every database a test
uses is built here, in pytest's temporary folder. And no test reaches the
network: a fixture that applies to every test makes any real request fail.

Author: Emre Tezel
"""

import shutil
import sqlite3
import urllib.request
from collections.abc import Callable, Iterator, Mapping
from datetime import date
from pathlib import Path

import pytest

from pyvalue.db import Database, migrate
from pyvalue.db.connection import connect
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import Member, build_package
from pyvalue.universe import FUNDS

# The checked-in sample data: tests/fixtures.
_FIXTURES: Path = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every real request fail, in every test.

    Every download of pyvalue goes through one opener built by urllib. A test
    of a download installs its own stand-in over this one; any other test
    that would reach the network fails here instead of quietly fetching.
    """

    def build_opener(*handlers: type[urllib.request.BaseHandler]) -> urllib.request.OpenerDirector:
        pytest.fail("a test tried to reach the network")

    monkeypatch.setattr(urllib.request, "build_opener", build_opener)


@pytest.fixture
def database_path(tmp_path: Path) -> Path:
    """Return a path for a temporary database that does not exist yet."""
    return tmp_path / "pyvalue.db"


@pytest.fixture
def migrated_path(database_path: Path) -> Path:
    """Return the path of a temporary database at the latest schema version."""
    migrate(database_path)
    return database_path


@pytest.fixture
def database(migrated_path: Path) -> Database:
    """Return a ``Database`` on a temporary file at the latest schema version.

    This is the door every component uses, so it is the door the tests of the
    components use too (ADR 0008).
    """
    return Database(migrated_path)


@pytest.fixture
def migrated_db(migrated_path: Path) -> Iterator[sqlite3.Connection]:
    """Yield a connection to a temporary database at the latest schema version.

    Only for the tests of ``pyvalue.db`` itself and of the schema. The
    connection is opened the way pyvalue opens every connection: foreign keys
    enforced, no implicit transactions.
    """
    connection = connect(migrated_path)
    try:
        yield connection
    finally:
        connection.close()


@pytest.fixture
def nport_samples() -> Path:
    """Return the folder of the sample holdings filing, ``tests/fixtures/nport``.

    The file is named by the fund's code and described in the folder's README.
    """
    return _FIXTURES / "nport"


@pytest.fixture
def xbrl_samples() -> Path:
    """Return the folder of the sample tagged report, ``tests/fixtures/xbrl``.

    Its files, and the case each of its figures stands for, are described in
    the folder's README.
    """
    return _FIXTURES / "xbrl"


# Packs the sample tagged report into a saved zip: (folder, form, filed on,
# filing number, replacements in the data file) -> the zip.
type SaveSample = Callable[[Path, str, date, str, Mapping[bytes, bytes]], Path]

# The sample's files, by the kind the download gives each.
_SAMPLE_FILES: tuple[tuple[str, Kind], ...] = (
    ("alph-20251231_htm.xml", Kind.INSTANCE),
    ("alph-20251231.xsd", Kind.SCHEMA),
    ("alph-20251231_cal.xml", Kind.CALCULATION),
    ("alph-20251231_pre.xml", Kind.PRESENTATION),
)


@pytest.fixture
def save_sample(xbrl_samples: Path) -> SaveSample:
    """Return a function that saves the sample report as the download saves a filing.

    The report is Alpha Corp's, SEC number 0000001001. A test may change its
    data file by replacing bytes, to make a later report that restates it.
    """

    def save(
        folder: Path, form: str, filed_on: date, accession: str, change: Mapping[bytes, bytes]
    ) -> Path:
        members: list[Member] = []
        for name, kind in _SAMPLE_FILES:
            body = (xbrl_samples / name).read_bytes()
            if kind is Kind.INSTANCE:
                for old, new in change.items():
                    body = body.replace(old, new)
            members.append(Member(name, kind, body))
        filing = Filing("0000001001", "ALPHA CORP", form, filed_on, accession)
        path = folder / f"{accession}.zip"
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(build_package(filing, date(2026, 12, 7), b"{}", members))
        return path

    return save


@pytest.fixture
def filings_dir(tmp_path: Path, nport_samples: Path) -> Path:
    """Return a temporary folder holding the sample filing as the load expects it.

    The sample is copied under the file name of the pinned filing it stands
    in for, so a load that reads this folder downloads nothing.
    """
    folder = tmp_path / "sec"
    folder.mkdir()
    for fund in FUNDS:
        shutil.copyfile(nport_samples / f"{fund.code}.xml", folder / fund.filing_file_name)
    return folder
