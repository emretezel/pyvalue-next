"""The zip that holds everything saved for one filing (ADR 0045, ADR 0046, ADR 0069, ADR 0088).

One filing is one file: an ordinary zip named by the SEC's number for the
filing, in the folder of the SEC's number for the company. Inside are a short
description of the download (``manifest.json``), the SEC's own listing of the
filing's folder (``index.json``), and the tagged files under the SEC's names.
A filing without tagged statements also holds the pages the company filed,
and the SEC's page that says which of them is what. So does every report the
download was told to keep the pages of (ADR 0069): today each one of a US
company (ADR 0088). Pages may join a zip on a later day than its tagged files.

The description is inside the zip, not beside it, so the two are whole or
absent together. A filing without tagged data still gets its zip: the gap is
then on record, and a later run does not ask again.

The description also says whether a data file of the zip tags statements.
Since ADR 0069 the files alone no longer tell: a zip with pages can be a
report whose statements are tagged.

Author: Emre Tezel
"""

import hashlib
import io
import json
import zipfile
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pyvalue.sources.errors import SavedFileChangedError, SourceError
from pyvalue.sources.sec.folder import LISTING_NAME, TAGGED_KINDS, Kind, folder_address
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.source import SOURCE_CODE, SOURCE_FOLDER
from pyvalue.sources.store import filer_folder, filing_file

# The name of the description inside a zip.
MANIFEST_NAME: str = "manifest.json"

# The number of the layout a zip is written in. A reader refuses a number it
# does not know, so a later layout can be told from this one.
FORMAT: int = 2

# The layout before ADR 0069, which every zip saved before 2026-12-18 has.
# Its description does not say whether statements are tagged: the files say
# it, because pages were then kept only for a filing without tagged
# statements (ADR 0046).
_FORMAT_TOLD_BY_ITS_FILES: int = 1

# The key under which a description of layout 2 says whether a data file of
# the zip tags statements.
_TAGGED_STATEMENTS: str = "tagged_statements"

# The date every file inside a zip carries: the earliest a zip can state. A
# real one would make two builds of the same download differ.
_FIXED_DATE: tuple[int, int, int, int, int, int] = (1980, 1, 1, 0, 0, 0)

# Deflate at its densest. It is what every program that opens a zip can read.
_COMPRESSION_LEVEL: int = 9


@dataclass(frozen=True, slots=True)
class Member:
    """One file to put into a zip.

    Attributes:
        name: Its name at the SEC.
        kind: What it is.
        body: Its bytes as the SEC served them.
    """

    name: str
    kind: Kind
    body: bytes


@dataclass(frozen=True, slots=True)
class ManifestFile:
    """What a description says of one file in its zip.

    Attributes:
        name: The file's name at the SEC.
        kind: What it is.
        size: How many bytes it has, as served.
        sha256: The SHA-256 checksum of those bytes.
    """

    name: str
    kind: Kind
    size: int
    sha256: str


@dataclass(frozen=True, slots=True)
class Manifest:
    """What the download knows about one saved filing.

    Attributes:
        filer: The SEC's number for the company, ten digits.
        filing: The SEC's number for the filing, with its dashes.
        form: The form of the report.
        filed_on: The day it was filed.
        fetched_on: The day its tagged files were downloaded. Pages that were
            added later do not change it: the database records this day of
            the report, and nothing reads the day of a page (ADR 0088).
        folder: The address of the filing's folder at the SEC.
        with_statements: Whether a data file of the zip tags at least one
            fact of a statement, as the download found when it read the
            data file. False for a cover page only, and for a zip without a
            data file: the statements of such a filing are in its pages.
        files: The files in the zip beside the description itself.
    """

    filer: str
    filing: str
    form: str
    filed_on: date
    fetched_on: date
    folder: str
    with_statements: bool
    files: tuple[ManifestFile, ...]

    def count(self, kind: Kind) -> int:
        """Return how many files of one kind the zip holds."""
        return sum(1 for each in self.files if each.kind is kind)

    @property
    def tagged_files(self) -> int:
        """How many files of tagged data the zip holds."""
        return sum(1 for each in self.files if each.kind in TAGGED_KINDS)

    @property
    def documents(self) -> int:
        """How many pages of the company the zip holds.

        Pages are kept for a filing without tagged statements (ADR 0046),
        and for every report the download was told to keep them of
        (ADR 0069, ADR 0088). So their number does not say whether
        statements are tagged: ``with_statements`` does.
        """
        return self.count(Kind.DOCUMENT)

    @property
    def has_pages(self) -> bool:
        """Whether the filing was saved with its pages.

        The SEC's page of a filing's documents counts too. A folder may hold
        that page and nothing the company filed as a page, and such a zip has
        all the pages there are.
        """
        return any(each.kind in (Kind.HEADER, Kind.DOCUMENT) for each in self.files)


