"""A tag's history shows its parts for the ten years the screen reads, not four.

Chevron prints no operating line, so its operating profit is EBIT, and EBIT
needs interest income. Chevron prints that only in its segment note, and tags
it for one part of the company: a reconciling item from 2016 to 2023, and the
segment "All Other" since 2022. The history tool showed a tag's parts for the
four newest fiscal years, so the older part had amounts for 2022 and 2023 only.
The agent took the years before to be untagged, searched the pages for them,
and used its 16 requests without an answer, in two runs. Shown for ten years,
the older part has every year from 2016, and a row of each part for its own
years gives every amount the reports print.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence

import pytest

from pyvalue.poc.agent.views import tag_history
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping

type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_REVENUE: str = "us-gaap:Revenues"
_INTEREST_INCOME: str = "us-gaap:InvestmentIncomeInterest"
_RECONCILING: str = "srt:ConsolidationItemsAxis=us-gaap:MaterialReconcilingItemsMember"
_ALL_OTHER: str = "us-gaap:StatementBusinessSegmentsAxis=us-gaap:AllOtherSegmentsMember"

# Chevron's interest income by year, in millions, as its 10-Ks print it.
_BY_YEAR: Mapping[int, int] = {
    2016: 58,
    2017: 60,
    2018: 137,
    2019: 181,
    2020: 52,
    2021: 36,
    2022: 261,
    2023: 491,
    2024: 296,
    2025: 257,
}


@pytest.mark.regression
def test_the_older_part_of_a_tag_is_shown_for_every_year_the_screen_reads(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Chevron: one part to 2023, another since 2022; the history shows both for ten years."""
    reports: list[Report] = []
    for year, amount in _BY_YEAR.items():
        parts: dict[tuple[str, str], Sequence[int]] = {}
        if year <= 2023:
            parts[(_INTEREST_INCOME, _RECONCILING)] = (1, 2, 3, amount)
        if year >= 2022:
            parts[(_INTEREST_INCOME, _ALL_OTHER)] = (1, 2, 3, amount)
        reports.extend(poc_year(year, {_REVENUE: (100, 200, 300, 400)}, parts=parts))
    filings = poc_filings(reports)

    history = tag_history(filings, load(filings, poc_mapping), _INTEREST_INCOME).splitlines()

    header = history.index(
        "Its parts, where a report states the tag by a breakdown; a row can read a part:"
    )
    assert history[header + 1] == "part | " + " | ".join(
        f"to {year}-12-31" for year in range(2016, 2026)
    )
    assert history[header + 2 :] == [
        f"{_RECONCILING} | 58 | 60 | 137 | 181 | 52 | 36 | 261 | 491 | - | -",
        f"{_ALL_OTHER} | - | - | - | - | - | - | 261 | 491 | 296 | 257",
    ]
