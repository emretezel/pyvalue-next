"""Reading XBRL, the format of tagged reports (ADR 0041, ADR 0055).

The SEC's reports are tagged in XBRL, and so are those of the European store
of filings and of EDINET. This package reads what any of them states: the
figures of the data file (``instance``), and which lines each section shows
and which add up, in which order it prints them and under which words
(``linkbase``). What a section is called, and which source a
file came from, is each source's own business.

Author: Emre Tezel
"""

from pyvalue.sources.xbrl.instance import SHARES, Fact, Instance, StatedTwice, read_instance
from pyvalue.sources.xbrl.linkbase import (
    STANDARD_LABEL,
    PrintedLine,
    Section,
    Sum,
    read_labels,
    read_outlines,
    read_sections,
)
from pyvalue.sources.xbrl.names import OWN, breakdown_text, qualified, vocabulary

__all__ = [
    "OWN",
    "SHARES",
    "STANDARD_LABEL",
    "Fact",
    "Instance",
    "PrintedLine",
    "Section",
    "StatedTwice",
    "Sum",
    "breakdown_text",
    "qualified",
    "read_instance",
    "read_labels",
    "read_outlines",
    "read_sections",
    "vocabulary",
]