def package_file(sources_dir: Path, filing: Filing) -> Path:
    """Return where the zip of one filing is kept."""
    return filing_file(sources_dir, SOURCE_FOLDER, filing.cik, filing.accession, ".zip")


def saved_packages(sources_dir: Path, cik: str) -> tuple[Path, ...]:
    """Return the zips saved under one of the SEC's company numbers, in the order of their names.

    What is on disk, asked of no list and no database: the proof of concept
    of ADR 0068 reads a few companies by their number. A number nothing is
    saved under gives none.

    Args:
        sources_dir: The folder of everything downloaded.
        cik: The SEC's number of the company, ten digits.
    """
    folder = filer_folder(sources_dir, SOURCE_FOLDER, cik)
    return tuple(sorted(folder.glob("*.zip"))) if folder.is_dir() else ()


def _manifest_text(manifest: Manifest) -> bytes:
    """Write a description as the JSON that goes into the zip."""
    content = {
        "format": FORMAT,
        "source": SOURCE_CODE,
        "filer": manifest.filer,
        "filing": manifest.filing,
        "form": manifest.form,
        "filed_on": manifest.filed_on.isoformat(),
        "fetched_on": manifest.fetched_on.isoformat(),
        "folder": manifest.folder,
        _TAGGED_STATEMENTS: manifest.with_statements,
        "files": [
            {"name": each.name, "kind": each.kind.value, "bytes": each.size, "sha256": each.sha256}
            for each in manifest.files
        ],
    }
    return (json.dumps(content, indent=2) + "\n").encode("utf-8")


def build_package(
    filing: Filing,
    fetched_on: date,
    listing: bytes,
    members: Sequence[Member],
    *,
    with_statements: bool,
) -> bytes:
    """Build the zip of one filing.

    The same filing, day and files always give the same bytes on one machine:
    the files go in a fixed order and carry a fixed date. The checksums in
    the description are of each file's own bytes, never of the zip, whose
    bytes depend on the version of the compression library.

    Args:
        filing: The filing, as the index names it.
        fetched_on: The day the tagged files were downloaded.
        listing: The SEC's listing of the filing's folder, as served.
        members: The tagged files, and the pages where they are kept, in
            the order they are to be kept.
        with_statements: Whether a data file among them tags a fact of a
            statement. The caller has read the data file to decide about
            the pages, and says here what it found.

    Returns:
        The bytes of the zip.
    """
    everything = (Member(name=LISTING_NAME, kind=Kind.LISTING, body=listing), *members)
    manifest = Manifest(
        filer=filing.cik,
        filing=filing.accession,
        form=filing.form,
        filed_on=filing.filed_on,
        fetched_on=fetched_on,
        folder=folder_address(filing.cik, filing.accession),
        with_statements=with_statements,
        files=tuple(
            ManifestFile(
                name=each.name,
                kind=each.kind,
                size=len(each.body),
                sha256=hashlib.sha256(each.body).hexdigest(),
            )
            for each in everything
        ),
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, body in (
            (MANIFEST_NAME, _manifest_text(manifest)),
            *((m.name, m.body) for m in everything),
        ):
            entry = zipfile.ZipInfo(name, date_time=_FIXED_DATE)
            entry.compress_type = zipfile.ZIP_DEFLATED
            # Stated outright, because the defaults differ from one operating
            # system to the next: made on Unix, an ordinary readable file.
            entry.create_system = 3
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, body, compresslevel=_COMPRESSION_LEVEL)
    return buffer.getvalue()


def read_checked(path: Path, archive: zipfile.ZipFile, saved: ManifestFile) -> bytes:
    """Read one file out of a saved zip, and check it against the checksum the download wrote.

    Every reader of a saved file goes through here, the reader of the tagged
    files and the reader of the pages alike, so that a file changed on disk
    is told the same way wherever it is met (ADR 0041, ADR 0069).

    Args:
        path: The zip, for the message.
        archive: The zip, opened.
        saved: What the zip's description says of the file.

    Raises:
        SavedFileChangedError: If the file is not the one the download saved.
        KeyError: If the zip does not hold the file.
    """
    body = archive.read(saved.name)
    if hashlib.sha256(body).hexdigest() != saved.sha256:
        raise SavedFileChangedError(
            f"{path}: {saved.name} is not the file the download saved; delete the zip and "
            "run `pyvalue sources download` to fetch it again"
        )
    return body


