"""Tests for ``pyvalue.poc2.reading``: the wanted days, and the figure the agent's lines give.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.reading import (
    Answer,
    DayState,
    NotStated,
    Part,
    Where,
    added_by_the_load,
    read_days,
    wanted_days,
    weight_of,
    written_lines,
    years_of,
)
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.figures import Figure

REVENUE: str = "us-gaap:Revenues"
COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
CURRENT_TOTAL: str = "us-gaap:LiabilitiesCurrent"
SUMS: Mapping[str, Sequence[str]] = {CURRENT_TOTAL: (COMMERCIAL_PAPER, CURRENT_PART, PAYABLES)}
OPERATING: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
# What a company collects on receivables it sold, and what it pays into them.
COLLECTED: str = "us-gaap:ProceedsFromCollectionOfRetainedInterestInSecuritizedReceivables"
PAID_IN: str = "us-gaap:PaymentsToAcquireRetainedInterestInSecuritizedReceivables"

type MakeCompany = Callable[..., CompanyFilings]


def quarter_ends(year: int) -> tuple[date, ...]:
    """Return the four quarter ends of a calendar year."""
    return (date(year, 3, 31), date(year, 6, 30), date(year, 9, 30), date(year, 12, 31))


type PocReport = Callable[..., Report]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]


def _sum(*tags: str, since: date | None = None, until: date | None = None) -> AgentRow:
    """A row that reads short-term debt as some tags added up."""
    return AgentRow(
        SHORT_TERM_DEBT.figure, RowKind.READ_ANY, tuple(Term(tag, 1) for tag in tags), since, until
    )


def _none(since: date | None = None, until: date | None = None) -> AgentRow:
    """A row that says the company has no short-term debt."""
    return AgentRow(SHORT_TERM_DEBT.figure, RowKind.NOT_PRINTED, (), since, until)


def _days(filings: CompanyFilings) -> tuple[date, ...]:
    return wanted_days(filings, years_of(filings))


def test_the_wanted_days_are_every_quarter_end_of_the_fiscal_years(
    poc2_alpha: CompanyFilings,
) -> None:
    """Eight balance sheets in two years, the oldest first."""
    assert _days(poc2_alpha) == (*quarter_ends(2024), *quarter_ends(2025))


def test_only_the_ten_newest_fiscal_years_are_wanted(poc2_company: MakeCompany) -> None:
    """A gate reads ten years; the day the oldest opens on is wanted where a sheet shows it."""
    filings = poc2_company({year: {PAYABLES: (1, 1, 1, 1)} for year in range(2014, 2026)})

    days = _days(filings)

    # Twelve years are saved. The ten newest are 2016 to 2025, and 2015's
    # last day is the day 2016 opens on.
    assert days[0] == date(2015, 12, 31)
    assert days[-1] == date(2025, 12, 31)
    assert len(days) == 41


def test_a_year_end_no_balance_sheet_shows_is_wanted_too(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """A report in pages only states it, and its balance is quoted from the page (ADR 0120)."""
    filings = poc_filings(
        [
            # The year 2024 is closed by a report that shows no balance sheet.
            poc_report(
                "10-K", date(2025, 2, 1), {(date(2024, 1, 1), date(2024, 12, 31)): {REVENUE: 4}}
            ),
            poc_report(
                "10-K",
                date(2026, 2, 1),
                {
                    (date(2025, 1, 1), date(2025, 12, 31)): {REVENUE: 5},
                    (None, date(2025, 12, 31)): {PAYABLES: 1},
                },
            ),
        ]
    )

    assert _days(filings) == (date(2024, 12, 31), date(2025, 12, 31))


def test_one_balance_sheet_written_under_two_days_is_one_wanted_day(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Deere's year-end of 2016 is 31 October in one report and 30 October in the next."""
    filings = poc_filings(
        [
            poc_report(
                "10-K",
                date(2016, 12, 1),
                {
                    (date(2015, 11, 1), date(2016, 10, 31)): {REVENUE: 4},
                    (None, date(2016, 10, 31)): {PAYABLES: 1},
                },
            ),
            poc_report(
                "10-K",
                date(2017, 12, 1),
                {
                    (date(2016, 10, 31), date(2017, 10, 29)): {REVENUE: 5},
                    (None, date(2017, 10, 29)): {PAYABLES: 2},
                    # The year before, as the newer report dates it.
                    (None, date(2016, 10, 30)): {PAYABLES: 1},
                },
            ),
        ]
    )

    # The newer report's date is kept, and the older one's is not a second day.
    assert _days(filings) == (date(2016, 10, 30), date(2017, 10, 29))


