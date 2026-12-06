"""Where a downloaded file is kept, and how (ADR 0045).

Everything pyvalue downloads lives under one folder, ``data/sources``, and
this module is the one place that knows its shape:

    sources/<who served it>/lists/<the source's name for the list>
    sources/<who served it>/filings/<the filer>/<the filing><suffix>

The names below the source's folder are the source's own: its identifier for
a company, its number for a filing. No id of the database appears in a path,
because those change on every rebuild while the source's numbers do not
(ADR 0041).

A file is kept compressed: as the source served it where that is already
compressed, gzipped where it is not. And it is kept whole or not at all,
through ``pyvalue.saved_file``.

Author: Emre Tezel
"""

import gzip
import re
import zlib
from pathlib import Path

from pyvalue.saved_file import save_whole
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
    return (
        sources_dir / safe_part(source) / "filings" / safe_part(filer) / safe_part(filing + suffix)
    )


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


def save_packed(body: bytes, destination: Path) -> None:
    """Keep a downloaded body compressed, under its final name.

    A body that is a gzip file already is kept byte for byte, so the file is
    what the source served. Anything else is gzipped, without a timestamp, so
    the same body always gives the same file.

    Raises:
        SourceError: If the file cannot be written.
    """
    packed = body if body.startswith(_GZIP_MAGIC) else gzip.compress(body, mtime=0)
    save_whole(packed, destination, SourceError)


def read_packed(path: Path) -> bytes:
    """Return the plain bytes of a file that ``save_packed`` kept.

    Raises:
        SourceError: If the file cannot be read or is not a gzip file.
    """
    try:
        return gzip.decompress(path.read_bytes())
    except (OSError, EOFError, zlib.error) as failure:
        raise SourceError(f"cannot read {path}: {failure}") from failure
