"""Tests for ``pyvalue.sources.sec.package``: the zip of one filing.

Author: Emre Tezel
"""

import hashlib
import json
import zipfile
from datetime import date
from pathlib import Path

import pytest

from pyvalue.sources import SourceError
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import YearlyFiling
from pyvalue.sources.sec.package import (
    FORMAT,
    MANIFEST_NAME,
    Manifest,
    ManifestFile,
    Member,
    build_package,
    read_manifest,
)

_FILING = YearlyFiling(
    cik="0000001001",
    company="ALPHA CORP",
    form="10-K",
    filed_on=date(2016, 2, 1),
    accession="0001001001-16-000001",
)
_FETCHED: date = date(2026, 12, 7)
_LISTING: bytes = b'{"directory": {"item": []}}'
_INSTANCE: bytes = b"<xbrl>" + b"<fact>1</fact>" * 500 + b"</xbrl>"
_SCHEMA: bytes = b"<schema/>"
_MEMBERS: tuple[Member, ...] = (
    Member(name="alph-20151231.xml", kind=Kind.INSTANCE, body=_INSTANCE),
    Member(name="alph-20151231.xsd", kind=Kind.SCHEMA, body=_SCHEMA),
)

# What the description of the sample says, word for word. A change here is a
# change of the layout, and needs a new format number.
_MANIFEST: str = f"""{{
  "format": 1,
  "source": "SEC",
  "filer": "0000001001",
  "filing": "0001001001-16-000001",
  "form": "10-K",
  "filed_on": "2016-02-01",
  "fetched_on": "2026-12-07",
  "folder": "https://www.sec.gov/Archives/edgar/data/1001/000100100116000001/",
  "files": [
    {{
      "name": "index.json",
      "kind": "listing",
      "bytes": {len(_LISTING)},
      "sha256": "{hashlib.sha256(_LISTING).hexdigest()}"
    }},
    {{
      "name": "alph-20151231.xml",
      "kind": "instance",
      "bytes": {len(_INSTANCE)},
      "sha256": "{hashlib.sha256(_INSTANCE).hexdigest()}"
    }},
    {{
      "name": "alph-20151231.xsd",
      "kind": "schema",
      "bytes": {len(_SCHEMA)},
      "sha256": "{hashlib.sha256(_SCHEMA).hexdigest()}"
    }}
  ]
}}
"""


def _saved(tmp_path: Path, body: bytes) -> Path:
    """Write a zip to a temporary file and return its path."""
    path = tmp_path / "filing.zip"
    path.write_bytes(body)
    return path


def test_the_zip_holds_the_description_the_listing_and_the_files_as_served(
    tmp_path: Path,
) -> None:
    """ADR 0045: everything saved for one filing is inside one ordinary zip."""
    path = _saved(tmp_path, build_package(_FILING, _FETCHED, _LISTING, _MEMBERS))

    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "alph-20151231.xml",
            "alph-20151231.xsd",
        ]
        assert archive.read("index.json") == _LISTING
        assert archive.read("alph-20151231.xml") == _INSTANCE
        assert archive.read("alph-20151231.xsd") == _SCHEMA
        assert archive.read(MANIFEST_NAME).decode("utf-8") == _MANIFEST
        # Every program that opens a zip can read deflate.
        assert {entry.compress_type for entry in archive.infolist()} == {zipfile.ZIP_DEFLATED}


def test_the_zip_is_much_smaller_than_what_it_holds() -> None:
    """The author asked for compressed payloads."""
    assert len(build_package(_FILING, _FETCHED, _LISTING, _MEMBERS)) < len(_INSTANCE) // 5


def test_the_same_download_gives_the_same_zip_byte_for_byte() -> None:
    """Fixed order, fixed date: two builds on one machine do not differ."""
    one = build_package(_FILING, _FETCHED, _LISTING, _MEMBERS)
    other = build_package(_FILING, _FETCHED, _LISTING, _MEMBERS)

    assert one == other


def test_no_entry_carries_the_time_of_the_build(tmp_path: Path) -> None:
    """A real time would make two builds of one download differ."""
    path = _saved(tmp_path, build_package(_FILING, _FETCHED, _LISTING, _MEMBERS))

    with zipfile.ZipFile(path) as archive:
        assert {entry.date_time for entry in archive.infolist()} == {(1980, 1, 1, 0, 0, 0)}
        assert {entry.create_system for entry in archive.infolist()} == {3}


