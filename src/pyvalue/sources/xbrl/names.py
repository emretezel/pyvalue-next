"""The names of XBRL's vocabularies, written one way whatever a file declares (ADR 0055).

A tagged file declares its own short prefix for each vocabulary it uses, and
the address behind it changes every year: `http://fasb.org/us-gaap/2016-01-31`,
then `http://fasb.org/us-gaap/2025`. pyvalue names a standard vocabulary by
that address, so a tag reads `us-gaap:Revenues` in every file of every year,
and the mapping file needs one row for it, not one per prefix.

A company's own vocabulary keeps the prefix the file gives it. Its tags mean
something only inside that company, and the mapping file matches them by
their name and the company, so a company that changes its prefix (Meta's went
from `fb` to `meta`) needs no new row.

Author: Emre Tezel
"""

import re
from collections.abc import Iterable, Mapping
from urllib.parse import urlsplit

# The hosts of the standard setters: the FASB for US accounting rules and
# their extensions, the SEC for the cover page, the IFRS Foundation for
# international standards, XBRL International for XBRL itself.
_STANDARD_HOSTS: frozenset[str] = frozenset(
    {
        "fasb.org",
        "xbrl.fasb.org",
        "xbrl.sec.gov",
        "xbrl.ifrs.org",
        "xbrl.us",
        "www.xbrl.org",
        "xbrl.org",
    }
)

# A part of an address that is a version and not a name: `2025`, `2016-01-31`.
_VERSION: re.Pattern[str] = re.compile(r"[0-9][0-9-]*")

# The prefix of a company's own tag when the file declares none for it.
OWN: str = "own"


def vocabulary(namespace: str) -> str | None:
    """Return the name of a standard vocabulary, or None for a company's own.

    The name is the last part of the address that is not a version:
    `http://fasb.org/us-gaap/2025` is `us-gaap`, and
    `https://xbrl.ifrs.org/taxonomy/2025-03-27/ifrs-full` is `ifrs-full`.
    These are the prefixes the standard setters themselves use.
    """
    parts = urlsplit(namespace)
    if parts.hostname not in _STANDARD_HOSTS:
        return None
    names = [part for part in parts.path.split("/") if part and not _VERSION.fullmatch(part)]
    return names[-1] if names else None


def qualified(namespace: str, name: str, prefixes: Mapping[str, str]) -> str:
    """Write a tag as pyvalue does: its vocabulary, a colon and its name.

    Args:
        namespace: The address of the tag's vocabulary.
        name: The tag's name within it.
        prefixes: The prefix the file declares for each address, used for a
            company's own vocabulary only.
    """
    standard = vocabulary(namespace)
    prefix = standard if standard is not None else (prefixes.get(namespace) or OWN)
    return f"{prefix}:{name}"


def breakdown_text(members: Iterable[tuple[str, str]]) -> str | None:
    """Write a breakdown as pyvalue does: `axis=member`, joined by `|` in the order of their names.

    A figure can be stated for a part of the company: a business, a product,
    a class of share. Every reader of a tagged file writes that part the same
    way, so that a figure of a data file and the same figure tagged inside a
    web page name one breakdown (ADR 0051, ADR 0070).

    Args:
        members: Each axis with its member, both already written as pyvalue
            writes a name.

    Returns:
        The breakdown; None for no member, which is the company as a whole.
    """
    return "|".join(sorted(f"{axis}={member}" for axis, member in members)) or None
