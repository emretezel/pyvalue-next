"""Tests for ``pyvalue.sources.store``: where a downloaded file is kept, and how.

Author: Emre Tezel
"""

import gzip
from pathlib import Path

import pytest

from pyvalue.sources import DEFAULT_REPORTS_DIR, DEFAULT_SOURCES_DIR, SourceError
from pyvalue.sources.store import (
    filer_folder,
    filing_file,
    funds_folder,
    list_file,
    read_packed,
    safe_part,
    save_packed,
    save_whole,
    unpacked,
)


def test_the_two_default_folders_are_the_two_halves_of_the_data_folder() -> None:
    """ADR 0045: what was downloaded, and what a run writes for a person."""
    assert Path("data") / "sources" == DEFAULT_SOURCES_DIR
    assert Path("data") / "reports" / "sources" == DEFAULT_REPORTS_DIR
    assert not DEFAULT_SOURCES_DIR.is_absolute()
    assert not DEFAULT_REPORTS_DIR.is_absolute()


def test_a_list_is_kept_under_the_sources_own_name(tmp_path: Path) -> None:
    """Who served it comes first, then ``lists``, then the source's name for it."""
    assert (
        list_file(tmp_path, "sec", "full-index", "2016-QTR1.gz")
        == tmp_path / "sec" / "lists" / "full-index" / "2016-QTR1.gz"
    )
    assert (
        list_file(tmp_path, "sec", "tickers.json.gz")
        == tmp_path / "sec" / "lists" / "tickers.json.gz"
    )


def test_a_filing_is_kept_under_the_sources_numbers(tmp_path: Path) -> None:
    """The filer's folder and the filing's file carry the source's own numbers."""
    path = filing_file(tmp_path, "sec", "0000320193", "0000320193-26-000026", ".zip")

    assert path == tmp_path / "sec" / "filings" / "0000320193" / "0000320193-26-000026.zip"


def test_a_filers_filings_are_kept_in_one_folder(tmp_path: Path) -> None:
    """The folder a filing's file is in, known in one place."""
    folder = filer_folder(tmp_path, "sec", "0000320193")

    assert folder == tmp_path / "sec" / "filings" / "0000320193"
    assert (
        filing_file(tmp_path, "sec", "0000320193", "0000320193-26-000026", ".zip").parent == folder
    )
    with pytest.raises(SourceError, match="cannot be used as a file or folder name"):
        filer_folder(tmp_path, "sec", "../up")


@pytest.mark.parametrize(
    "name",
    ["", ".", "..", "../up", "a/b", "a\\b", ".hidden", "-option", "with space", "café"],
)
def test_a_name_that_could_leave_its_folder_is_refused(name: str) -> None:
    """A name out of a downloaded file must never choose a folder."""
    with pytest.raises(SourceError, match="cannot be used as a file or folder name"):
        safe_part(name)


@pytest.mark.parametrize("name", ["sec", "0000320193", "0000320193-26-000026.zip", "a_b.c-d"])
def test_an_ordinary_name_is_taken_as_it_is(name: str) -> None:
    """Letters, digits, dots, dashes and underscores."""
    assert safe_part(name) == name


def test_a_filing_with_an_unsafe_number_has_no_place(tmp_path: Path) -> None:
    """The guard is in the path itself, so no caller can forget it."""
    with pytest.raises(SourceError):
        filing_file(tmp_path, "sec", "..", "0000320193-26-000026", ".zip")
    with pytest.raises(SourceError):
        list_file(tmp_path, "sec", "full-index", "../../outside.gz")


def test_a_plain_body_is_kept_gzipped_and_read_back(tmp_path: Path) -> None:
    """A list the source serves as text is compressed here."""
    destination = tmp_path / "sec" / "lists" / "tickers.json.gz"

    save_packed(b'{"0": 1}', destination)

    assert gzip.decompress(destination.read_bytes()) == b'{"0": 1}'
    assert read_packed(destination) == b'{"0": 1}'