def test_short_term_debt_is_the_named_lines_added_up(poc2_alpha: CompanyFilings) -> None:
    """Whichever of the lines a report states: commercial paper is printed in 2024 only."""
    read = read_days(
        poc2_alpha,
        _days(poc2_alpha),
        Answer(SHORT_TERM_DEBT, (_sum(COMMERCIAL_PAPER, CURRENT_PART),)),
    )

    assert [each.value for each in read] == [50_000_000] * 4 + [25_000_000] * 4
    assert {each.state for each in read} == {DayState.READ}
    first = read[0]
    assert [(part.written, part.value, part.where) for part in first.parts] == [
        (COMMERCIAL_PAPER, 30_000_000, Where.BALANCE_SHEET),
        (CURRENT_PART, 20_000_000, Where.BALANCE_SHEET),
    ]
    # Read from the report whose balance sheet shows the day.
    assert first.filing == poc2_alpha.reports[0].printed.report.filing


def test_a_line_the_answer_takes_away_is_read_with_its_sign(poc2_alpha: CompanyFilings) -> None:
    """A day's line says whether it was added or taken away, as a period's does (ADR 0152)."""
    terms = (Term(COMMERCIAL_PAPER, 1), Term(CURRENT_PART, -1))
    row = AgentRow(SHORT_TERM_DEBT.figure, RowKind.READ_ANY, terms)

    read = read_days(poc2_alpha, _days(poc2_alpha), Answer(SHORT_TERM_DEBT, (row,)))

    first = read[0]
    assert first.value == 10_000_000
    assert [(part.written, part.value, part.weight) for part in first.parts] == [
        (COMMERCIAL_PAPER, 30_000_000, 1),
        (CURRENT_PART, 20_000_000, -1),
    ]
    assert written_lines(first.parts) == f"{COMMERCIAL_PAPER} - {CURRENT_PART}"


def test_the_lines_of_a_reading_are_written_with_a_minus_before_one_taken_away() -> None:
    """Also before the first, and nothing for a reading without a line."""
    added = Part("alph:A", 5, Where.BALANCE_SHEET)
    taken = Part("alph:B", 3, Where.NOTE, weight=-1)

    assert written_lines((added, added)) == "alph:A + alph:A"
    assert written_lines((taken, added)) == "- alph:B + alph:A"
    assert written_lines(()) == ""


def test_a_line_of_a_note_is_read_and_said_to_stand_in_a_note(poc2_company: MakeCompany) -> None:
    """Amazon states the current part of its debt in a note and nowhere else."""
    filings = poc2_company(
        {2025: {PAYABLES: (60, 60, 60, 60)}}, notes={2025: {CURRENT_PART: (7, 7, 7, 9)}}
    )

    read = read_days(filings, _days(filings), Answer(SHORT_TERM_DEBT, (_sum(CURRENT_PART),)))

    assert [each.value for each in read] == [7_000_000, 7_000_000, 7_000_000, 9_000_000]
    assert {part.where for each in read for part in each.parts} == {Where.NOTE}


