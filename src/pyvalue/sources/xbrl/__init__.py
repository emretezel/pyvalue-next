"""Reading XBRL, the format of tagged reports (ADR 0041, ADR 0055).

The SEC's reports are tagged in XBRL, and so are those of the European store
of filings and of EDINET. This package reads what any of them states: the
figures of the data file (``instance``), and which lines each section shows
and which add up (``linkbase``). What a section is called, and which source a
file came from, is each source's own business.

Author: Emre Tezel
"""

from pyvalue.sources.xbrl.instance import SHARES, Fact, Instance, StatedTwice, read_instance
from pyvalue.sources.xbrl.linkbase import Section, Sum, read_sections
from pyvalue.sources.xbrl.names import OWN, qualified, vocabulary

__all__ = [
    "OWN",
    "SHARES",
    "Fact",
    "Instance",
    "Section",
    "StatedTwice",
    "Sum",
    "qualified",
    "read_instance",
    "read_sections",
    "vocabulary",
]