def read_members(path: Path, manifest: Manifest) -> tuple[Member, ...]:
    """Read every file out of a saved zip, each checked against its checksum.

    What adds pages to a zip needs all of them, because a zip is written
    whole (ADR 0088). A reader of facts or of one page has its own, smaller
    way in.

    Args:
        path: The zip of one filing.
        manifest: The zip's description, as ``read_manifest`` returns it.

    Returns:
        The files in the order the description lists them, the SEC's listing
        of the folder first.

    Raises:
        SavedFileChangedError: If a file is not the one the download saved.
        SourceError: If the zip or one of its files cannot be read.
    """
    try:
        with zipfile.ZipFile(path) as archive:
            return tuple(
                Member(name=each.name, kind=each.kind, body=read_checked(path, archive, each))
                for each in manifest.files
            )
    except (OSError, KeyError, zipfile.BadZipFile, zlib.error) as failure:
        raise SourceError(f"cannot read the saved filing {path}: {failure}") from failure


def _text(content: dict[str, object], key: str, where: str) -> str:
    """Return one text value of a description, or refuse the description."""
    value = content.get(key)
    if not isinstance(value, str) or not value:
        raise SourceError(f"{where}: the description has no '{key}'")
    return value


def read_manifest(path: Path) -> Manifest:
    """Read the description out of a saved zip.

    Args:
        path: The zip of one filing.

    A zip of the layout before ADR 0069 is read by the rule it was written
    under: it has tagged statements when it holds a data file and no page.

    Raises:
        SourceError: If the file cannot be read, is not a zip, has no
            description, or the description is not of a layout this code
            knows.
    """
    try:
        with zipfile.ZipFile(path) as archive:
            raw = archive.read(MANIFEST_NAME)
    except (OSError, KeyError, zipfile.BadZipFile) as failure:
        raise SourceError(f"cannot read the saved filing {path}: {failure}") from failure
    try:
        content = json.loads(raw)
    except ValueError as failure:
        raise SourceError(f"{path}: the description is not JSON: {failure}") from failure
    layout = content.get("format") if isinstance(content, dict) else None
    if layout not in (FORMAT, _FORMAT_TOLD_BY_ITS_FILES):
        raise SourceError(
            f"{path}: the description is not of layout {_FORMAT_TOLD_BY_ITS_FILES} or {FORMAT}"
        )
    where = str(path)
    listed = content.get("files")
    if not isinstance(listed, list):
        raise SourceError(f"{where}: the description lists no files")
    files: list[ManifestFile] = []
    try:
        for each in listed:
            if not isinstance(each, dict):
                raise SourceError(f"{where}: the description lists something that is no file")
            size = each.get("bytes")
            if not isinstance(size, int):
                raise SourceError(f"{where}: the description gives a file no size")
            files.append(
                ManifestFile(
                    name=_text(each, "name", where),
                    kind=Kind(_text(each, "kind", where)),
                    size=size,
                    sha256=_text(each, "sha256", where),
                )
            )
        if layout == FORMAT:
            with_statements = content.get(_TAGGED_STATEMENTS)
            if not isinstance(with_statements, bool):
                raise SourceError(
                    f"{where}: the description does not say whether statements are tagged"
                )
        else:
            # Written while pages were kept only for a filing without tagged
            # statements (ADR 0046): a data file and no page say it.
            kinds = {each.kind for each in files}
            with_statements = Kind.INSTANCE in kinds and Kind.DOCUMENT not in kinds
        return Manifest(
            filer=_text(content, "filer", where),
            filing=_text(content, "filing", where),
            form=_text(content, "form", where),
            filed_on=date.fromisoformat(_text(content, "filed_on", where)),
            fetched_on=date.fromisoformat(_text(content, "fetched_on", where)),
            folder=_text(content, "folder", where),
            with_statements=with_statements,
            files=tuple(files),
        )
    except ValueError as failure:
        # A kind this code does not know, or a day that is not a date.
        raise SourceError(f"{where}: the description cannot be read: {failure}") from failure
