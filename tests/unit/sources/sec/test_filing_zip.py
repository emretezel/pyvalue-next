"""Tests for ``pyvalue.sources.sec.package``: the zip of one filing.

Author: Emre Tezel
"""

import hashlib
import json
import zipfile
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import pytest

from pyvalue.sources import SourceError
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import (
    FORMAT,
    MANIFEST_NAME,
    Manifest,
    ManifestFile,
    Member,
    build_package,
    read_manifest,
    saved_packages,
)

_FILING = Filing(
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
  "format": 2,
  "source": "SEC",
  "filer": "0000001001",
  "filing": "0001001001-16-000001",
  "form": "10-K",
  "filed_on": "2016-02-01",
  "fetched_on": "2026-12-07",
  "folder": "https://www.sec.gov/Archives/edgar/data/1001/000100100116000001/",
  "tagged_statements": true,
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


def _build(members: Sequence[Member] = _MEMBERS, with_statements: bool = True) -> bytes:
    """Build the zip of the sample filing: by default a report with tagged statements."""
    return build_package(_FILING, _FETCHED, _LISTING, members, with_statements=with_statements)


def _saved(tmp_path: Path, body: bytes) -> Path:
    """Write a zip to a temporary file and return its path."""
    path = tmp_path / "filing.zip"
    path.write_bytes(body)
    return path


def test_the_zip_holds_the_description_the_listing_and_the_files_as_served(
    tmp_path: Path,
) -> None:
    """ADR 0045: everything saved for one filing is inside one ordinary zip."""
    path = _saved(tmp_path, _build())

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
    assert len(_build()) < len(_INSTANCE) // 5


def test_the_same_download_gives_the_same_zip_byte_for_byte() -> None:
    """Fixed order, fixed date: two builds on one machine do not differ."""
    one = _build()
    other = _build()

    assert one == other


def test_no_entry_carries_the_time_of_the_build(tmp_path: Path) -> None:
    """A real time would make two builds of one download differ."""
    path = _saved(tmp_path, _build())

    with zipfile.ZipFile(path) as archive:
        assert {entry.date_time for entry in archive.infolist()} == {(1980, 1, 1, 0, 0, 0)}
        assert {entry.create_system for entry in archive.infolist()} == {3}


def test_the_checksums_are_of_the_files_as_served(tmp_path: Path) -> None:
    """Never of the zip, whose bytes depend on the compression library."""
    path = _saved(tmp_path, _build())

    manifest = read_manifest(path)

    with zipfile.ZipFile(path) as archive:
        for each in manifest.files:
            body = archive.read(each.name)
            assert each.size == len(body)
            assert each.sha256 == hashlib.sha256(body).hexdigest()


def test_the_description_is_read_back_as_it_was_written(tmp_path: Path) -> None:
    """What the download knows about the filing."""
    path = _saved(tmp_path, _build())

    manifest = read_manifest(path)

    assert manifest == Manifest(
        filer="0000001001",
        filing="0001001001-16-000001",
        form="10-K",
        filed_on=date(2016, 2, 1),
        fetched_on=_FETCHED,
        folder="https://www.sec.gov/Archives/edgar/data/1001/000100100116000001/",
        with_statements=True,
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
    path = _saved(tmp_path, _build((), with_statements=False))

    manifest = read_manifest(path)

    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == ["manifest.json", "index.json"]
    assert manifest.tagged_files == 0
    assert manifest.count(Kind.INSTANCE) == 0
    assert manifest.documents == 0
    assert not manifest.with_statements


# The pages of a filing without tagged statements (ADR 0046): the SEC's page
# of the filing's documents, the report, an exhibit and a PDF.
_PAGES: tuple[Member, ...] = (
    Member(
        name="0001001001-16-000001-index-headers.html",
        kind=Kind.HEADER,
        body=b"<html><pre>&lt;TYPE&gt;40-F</pre></html>",
    ),
    Member(name="alph_40f.htm", kind=Kind.DOCUMENT, body=b"<html>The report</html>" * 200),
    Member(name="alph_ex99-1.htm", kind=Kind.DOCUMENT, body=b"<html>The statements</html>"),
    Member(name="annual-report.pdf", kind=Kind.DOCUMENT, body=b"%PDF-1.7 the same report"),
)


def test_the_pages_of_a_filing_without_tagged_statements_go_into_the_same_zip(
    tmp_path: Path,
) -> None:
    """ADR 0046: one filing stays one file, and each page has its checksum."""
    cover = (Member(name="alph_40f_htm.xml", kind=Kind.INSTANCE, body=b"<xbrl/>"), _MEMBERS[1])
    path = _saved(tmp_path, _build((*cover, *_PAGES), with_statements=False))

    manifest = read_manifest(path)

    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "alph_40f_htm.xml",
            "alph-20151231.xsd",
            "0001001001-16-000001-index-headers.html",
            "alph_40f.htm",
            "alph_ex99-1.htm",
            "annual-report.pdf",
        ]
        for each in manifest.files:
            assert each.sha256 == hashlib.sha256(archive.read(each.name)).hexdigest()
    assert [each.kind for each in manifest.files] == [
        Kind.LISTING,
        Kind.INSTANCE,
        Kind.SCHEMA,
        Kind.HEADER,
        Kind.DOCUMENT,
        Kind.DOCUMENT,
        Kind.DOCUMENT,
    ]
    assert not manifest.with_statements


def test_a_report_with_tagged_statements_can_hold_its_pages_too(tmp_path: Path) -> None:
    """ADR 0069: the description says the statements are tagged; the pages do not say otherwise."""
    path = _saved(tmp_path, _build((*_MEMBERS, *_PAGES), with_statements=True))

    manifest = read_manifest(path)

    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "alph-20151231.xml",
            "alph-20151231.xsd",
            "0001001001-16-000001-index-headers.html",
            "alph_40f.htm",
            "alph_ex99-1.htm",
            "annual-report.pdf",
        ]
        assert json.loads(archive.read(MANIFEST_NAME))["tagged_statements"] is True
        # A page is compressed like every other file of the zip.
        report = archive.getinfo("alph_40f.htm")
        assert report.compress_type == zipfile.ZIP_DEFLATED
        assert report.compress_size < report.file_size // 5
    assert manifest.with_statements
    assert (manifest.tagged_files, manifest.documents) == (2, 3)


