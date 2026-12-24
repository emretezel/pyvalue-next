"""Tests for ``pyvalue.poc.basis``: the reports on the basis of the newest yearly report (ADR 0112).

Alpha makes 100 a quarter in 2024 and 2025 and 110 a quarter in 2026. Each
test changes what one report or another prints for the year before.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

import pytest

from pyvalue.poc.basis import on_one_basis
from pyvalue.poc.cases import ON_TWO_BASES
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import PlainMapping
from pyvalue.poc.pipeline import checked
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_REVENUE: str = "us-gaap:Revenues"

# The last day of each quarter, and the first day of the one after it.
_ENDS: tuple[tuple[int, int], ...] = ((3, 31), (6, 30), (9, 30), (12, 31))
_STARTS: tuple[tuple[int, int], ...] = ((1, 1), (4, 1), (7, 1), (10, 1))

# What a quarterly report prints: its year to date and that of the year
# before, then its quarter and that of the year before. None leaves a
# column out.
type Printed = tuple[int, int, int | None, int | None]


def _quarterly(poc_report: PocReport, year: int, quarter: int, printed: Printed) -> Report:
    """Build the report of one quarter: this year and last, to date and for the quarter."""
    to_date, before, this_quarter, quarter_before = printed
    month, day = _ENDS[quarter - 1]
    columns: dict[tuple[date, date], dict[str, int]] = {
        (date(year, 1, 1), date(year, month, day)): {_REVENUE: to_date},
        (date(year - 1, 1, 1), date(year - 1, month, day)): {_REVENUE: before},
    }
    if quarter > 1 and this_quarter is not None and quarter_before is not None:
        first = _STARTS[quarter - 1]
        columns[(date(year, *first), date(year, month, day))] = {_REVENUE: this_quarter}
        columns[(date(year - 1, *first), date(year - 1, month, day))] = {_REVENUE: quarter_before}
    filed_on = date(year, month + 2, 1)
    return poc_report("10-Q", filed_on, columns)


def _yearly(poc_report: PocReport, year: int, amount: int, before: int) -> Report:
    """Build the yearly report of one year: the year and the one before it."""
    return poc_report(
        "10-K",
        date(year + 1, 2, 1),
        {
            (date(year, 1, 1), date(year, 12, 31)): {_REVENUE: amount},
            (date(year - 1, 1, 1), date(year - 1, 12, 31)): {_REVENUE: before},
        },
    )


@pytest.fixture
def reports(poc_report: PocReport) -> Callable[..., list[Report]]:
    """Return a function that builds Alpha's reports from 2024 to September 2026.

    By name, a test replaces what the yearly report of 2025 prints
    (``yearly``), what a quarterly report of 2025 or 2026 prints (``q1_2026``
    and so on), and may leave reports out (``upto`` reports are returned).
    """

    def build(
        *,
        yearly: tuple[int, int] = (400, 400),
        upto: int | None = None,
        **quarters: Printed,
    ) -> list[Report]:
        plain: Mapping[str, Printed] = {
            "q1_2025": (100, 100, None, None),
            "q2_2025": (200, 200, 100, 100),
            "q3_2025": (300, 300, 100, 100),
            "q1_2026": (110, 100, None, None),
            "q2_2026": (220, 200, 110, 100),
            "q3_2026": (330, 300, 110, 100),
        }
        printed = {**plain, **quarters}
        made = [_yearly(poc_report, 2024, 400, 400)]
        made += [_quarterly(poc_report, 2025, q, printed[f"q{q}_2025"]) for q in (1, 2, 3)]
        made.append(_yearly(poc_report, 2025, *yearly))
        made += [_quarterly(poc_report, 2026, q, printed[f"q{q}_2026"]) for q in (1, 2, 3)]
        return made[:upto]

    return build


def _ends(reports: Sequence[Report]) -> list[date]:
    return [report.view.period_end for report in reports]


def test_a_company_whose_reports_state_last_year_alike_is_returned_as_it_is(
    reports: Callable[..., list[Report]], poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Nothing restated: every report is kept."""
    filings = poc_filings(reports())

    kept, left_out = on_one_basis(filings, poc_mapping)

    assert kept is filings
    assert left_out == ()