def test_a_company_without_such_debt_has_zero_and_not_a_missing_amount(
    poc2_alpha: CompanyFilings,
) -> None:
    """'None' is an answer; it holds only for the days it names."""
    answer = Answer(
        SHORT_TERM_DEBT,
        (_none(until=date(2024, 6, 30)), _sum(CURRENT_PART, since=date(2024, 7, 1))),
    )

    read = read_days(poc2_alpha, _days(poc2_alpha), answer)

    assert [(each.state, each.value) for each in read[:3]] == [
        (DayState.NONE, 0),
        (DayState.NONE, 0),
        (DayState.READ, 20_000_000),
    ]


def test_a_day_without_an_amount_is_not_stated_or_empty_and_never_zero(
    poc2_company: MakeCompany,
) -> None:
    """The first quarter's report does not print the line."""
    filings = poc2_company({2025: {CURRENT_PART: (None, 25, 25, 25), PAYABLES: (1, 1, 1, 1)}})
    days = _days(filings)
    rows = (_sum(CURRENT_PART),)

    silent = read_days(filings, days, Answer(SHORT_TERM_DEBT, rows))
    said = read_days(
        filings,
        days,
        Answer(SHORT_TERM_DEBT, rows, not_stated=(NotStated(days[0], "the note is yearly"),)),
    )

    assert (silent[0].state, silent[0].value) == (DayState.EMPTY, None)
    assert (said[0].state, said[0].value) == (DayState.NOT_STATED, None)
    assert [each.value for each in said[1:]] == [25_000_000] * 3


def test_an_answer_is_about_short_term_debt_and_reads_it_or_says_there_is_none() -> None:
    """Another figure's row, or a row that speaks of a plain load, is no answer here."""
    with pytest.raises(Poc2Error, match="is no answer for short_term_debt"):
        Answer(SHORT_TERM_DEBT, (AgentRow(Figure.CASH, RowKind.READ_ANY, (Term(PAYABLES, 1),)),))
    with pytest.raises(Poc2Error, match="of the kind as_loaded is no answer"):
        Answer(SHORT_TERM_DEBT, (AgentRow(SHORT_TERM_DEBT.figure, RowKind.AS_LOADED),))


@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    paper=st.lists(st.integers(min_value=0, max_value=10**5), min_size=4, max_size=4),
    part=st.lists(st.integers(min_value=0, max_value=10**5), min_size=4, max_size=4),
)
def test_the_amount_is_the_sum_of_the_named_lines(
    poc2_company: MakeCompany, paper: list[int], part: list[int]
) -> None:
    """Whatever the lines print, and the parts a day lists add up to its amount."""
    total = [first + second + 50 for first, second in zip(paper, part, strict=True)]
    filings = poc2_company(
        {
            2025: {
                COMMERCIAL_PAPER: paper,
                CURRENT_PART: part,
                PAYABLES: (50, 50, 50, 50),
                CURRENT_TOTAL: total,
            }
        },
        sums=SUMS,
    )
    days = _days(filings)
    both = _sum(COMMERCIAL_PAPER, CURRENT_PART)

    once = read_days(filings, days, Answer(SHORT_TERM_DEBT, (both,)))

    expected = [(first + second) * 1_000_000 for first, second in zip(paper, part, strict=True)]
    assert [each.value for each in once] == expected
    assert [sum(part.value or 0 for part in each.parts) for each in once] == expected


_SOME_DAYS = st.dates(min_value=date(2020, 1, 1), max_value=date(2026, 12, 31))
_A_STRETCH = st.tuples(st.none() | _SOME_DAYS, st.none() | _SOME_DAYS).filter(
    lambda days: days[0] is None or days[1] is None or days[0] <= days[1]
)


@given(first=_A_STRETCH, second=_A_STRETCH)
def test_an_answer_whose_lines_share_a_day_is_always_refused(
    first: tuple[date | None, date | None], second: tuple[date | None, date | None]
) -> None:
    """ADR 0140: a day is read from one line, so two lines never hold for the same day."""
    rows = (_sum(CURRENT_PART, since=first[0], until=first[1]), _none(second[0], second[1]))
    share = max(first[0] or date.min, second[0] or date.min) <= min(
        first[1] or date.max, second[1] or date.max
    )

    if share:
        with pytest.raises(Poc2Error, match="Lines 1 and 2 both hold for"):
            Answer(SHORT_TERM_DEBT, rows)
    else:
        answer = Answer(SHORT_TERM_DEBT, rows)
        for day in (first[0], first[1], second[0], second[1]):
            if day is not None:
                assert sum(row.covers(day) for row in answer.rows) == 1