def test_the_description_counts_tagged_files_and_pages_apart(tmp_path: Path) -> None:
    """Neither the listing nor the SEC's page of documents is one or the other."""
    path = _saved(tmp_path, _build((*_MEMBERS, *_PAGES)))

    manifest = read_manifest(path)

    assert manifest.tagged_files == 2
    assert manifest.documents == 3
    assert manifest.count(Kind.HEADER) == 1
    assert manifest.count(Kind.LISTING) == 1


def test_a_filing_without_tagged_data_holds_its_pages_alone(tmp_path: Path) -> None:
    """Most of the reports without tagged statements: no tagged file at all."""
    path = _saved(tmp_path, _build(_PAGES, with_statements=False))

    manifest = read_manifest(path)

    assert manifest.tagged_files == 0
    assert manifest.documents == 3
    assert not manifest.with_statements


def test_a_zip_with_pages_is_built_the_same_twice() -> None:
    """The pages go in the order they are given, like the tagged files."""
    members = (*_MEMBERS, *_PAGES)

    assert _build(members) == _build(members)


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
        pytest.param(_content(format=0), id="a layout that never was"),
        pytest.param(
            {key: value for key, value in _content().items() if key != "tagged_statements"},
            id="layout 2 that does not say whether statements are tagged",
        ),
        pytest.param(_content(tagged_statements="yes"), id="an answer that is not yes or no"),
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


def _file(name: str, kind: str) -> dict[str, object]:
    """Return what a description says of one file."""
    return {"name": name, "kind": kind, "bytes": 1, "sha256": "x"}


@pytest.mark.parametrize(
    ("kinds", "with_statements"),
    [
        pytest.param(("instance", "schema"), True, id="a data file and no page"),
        pytest.param(("instance", "schema", "header", "document"), False, id="a cover page"),
        pytest.param(("schema",), False, id="no data file"),
        pytest.param(("header", "document"), False, id="pages alone"),
        pytest.param((), False, id="the listing alone"),
    ],
)
def test_a_zip_of_the_first_layout_is_read_by_the_rule_it_was_written_under(
    tmp_path: Path, kinds: tuple[str, ...], with_statements: bool
) -> None:
    """ADR 0046: pages were kept only without tagged statements, so the files say it.

    Every zip saved before ADR 0069 is of this layout, and stays valid.
    """
    content = _content(
        format=1,
        files=[_file("index.json", "listing"), *(_file(f"file.{kind}", kind) for kind in kinds)],
    )
    del content["tagged_statements"]

    manifest = read_manifest(_zip_with(tmp_path, content))

    assert manifest.with_statements is with_statements
    assert manifest.filing == "0001001001-16-000001"


def test_what_a_zip_of_the_first_layout_claims_about_statements_is_not_read(
    tmp_path: Path,
) -> None:
    """The first layout has no such key; only the files of such a zip are believed."""
    content = _content(format=1, tagged_statements=False)

    assert read_manifest(_zip_with(tmp_path, content)).with_statements


def test_a_file_that_is_no_zip_is_refused(tmp_path: Path) -> None:
    """Nor one that is missing."""
    with pytest.raises(SourceError, match="cannot read the saved filing"):
        read_manifest(_saved(tmp_path, b"not a zip"))
    with pytest.raises(SourceError, match="cannot read the saved filing"):
        read_manifest(tmp_path / "absent.zip")


def test_the_zips_saved_under_a_number_are_listed_in_the_order_of_their_names(
    tmp_path: Path,
) -> None:
    """What is on disk, asked of no list: the proof of concept reads a company by its number."""
    folder = tmp_path / "sec" / "filings" / "0000001001"
    folder.mkdir(parents=True)
    for name in ("0001001001-26-000002.zip", "0001001001-26-000001.zip", "notes.txt"):
        (folder / name).write_bytes(b"")

    assert saved_packages(tmp_path, "0000001001") == (
        folder / "0001001001-26-000001.zip",
        folder / "0001001001-26-000002.zip",
    )


def test_a_number_nothing_is_saved_under_has_no_zips(tmp_path: Path) -> None:
    """No folder is no error: the caller says what to do."""
    assert saved_packages(tmp_path, "0000009999") == ()
