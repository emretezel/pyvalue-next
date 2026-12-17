"""Where a downloaded file is kept, and how (ADR 0045).

Everything pyvalue downloads lives under one folder, ``data/sources``, and
this module is the one place that knows its shape:

    sources/<who served it>/lists/<the source's name for the list>
    sources/<who served it>/filings/<the filer>/<the filing><suffix>
    sources/<who served it>/funds/<a fund's holdings filing>

The names below the source's folder are the source's own: its identifier for
a company, its number for a filing. No id of the database appears in a path,
because those change on every rebuild while the source's numbers do not
(ADR 0041).

A list or a filing is kept compressed: as the source served it where that is
already compressed, gzipped where it is not. A fund's holdings filing is
kept as served.

Every file is kept whole or not at all. A source does not keep a document
for ever, so a saved answer may be the only copy there is, and the
downloaded files are what every table is built from (ADR 0041). A run that
is interrupted while it writes must therefore never leave half a file under
a name that later code trusts: ``save_whole`` writes under a temporary name
and gives the file its final name in one step.

Author: Emre Tezel
"""

import contextlib
import gzip
import re
import zlib
from pathlib import Path

from pyvalue.sources.errors import SourceError

# Relative on purpose, like the database path: both folders belong to the
# folder pyvalue is run from, under `data/`, which is never committed. They
# are the two halves of `data/`: what was downloaded, and what a run writes
# for a person to read.
DEFAULT_SOURCES_DIR: Path = Path("data") / "sources"
DEFAULT_REPORTS_DIR: Path = Path("data") / "reports" / "sources"

# The two bytes every gzip file starts with.
_GZIP_MAGIC: bytes = b"\x1f\x8b"

# What one part of a path may be made of. A name that comes out of a
# downloaded file must never choose a folder: no separator, no "..".
_SAFE_PART: re.Pattern[str] = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def safe_part(text: str) -> str:
    """Return a name that is safe as one part of a path, or refuse it.

    Raises:
        SourceError: If the name could leave its folder or is empty.
    """
    if _SAFE_PART.fullmatch(text) is None:
        raise SourceError(f"'{text}' cannot be used as a file or folder name")
    return text


def list_file(sources_dir: Path, source: str, *name: str) -> Path:
    """Return where one of a source's own lists is kept.

    Args:
        sources_dir: The folder of everything downloaded.
        source: The folder of the source, such as ``sec``.
        name: The list's name under the source's ``lists`` folder, as one or
            more parts.

    Raises:
        SourceError: If a part is not safe as a file or folder name.
    """
    return sources_dir.joinpath(safe_part(source), "lists", *(safe_part(each) for each in name))


def filer_folder(sources_dir: Path, source: str, filer: str) -> Path:
    """Return where the filings of one filer are kept.

    Args:
        sources_dir: The folder of everything downloaded.
        source: The folder of the source, such as ``sec``.
        filer: The source's identifier for the company.

    Raises:
        SourceError: If a part is not safe as a folder name.
    """
    return sources_dir / safe_part(source) / "filings" / safe_part(filer)


def filing_file(sources_dir: Path, source: str, filer: str, filing: str, suffix: str) -> Path:
    """Return where one filing of one filer is kept.

    Args:
        sources_dir: The folder of everything downloaded.
        source: The folder of the source, such as ``sec``.
        filer: The source's identifier for the company.
        filing: The source's number for the filing.
        suffix: The file's ending, such as ``.zip``.

    Raises:
        SourceError: If a part is not safe as a file or folder name.
    """
    return filer_folder(sources_dir, source, filer) / safe_part(filing + suffix)


def funds_folder(sources_dir: Path, source: str) -> Path:
    """Return where the holdings filings of funds are kept.

    Args:
        sources_dir: The folder of everything downloaded.
        source: The folder of the source, such as ``sec``.

    Raises:
        SourceError: If the source's name is not safe as a folder name.
    """
    return sources_dir / safe_part(source) / "funds"


def unpacked(body: bytes) -> bytes:
    """Return a downloaded body as plain bytes, whether or not it came gzipped.

    A source serves some lists as gzip files, and the shared fetch has
    already unpacked a body that was only compressed for the journey. So a
    body is unpacked here exactly when it still is a gzip file.

    Raises:
        SourceError: If the body starts like a gzip file and is not one.
    """
    if not body.startswith(_GZIP_MAGIC):
        return body
    try:
        return gzip.decompress(body)
    except (OSError, EOFError, zlib.error) as failure:
        raise SourceError(
            f"a downloaded file is not the gzip file it claims to be: {failure}"
        ) from failure


def save_whole(body: bytes, destination: Path) -> None:
    """Keep bytes under their final name, replacing what was there.

    The bytes are written under a temporary name beside the destination and
    renamed, so a file with the final name is always whole, even if the run
    is interrupted. The temporary name is made from the destination's, so two
    callers that write different files never share one.

    Args:
        body: What to keep.
        destination: The final name. Its folder is created when missing.

    Raises:
        SourceError: If the file cannot be written.
    """
    partial = destination.with_name(destination.name + ".part")
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        partial.write_bytes(body)
        partial.replace(destination)
    except OSError as failure:
        raise SourceError(f"cannot save {destination}: {failure}") from failure
    finally:
        # The temporary file must not stay, whatever happened. If it cannot be
        # removed either, the error already on its way is the one to report.
        with contextlib.suppress(OSError):
            partial.unlink(missing_ok=True)


def save_packed(body: bytes, destination: Path) -> None:
    """Keep a downloaded body compressed, under its final name.

    A body that is a gzip file already is kept byte for byte, so the file is
    what the source served. Anything else is gzipped, without a timestamp, so
    the same body always gives the same file.

    Raises:
        SourceError: If the file cannot be written.
    """
    packed = body if body.startswith(_GZIP_MAGIC) else gzip.compress(body, mtime=0)
    save_whole(packed, destination)


def read_packed(path: Path) -> bytes:
    """Return the plain bytes of a file that ``save_packed`` kept.

    Raises:
        SourceError: If the file cannot be read or is not a gzip file.
    """
    try:
        return gzip.decompress(path.read_bytes())
    except (OSError, EOFError, zlib.error) as failure:
        raise SourceError(f"cannot read {path}: {failure}") from failure
