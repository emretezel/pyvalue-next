"""What the statements load reports: its findings and its counts (ADR 0053, ADR 0055, ADR 0059).

Author: Emre Tezel
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from pathlib import Path


class FindingKind(StrEnum):
    """What a finding is about, by the name ADR 0053, ADR 0055 and ADR 0059 give it."""

    # For a row of the mapping file.
    UNPLACED_LINE = "unplaced_line"
    OWN_TAG_ONLY = "own_tag_only"
    # For a person.
    FILING_SUM_DIFFERS = "filing_sum_differs"
    RESTATED = "restated"
    SIGN_DIFFERS = "sign_differs"
    SUBTRACTED_NEGATIVE = "subtracted_negative"
    SHORT_HISTORY = "short_history"
    YEAR_DIFFERS = "year_differs"
    FACT_STATED_TWICE = "fact_stated_twice"
    REPORT_NOT_READ = "report_not_read"
    # The checks of a figure.
    IMPOSSIBLE_NEGATIVE = "impossible_negative"
    ABSURD_VALUE = "absurd_value"
    SCALE_OUTLIER = "scale_outlier"
    GROSS_PROFIT_MISMATCH = "gross_profit_mismatch"


@dataclass(frozen=True, slots=True, order=True)
class Finding:
    """One thing the load reports for a person or an agent to look at.

    Attributes:
        kind: What it is about.
        company: The company's name.
        filer: The SEC's number of the report it is found in; empty where
            it is about no one report.
        filing: The SEC's number for that report, or empty.
        figure: The figure, or the tag, it is about; empty where none.
        first_day: The first day of the period; None for a day or none.
        last_day: The last day of the period, or the day; None for none.
        amount: The amount it is about, where there is one.
        other: A second amount: the first statement of a restated figure,
            the total a sum should give.
        detail: What else a reader needs, in words.
    """

    kind: FindingKind
    company: str
    filer: str
    filing: str
    figure: str
    first_day: date | None
    last_day: date | None
    amount: int | None
    other: int | None
    detail: str


@dataclass(slots=True)
class LoadCounts:
    """The counts the load adds up as it goes.

    Attributes:
        companies: The companies found at the SEC.
        reports: The saved reports with tagged statements that were read.
        without_statements: The saved reports without tagged statements,
            left to the agent (ADR 0046).
        not_read: The reports that could not be read.
        documents: The documents written.
        facts: The facts written.
        rounded: The amounts with a fraction, rounded to whole units.
        fiscal_years: The fiscal years written, the running ones included.
        figures: The rows of figures written.
        worked_out: Of them, the ones the second pass worked out.
        share_counts: The share counts written.
    """

    companies: int = 0
    reports: int = 0
    without_statements: int = 0
    not_read: int = 0
    documents: int = 0
    facts: int = 0
    rounded: int = 0
    fiscal_years: int = 0
    figures: int = 0
    worked_out: int = 0
    share_counts: int = 0


@dataclass(frozen=True, slots=True)
class StatementsLoad:
    """What one run of the statements load did.

    Attributes:
        counts: Its counts.
        findings: How many findings of each kind it wrote.
        findings_file: Where it wrote them.
        seconds: How long it took.
    """

    counts: LoadCounts
    findings: Counter[FindingKind] = field(default_factory=Counter)
    findings_file: Path = Path()
    seconds: float = 0.0
