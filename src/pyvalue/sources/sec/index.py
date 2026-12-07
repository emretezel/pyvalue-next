"""The SEC's quarterly index: every filing made in one quarter (ADR 0045, ADR 0054).

The index is how pyvalue learns which reports a company has filed. One file
lists every filing of every kind made in three months: the company's number
and name, the form, the day filed, and where the filing is kept. The rows of
the yearly and the quarterly reports are picked out here; nothing else is read
from it.

A row gives the day a report was filed, not the fiscal year it is for. So what
is collected is cut by the day filed.

Author: Emre Tezel
"""

import re
from dataclasses import dataclass
from datetime import date

from pyvalue.sources.errors import SourceError
from pyvalue.sources.sec.source import ARCHIVES

# The first year whose reports are collected (ADR 0040, ADR 0045, ADR 0054).
FIRST_YEAR: int = 2016

# The month names the index writes its dates with. A fixed list, so that
# reading a date does not depend on the language the machine is set to.
_MONTHS: tuple[str, ...] = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

# The line of the header that says how far the index reaches.
_LAST_DATA: re.Pattern[bytes] = re.compile(
    rb"^Last Data Received:[ \t]+([A-Za-z]+) (\d{1,2}), (\d{4})[ \t\r]*$", re.MULTILINE
)

# The line that names the columns. A file without it is not an index.
_COLUMNS: bytes = b"CIK|Company Name|Form Type|Date Filed|Filename"

# How far into the file the header is looked for.
_HEADER_BYTES: int = 4096

# One row of a yearly or a quarterly report. The form is named exactly, so a
# notice of a late filing ("NT 10-K", "NT 10-Q") never counts; the company's
# name may hold a bar of its own; and the filing's number has to have its
# shape before it is ever used as a file name.
_ROW: re.Pattern[str] = re.compile(
    r"(\d{1,10})\|(.*)\|(10-K|10-KT|20-F|40-F|10-Q)(/A)?\|(\d{4}-\d\d-\d\d)"
    r"\|edgar/data/\d+/(\d{10}-\d\d-\d{6})\.txt"
)

# A row of a report the download takes holds one of these. Looking for them
# first spares the pattern on the many rows of other forms.
_HINTS: tuple[bytes, ...] = (b"|10-K", b"|20-F", b"|40-F", b"|10-Q")

# The forms of a yearly report, without the mark of an amended one. The
# quarterly report, 10-Q, is the one other form taken (ADR 0054).
YEARLY_FORMS: frozenset[str] = frozenset({"10-K", "10-KT", "20-F", "40-F"})


@dataclass(frozen=True, slots=True, order=True)
class Quarter:
    """One calendar quarter, as the SEC cuts its index.

    Attributes:
        year: The calendar year.
        number: 1 to 4.
    """

    year: int
    number: int

    @property
    def last_day(self) -> date:
        """The last calendar day of the quarter."""
        month = self.number * 3
        return date(self.year, month, 31 if month in (3, 12) else 30)

    @property
    def label(self) -> str:
        """The quarter as the saved file is named: ``2016-QTR1``."""
        return f"{self.year}-QTR{self.number}"

    @property
    def address(self) -> str:
        """Where the SEC serves the index of this quarter."""
        return f"{ARCHIVES}edgar/full-index/{self.year}/QTR{self.number}/master.gz"


@dataclass(frozen=True, slots=True)
class Filing:
    """One yearly or quarterly report, as a row of the index names it.

    Attributes:
        cik: The SEC's number for the company that filed it, ten digits.
        company: The company's name as the SEC writes it in the index.
        form: The form: ``10-K``, ``10-KT``, ``20-F`` or ``40-F`` for a
            yearly report, ``10-Q`` for a quarterly one, with ``/A`` where
            the report is an amended one.
        filed_on: The day it was filed.
        accession: The SEC's number for the filing, with its dashes.
    """

    cik: str
    company: str
    form: str
    filed_on: date
    accession: str

    @property
    def is_yearly(self) -> bool:
        """Whether it is a yearly report, amended or not."""
        return self.form.removesuffix("/A") in YEARLY_FORMS


@dataclass(frozen=True, slots=True)
class QuarterIndex:
    """What pyvalue reads from one quarterly index.

    Attributes:
        last_data: The day of the last filing the index holds, as its own
            header states it.
        filings: The yearly and quarterly reports it lists, in the order of
            the file, each company's filing once.
    """

    last_data: date
    filings: tuple[Filing, ...]


def quarters(today: date) -> tuple[Quarter, ...]:
    """Return every quarter from the first collected year to the current one."""
    current = Quarter(today.year, (today.month - 1) // 3 + 1)
    every = (
        Quarter(year, number)
        for year in range(FIRST_YEAR, today.year + 1)
        for number in (1, 2, 3, 4)
    )
    return tuple(quarter for quarter in every if quarter <= current)


def _last_data(text: bytes, where: str) -> date:
    """Read from the header how far the index reaches, or refuse the file."""
    header = text[:_HEADER_BYTES]
    stated = _LAST_DATA.search(header)
    if stated is None or _COLUMNS not in header:
        # An error page saved under an index's name would poison every later
        # run, so a file is checked before it is kept or trusted.
        raise SourceError(f"{where} is not a quarterly index of the SEC")
    month, day, year = (part.decode("ascii") for part in stated.groups())
    try:
        return date(int(year), _MONTHS.index(month) + 1, int(day))
    except ValueError as failure:
        raise SourceError(f"{where} states no readable day of its last data") from failure


def read_index(text: bytes, where: str) -> QuarterIndex:
    """Read the yearly and quarterly reports out of one quarterly index.

    Args:
        text: The index as plain bytes, not gzipped.
        where: What to call the file in a message.

    Returns:
        How far the index reaches, and its yearly and quarterly reports.

    Raises:
        SourceError: If the bytes are not a quarterly index, or a row of a
            report it takes states a day that is not a date.
    """
    last_data = _last_data(text, where)
    filings: list[Filing] = []
    seen: set[tuple[str, str]] = set()
    for raw in text.splitlines():
        if not any(hint in raw for hint in _HINTS):
            continue
        # The index is not UTF-8 throughout: a company name can hold a byte
        # of an older encoding. Latin-1 reads every byte and never fails.
        row = _ROW.fullmatch(raw.decode("latin-1").strip())
        if row is None:
            continue
        number, company, form, amended, filed_on, accession = row.groups()
        cik = number.zfill(10)
        if (cik, accession) in seen:
            continue
        seen.add((cik, accession))
        try:
            day = date.fromisoformat(filed_on)
        except ValueError as failure:
            raise SourceError(f"{where}: '{filed_on}' is not a date") from failure
        filings.append(
            Filing(
                cik=cik,
                company=company.strip(),
                form=form + (amended or ""),
                filed_on=day,
                accession=accession,
            )
        )
    return QuarterIndex(last_data=last_data, filings=tuple(filings))


def is_final(quarter: Quarter, index: QuarterIndex) -> bool:
    """Say whether a saved index holds its whole quarter.

    The index of a finished quarter states the quarter's last day as the day
    of its last data, also when that day was not a working day. Until it
    does, the file is fetched again. No clock is read: the file says of
    itself how far it reaches.
    """
    return index.last_data >= quarter.last_day