def test_lines_that_share_days_are_told_which_days() -> None:
    """The words name the lines and the days, so that the agent can mend them."""
    since, until = date(2019, 3, 31), date(2020, 12, 31)
    with pytest.raises(Poc2Error, match="Lines 1 and 3 both hold for 2019-03-31 to 2020-12-31"):
        Answer(
            SHORT_TERM_DEBT,
            (
                _sum(CURRENT_PART, since=date(2017, 12, 31), until=until),
                _none(until=date(2017, 12, 30)),
                _sum(COMMERCIAL_PAPER, since=since, until=until),
            ),
        )
    with pytest.raises(Poc2Error, match="both hold for the first day to the newest day"):
        Answer(SHORT_TERM_DEBT, (_sum(CURRENT_PART), _sum(COMMERCIAL_PAPER)))
    with pytest.raises(Poc2Error, match="both hold for 2021-07-31\\."):
        Answer(
            SHORT_TERM_DEBT,
            (
                _sum(CURRENT_PART, until=date(2021, 7, 31)),
                _sum(COMMERCIAL_PAPER, since=date(2021, 7, 31)),
            ),
        )


def _sells_receivables(poc_report: PocReport) -> Report:
    """A yearly report whose cash-flow statement prints two lines for sold receivables."""
    year = (date(2025, 1, 1), date(2025, 12, 31))
    return poc_report(
        "10-K",
        date(2026, 2, 1),
        {year: {REVENUE: 400, OPERATING: 80, COLLECTED: 320, PAID_IN: 40}},
        labels={
            COLLECTED: "Proceeds related to beneficial interests in securitization transactions",
            PAID_IN: "Investments in retained interests in securitized receivables",
        },
        on_cash_flow=(COLLECTED, PAID_IN),
    )


def test_the_load_adds_lines_by_itself_for_operating_cash_flow_alone(
    poc_report: PocReport,
) -> None:
    """Collections on sold receivables are added and payments into them taken away (ADR 0137)."""
    report = _sells_receivables(poc_report)

    added = added_by_the_load(report, Figure.OPERATING_CASH_FLOW)

    assert added == {tag_key(COLLECTED): 1, tag_key(PAID_IN): -1}
    assert added_by_the_load(report, Figure.NET_INCOME) == {}


def test_a_line_the_load_adds_has_the_loads_sign_and_a_named_line_the_answers(
    poc_report: PocReport,
) -> None:
    """A row that does not name a line says nothing of its sign; the load does (ADR 0157)."""
    report = _sells_receivables(poc_report)
    added = added_by_the_load(report, Figure.OPERATING_CASH_FLOW)
    year = (date(2025, 1, 1), date(2025, 12, 31))

    def fact(tag: str, part: str | None = None) -> Fact:
        return Fact(tag, *year, "USD", 1_000_000, 1_000_000, part)

    row = AgentRow(
        Figure.OPERATING_CASH_FLOW, RowKind.READ_ANY, (Term(OPERATING, 1), Term(COLLECTED, -1))
    )

    assert weight_of(row, fact(OPERATING), added) == 1
    assert weight_of(row, fact(PAID_IN), added) == -1
    # What the row names keeps the row's sign, whatever the load would give it.
    assert weight_of(row, fact(COLLECTED), added) == -1
    # A line of one part of the company is never one the load adds.
    assert weight_of(row, fact(PAID_IN, "srt:ProductOrServiceAxis=alph:FinanceMember"), added) == 1
    # And with no word of the load a line read by no row is added.
    assert weight_of(row, fact(PAID_IN)) == 1