def test_the_report_after_a_business_left_and_those_after_it_are_left_out(
    reports: Callable[..., list[Report]], poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Honeywell, September 2026: nine months of 2025 without the business spun off in June.

    The report of June gives the first half of 2025 as 200. That of
    September gives nine months of 150 and a third quarter of 50: a first
    half of 100.
    """
    filings = poc_filings(reports(q3_2026=(180, 150, 60, 50)))

    kept, left_out = on_one_basis(filings, poc_mapping)

    assert _ends(left_out) == [date(2026, 9, 30)]
    assert _ends(kept.reports)[-1] == date(2026, 6, 30)
    assert kept.reports == filings.reports[:-1]
    # What is kept is on one basis: asked again, nothing more is left out.
    assert on_one_basis(kept, poc_mapping) == (kept, ())


def test_the_first_report_after_the_yearly_one_is_held_against_it(
    reports: Callable[..., list[Report]], poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A business sold in January: the first quarter of 2025 is 70 where it was 100.

    The yearly report restated nothing, so the report of March is on another
    basis, and the two after it with it.
    """
    filings = poc_filings(
        reports(
            q1_2026=(77, 70, None, None),
            q2_2026=(154, 140, 77, 70),
            q3_2026=(231, 210, 77, 70),
        )
    )

    kept, left_out = on_one_basis(filings, poc_mapping)

    assert _ends(left_out) == [date(2026, 3, 31), date(2026, 6, 30), date(2026, 9, 30)]
    assert _ends(kept.reports)[-1] == date(2025, 12, 31)


def test_a_report_that_restates_last_year_as_the_yearly_report_did_is_kept(
    reports: Callable[..., list[Report]], poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A business that left in the last quarter of 2025 is out of the yearly report already.

    The yearly report gives 2024 as 360 where it was 400, nine tenths. The
    reports of 2026 give the quarters of 2025 as 91 where they were 100:
    the same basis, though each restates last year.
    """
    filings = poc_filings(
        reports(
            yearly=(364, 360),
            q1_2026=(100, 91, None, None),
            q2_2026=(200, 182, 100, 91),
            q3_2026=(300, 273, 100, 91),
        )
    )

    assert on_one_basis(filings, poc_mapping) == (filings, ())


def test_a_restatement_that_last_years_reports_already_made_is_kept(
    reports: Callable[..., list[Report]], poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """AppLovin: a business sold in June 2025 is out of every report from that month on.

    The report of June 2025 gives a first half of 150 and a second quarter
    of 75: a first quarter of 75, where the report of March gave 100. The
    yearly report gives 2024 as 280 where it was 400, seven tenths. The
    report of March 2026 gives the first quarter of 2025 as 75, three
    quarters of the 100 first stated and another share than the year's; it
    is what the reports up to the yearly one already give.
    """
    filings = poc_filings(
        reports(
            q2_2025=(150, 140, 75, 70),
            q3_2025=(225, 210, 75, 70),
            yearly=(300, 280),
            q1_2026=(83, 75, None, None),
            q2_2026=(166, 150, 83, 75),
            q3_2026=(249, 225, 83, 75),
        )
    )

    assert on_one_basis(filings, poc_mapping) == (filings, ())


def test_a_company_without_a_newer_quarterly_report_is_returned_as_it_is(
    reports: Callable[..., list[Report]], poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The newest report is the yearly one, or there is no yearly report at all."""
    to_the_year = poc_filings(reports(upto=5))
    no_year = poc_filings(reports()[1:4])

    assert on_one_basis(to_the_year, poc_mapping) == (to_the_year, ())
    assert on_one_basis(no_year, poc_mapping) == (no_year, ())


def test_a_report_that_prints_no_year_before_is_taken_to_be_on_the_basis(
    poc_report: PocReport,
    reports: Callable[..., list[Report]],
    poc_filings: PocFilings,
    poc_mapping: PlainMapping,
) -> None:
    """Nothing to hold it against: the report is kept."""
    alone = poc_report(
        "10-Q", date(2026, 5, 1), {(date(2026, 1, 1), date(2026, 3, 31)): {_REVENUE: 110}}
    )
    filings = poc_filings([*reports(upto=5), alone])

    assert on_one_basis(filings, poc_mapping) == (filings, ())


def test_no_gate_is_worked_out_for_a_company_on_two_bases(
    reports: Callable[..., list[Report]], poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The author's answer of 2026-12-24: such a company is left out (ADR 0114).

    Every gate says why, and a company whose reports agree is not touched.
    """
    after_a_spin_off = checked(poc_filings(reports(q3_2026=(180, 150, 60, 50))), poc_mapping)
    as_it_was = checked(poc_filings(reports()), poc_mapping)

    assert after_a_spin_off.gates
    assert all(not state.ready and state.why == ON_TWO_BASES for state in after_a_spin_off.gates)
    assert all(not state.from_fiscal_year for state in after_a_spin_off.gates)
    assert as_it_was.other_basis == ()
    assert all(state.why != ON_TWO_BASES for state in as_it_was.gates)


def test_the_load_and_the_check_see_the_reports_that_are_kept(
    reports: Callable[..., list[Report]], poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The figures are made up to June: twelve months of 420 on one basis, not 430 on two.

    With the report of September, the twelve months would be the year of
    400, plus nine months of 180, less nine months of 150 on the new basis:
    430, the old company's year and the new company's growth.
    """
    filings = poc_filings(reports(q3_2026=(180, 150, 60, 50)))

    state = checked(filings, poc_mapping)

    assert _ends(state.other_basis) == [date(2026, 9, 30)]
    assert state.filings.reports == filings.reports[:-1]
    assert state.loaded.as_of == date(2026, 6, 30)
    newest = state.loaded.trailing(Figure.REVENUE)
    assert newest is not None
    assert newest.value == 420_000_000