def test_the_same_body_always_gives_the_same_file(tmp_path: Path) -> None:
    """No timestamp goes into the file, so a second download changes nothing."""
    save_packed(b"the same", tmp_path / "one.gz")
    save_packed(b"the same", tmp_path / "two.gz")

    assert (tmp_path / "one.gz").read_bytes() == (tmp_path / "two.gz").read_bytes()


def test_a_body_that_is_gzip_already_is_kept_byte_for_byte(tmp_path: Path) -> None:
    """The SEC's index arrives compressed: the file is what the SEC served."""
    served = gzip.compress(b"an index", mtime=1_700_000_000)

    save_packed(served, tmp_path / "index.gz")

    assert (tmp_path / "index.gz").read_bytes() == served
    assert read_packed(tmp_path / "index.gz") == b"an index"


def test_a_body_is_unpacked_only_when_it_is_still_gzip() -> None:
    """The shared fetch has unpacked what was compressed for the journey only."""
    assert unpacked(gzip.compress(b"text")) == b"text"
    assert unpacked(b"text") == b"text"


def test_a_damaged_gzip_body_is_refused() -> None:
    """A cut-off download must not be read as an empty list."""
    cut_off = gzip.compress(b"a long enough text to be cut off in the middle")[:20]

    with pytest.raises(SourceError, match="not the gzip file it claims to be"):
        unpacked(cut_off)


def test_a_saved_file_that_cannot_be_read_names_itself(tmp_path: Path) -> None:
    """The message says which file to look at."""
    with pytest.raises(SourceError, match="missing.gz"):
        read_packed(tmp_path / "missing.gz")
    (tmp_path / "plain.gz").write_bytes(b"not gzip")
    with pytest.raises(SourceError, match="plain.gz"):
        read_packed(tmp_path / "plain.gz")


def test_the_filings_of_funds_have_their_own_folder(tmp_path: Path) -> None:
    """ADR 0045, ADR 0047: the third shape under a source, and the store is who knows it."""
    assert funds_folder(tmp_path, "sec") == tmp_path / "sec" / "funds"
    with pytest.raises(SourceError, match="cannot be used as a file or folder name"):
        funds_folder(tmp_path, "../elsewhere")


def test_the_bytes_are_kept_under_the_final_name(tmp_path: Path) -> None:
    """What was given is what is read back, byte for byte."""
    destination = tmp_path / "answer.json"

    save_whole(b'{"Code": "ALFA"}', destination)

    assert destination.read_bytes() == b'{"Code": "ALFA"}'


def test_the_folder_is_created_when_it_is_missing(tmp_path: Path) -> None:
    """A first download has no folder to write into yet."""
    destination = tmp_path / "sec" / "0000320193" / "report.xml"

    save_whole(b"payload", destination)

    assert destination.read_bytes() == b"payload"


def test_a_file_that_is_there_is_replaced(tmp_path: Path) -> None:
    """Whether an answer may replace a saved one is the caller's decision, made before."""
    destination = tmp_path / "answer.json"
    destination.write_bytes(b"old")

    save_whole(b"new", destination)

    assert destination.read_bytes() == b"new"


def test_no_temporary_file_stays_behind(tmp_path: Path) -> None:
    """The temporary name exists only while the bytes are written."""
    save_whole(b"payload", tmp_path / "answer.json")

    assert sorted(path.name for path in tmp_path.iterdir()) == ["answer.json"]


def test_a_file_that_cannot_be_written_is_reported_by_name(tmp_path: Path) -> None:
    """The message names the file."""
    blocker = tmp_path / "sec"
    blocker.write_text("a file where the folder should be", encoding="utf-8")

    with pytest.raises(SourceError, match=r"cannot save .*answer\.json"):
        save_whole(b"payload", blocker / "answer.json")


def test_a_failed_save_keeps_the_file_that_was_there(tmp_path: Path) -> None:
    """The final name is touched only by the rename, which did not happen."""
    destination = tmp_path / "answer.json"
    destination.write_bytes(b"old")
    # A folder under the temporary name makes the write fail before the rename.
    (tmp_path / "answer.json.part").mkdir()

    with pytest.raises(SourceError, match="cannot save"):
        save_whole(b"new", destination)

    assert destination.read_bytes() == b"old"