def test_the_checksums_are_of_the_files_as_served(tmp_path: Path) -> None:
    """Never of the zip, whose bytes depend on the compression library."""
    path = _saved(tmp_path, build_package(_FILING, _FETCHED, _LISTING, _MEMBERS))

    manifest = read_manifest(path)

    with zipfile.ZipFile(path) as archive:
        for each in manifest.files:
            body = archive.read(each.name)
            assert each.size == len(body)
            assert each.sha256 == hashlib.sha256(body).hexdigest()


def test_the_description_is_read_back_as_it_was_written(tmp_path: Path) -> None:
    """What the download knows about the filing."""
    path = _saved(tmp_path, build_package(_FILING, _FETCHED, _LISTING, _MEMBERS))

    manifest = read_manifest(path)

    assert manifest == Manifest(
        filer="0000001001",
        filing="0001001001-16-000001",
        form="10-K",
        filed_on=date(2016, 2, 1),
        fetched_on=_FETCHED,
        folder="https://www.sec.gov/Archives/edgar/data/1001/000100100116000001/",
        files=(
            ManifestFile(
                "index.json", Kind.LISTING, len(_LISTING), hashlib.sha256(_LISTING).hexdigest()
            ),
            ManifestFile(
                "alph-20151231.xml",
                Kind.INSTANCE,
                len(_INSTANCE),
                hashlib.sha256(_INSTANCE).hexdigest(),
            ),
            ManifestFile(
                "alph-20151231.xsd", Kind.SCHEMA, len(_SCHEMA), hashlib.sha256(_SCHEMA).hexdigest()
            ),
        ),
    )
    assert manifest.count(Kind.INSTANCE) == 1
    assert manifest.tagged_files == 2


def test_a_filing_without_tagged_data_still_gets_its_zip(tmp_path: Path) -> None:
    """ADR 0045: the description and the listing only, so the gap is on record."""
    path = _saved(tmp_path, build_package(_FILING, _FETCHED, _LISTING, ()))

    manifest = read_manifest(path)

    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == ["manifest.json", "index.json"]
    assert manifest.tagged_files == 0
    assert manifest.count(Kind.INSTANCE) == 0


def _zip_with(tmp_path: Path, manifest: object | None) -> Path:
    """Write a zip whose description is the given content, or that has none."""
    path = tmp_path / "filing.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("index.json", "{}")
        if manifest is not None:
            text = manifest if isinstance(manifest, str) else json.dumps(manifest)
            archive.writestr(MANIFEST_NAME, text)
    return path


def _content(**changes: object) -> dict[str, object]:
    """Return the content of a valid description, with some values changed."""
    content: dict[str, object] = json.loads(_MANIFEST)
    content.update(changes)
    return content


@pytest.mark.parametrize(
    "manifest",
    [
        pytest.param(None, id="no description"),
        pytest.param("not json", id="not JSON"),
        pytest.param([1, 2], id="not an object"),
        pytest.param(_content(format=FORMAT + 1), id="a later layout"),
        pytest.param(_content(files="none"), id="files is no list"),
        pytest.param(_content(files=["text"]), id="a file that is no object"),
        pytest.param(
            _content(files=[{"name": "a", "kind": "instance", "sha256": "x"}]), id="no size"
        ),
        pytest.param(
            _content(files=[{"name": "a", "kind": "picture", "bytes": 1, "sha256": "x"}]),
            id="an unknown kind",
        ),
        pytest.param(_content(filed_on="yesterday"), id="a day that is no date"),
        pytest.param(_content(filer=""), id="an empty value"),
        pytest.param(_content(form=7), id="a value that is no text"),
    ],
)
def test_a_zip_whose_description_cannot_be_read_is_refused(
    tmp_path: Path, manifest: object | None
) -> None:
    """The message names the file."""
    path = _zip_with(tmp_path, manifest)

    with pytest.raises(SourceError, match="filing.zip"):
        read_manifest(path)


def test_a_file_that_is_no_zip_is_refused(tmp_path: Path) -> None:
    """Nor one that is missing."""
    with pytest.raises(SourceError, match="cannot read the saved filing"):
        read_manifest(_saved(tmp_path, b"not a zip"))
    with pytest.raises(SourceError, match="cannot read the saved filing"):
        read_manifest(tmp_path / "absent.zip")
