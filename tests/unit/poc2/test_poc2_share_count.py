"""Tests for the share count, the average diluted count a report states (ADR 0168).

Its description (``pyvalue.poc2.share_count``), its opening, its reading for
the periods a report states it for, its doubts
(``pyvalue.poc2.share_count_doubts``) and a conversation on it with a
scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings, Report, as_read
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.net_income import NET_INCOME
from pyvalue.poc2.output import write_run
from pyvalue.poc2.reading import Answer, DayState, Made, NotStated
from pyvalue.poc2.run import CompanyWorked
from pyvalue.poc2.share_count import SHARE_COUNT, is_basic, is_diluted, speaks_of_an_average
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.work import MAX_TURNS, FigureOutcome, _opening, work_figure
from pyvalue.sources.xbrl import SHARES, Fact

DILUTED: str = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"
BASIC: str = "us-gaap:WeightedAverageNumberOfSharesOutstandingBasic"
BOTH: str = "us-gaap:WeightedAverageNumberOfShareOutstandingBasicAndDiluted"
CLASS_A: str = "alpha:AverageEquivalentClassASharesOutstanding"
CLASS_B: str = "alpha:AverageEquivalentClassBSharesOutstanding"
REVENUE: str = "us-gaap:Revenues"

type MakeCounter = Callable[..., CompanyFilings]
type MakeReport = Callable[..., Report]
type MakeFilings = Callable[[list[Report]], CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_M: int = 1_000_000
_FIGURE = SHARE_COUNT.figure
_LABELS: dict[str, str] = {
    DILUTED: "Diluted (in shares)",
    BASIC: "Basic (in shares)",
    BOTH: "Basic and diluted (in shares)",
    CLASS_A: "Average equivalent Class A shares outstanding",
    CLASS_B: "Average equivalent Class B shares outstanding",
}

# What the words sent to the model, and the forms of its tools, hash to.
_SYSTEM_HASH: str = "3a25d4ad8905c0a6e99b50de348533c551170328a1315db61f5b2b1442f5f04b"
_TOOLS_HASH: str = "fd88e7fdfbaf8f4a2f68bcaacbcdf74ef1f064002a49876ce780ecf973ff96f4"


def _row(*tags: str, kind: RowKind = RowKind.READ_ANY) -> AgentRow:
    return AgentRow(_FIGURE, kind, tuple(Term(tag, 1, None) for tag in tags))


def _judge(
    filings: CompanyFilings,
    *rows: AgentRow,
    reasons: Mapping[str, str] | None = None,
    not_stated: Sequence[NotStated] = (),
) -> Judgement:
    desk = desk_of(filings, (SHARE_COUNT,)).for_figure(SHARE_COUNT)
    return desk.judge(Answer(SHARE_COUNT, rows, (), tuple(not_stated)), reasons or {}, Pages())


def _years(judgement: Judgement) -> dict[int, int | None]:
    assert judgement.periods is not None
    return {each.day.year: each.value for each in judgement.periods.years}


def _quarters(judgement: Judgement) -> list[int | None]:
    assert judgement.periods is not None
    return [each.value for each in judgement.periods.quarters]


def _keys(judgement: Judgement) -> list[str]:
    return [doubt.key for doubt in judgement.doubts]


def _steady(diluted: int, basic: int) -> dict[str, tuple[int, ...]]:
    """A year whose quarters and whose year count the same shares."""
    return {DILUTED: (diluted * _M,) * 4, BASIC: (basic * _M,) * 4}


@pytest.fixture
def steady(poc2_counter: MakeCounter) -> CompanyFilings:
    """103, 104 and 105 million diluted shares in three quarters, 104 in the year."""
    return poc2_counter(
        {
            2025: {
                DILUTED: (103 * _M, 104 * _M, 105 * _M, 104 * _M),
                BASIC: (101 * _M,) * 4,
            }
        },
        labels=_LABELS,
    )


@pytest.fixture
def split(poc2_counter: MakeCounter) -> CompanyFilings:
    """Two for one at the start of 2025; the newest yearly report forgets its millions."""
    return poc2_counter(
        {
            2023: _steady(98, 96),
            2024: _steady(100, 98),
            2025: _steady(202, 198),
            2026: _steady(205, 201),
        },
        labels=_LABELS,
        splits={2025: Fraction(2)},
        off={(2026, 3): _M},
    )


def test_the_words_on_the_share_count_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(SHARE_COUNT)
        ],
        sort_keys=True,
    )

    assert SHARE_COUNT.version == "1"
    assert hashlib.sha256(SHARE_COUNT.system.encode()).hexdigest() == _SYSTEM_HASH
    assert hashlib.sha256(told.encode()).hexdigest() == _TOOLS_HASH


def test_it_is_a_figure_a_run_can_ask_for_on_every_company_of_the_trial() -> None:
    """Thirty picked and the five drawn: the author's choice of 2027-01-01."""
    picked = picked_for(["diluted_shares_average"])

    assert FIGURES["diluted_shares_average"] is SHARE_COUNT
    assert len(picked) == 30 and len(set(picked + DRAWN)) == 35
    assert {"Netflix", "Apple", "Berkshire Hathaway", "McDonald's"} <= {
        company.name for company in picked
    }


def test_it_is_a_count_of_a_period_and_no_amount_of_money() -> None:
    """The one figure of the trial that is read in shares, and never added or subtracted."""
    assert SHARE_COUNT.is_a_count and SHARE_COUNT.of_a_period
    assert not NET_INCOME.is_a_count
    assert [spec.key for spec in FIGURES.values() if spec.is_a_count] == ["diluted_shares_average"]


@pytest.mark.parametrize(
    ("text", "average", "diluted", "basic"),
    [
        (f"diluted (in shares) {DILUTED}", True, True, False),
        (f"basic (in shares) {BASIC}", True, False, True),
        (f"basic and diluted (in shares) {BOTH}", True, True, False),
        # A statement calls the line what it likes: the standard tag says it.
        (f"shares used in diluted per share calculations {DILUTED}", True, True, False),
        (f"common and dilutive potential shares {DILUTED}", True, True, False),
        (
            "average equivalent class a shares outstanding alpha:averageequivalentclassa",
            True,
            False,
            False,
        ),
        (
            "weighted average shares, assuming dilution alpha:sharesassumingdilution",
            True,
            True,
            False,
        ),
        # What is added to the basic count, and what is left out of it.
        (
            "dilutive effect of stock options "
            "us-gaap:incrementalcommonsharesattributabletosharebasedpaymentarrangements",
            False,
            False,
            False,
        ),
        (
            "antidilutive shares excluded "
            "us-gaap:antidilutivesecuritiesexcludedfromcomputationofearningspershareamount",
            False,
            False,
            False,
        ),
        (
            "weighted average adjustment "
            "us-gaap:weightedaveragenumberdilutedsharesoutstandingadjustment",
            False,
            False,
            False,
        ),
        ("options granted, weighted average alpha:optionsgranted", False, False, False),
        (
            "common stock, shares outstanding us-gaap:commonstocksharesoutstanding",
            False,
            False,
            False,
        ),
    ],
)
def test_an_average_is_told_by_its_name(
    text: str, average: bool, diluted: bool, basic: bool
) -> None:
    """The diluted average, the basic one, and what only speaks of them."""
    text = text.lower()

    assert speaks_of_an_average(text) is average
    assert is_diluted(text) is diluted
    assert is_basic(text) is basic


def test_the_diluted_average_is_kept_and_read_as_stated(steady: CompanyFilings) -> None:
    """Three quarters and the year as their reports state them; nothing worked out.

    The six and nine months state seven shares more, and are passed over.
    The fourth quarter is inside its year, and there are no twelve months.
    """
    judgement = _judge(steady, _row(DILUTED))

    assert judgement.kept
    assert _years(judgement) == {2025: 104 * _M}
    assert _quarters(judgement) == [103 * _M, 104 * _M, 105 * _M, None]
    assert judgement.periods is not None
    assert judgement.periods.quarters[3].state is DayState.JOINED
    assert judgement.periods.twelve_months is None
    assert all(each.made is Made.PRINTED for each in judgement.periods.years)


def test_the_opening_shows_numbers_of_shares_and_no_money(steady: CompanyFilings) -> None:
    """The company's reports are read in shares: its revenue is not among the tags."""
    desk = desk_of(steady, (SHARE_COUNT,)).for_figure(SHARE_COUNT)

    opening = _opening(SHARE_COUNT, desk, MAX_TURNS)

    assert "THE LINES OF THE INCOME STATEMENTS THAT ARE AN AVERAGE NUMBER OF SHARES" in opening
    assert f"Diluted (in shares) | {DILUTED} | income statement | 104" in opening
    assert f"Basic (in shares) | {BASIC} | income statement | 101" in opening
    assert REVENUE not in opening
    # Each quarter as stated, and a dash for the fourth.
    assert f"{DILUTED} | income statement | 103 | 104 | 105 | -" in opening


def test_a_desk_without_the_share_count_has_no_layout_in_shares(steady: CompanyFilings) -> None:
    """A conversation on money is shown no number of shares."""
    desk = desk_of(steady, (NET_INCOME,))

    assert desk.counted is None and desk.for_figure(NET_INCOME) is desk
    assert all(tag.tag == REVENUE for tag in desk.tags)
    with pytest.raises(Poc2Error, match="not laid out for share count"):
        desk.for_figure(SHARE_COUNT)


def test_the_basic_average_is_refused_where_a_diluted_one_is_stated(steady: CompanyFilings) -> None:
    """The figure is the diluted one."""
    judgement = _judge(steady, _row(BASIC))

    assert not judgement.kept
    assert any("a basic average" in each and BASIC in each for each in judgement.refusals)


def test_one_average_called_basic_is_the_figure_where_no_diluted_one_is_stated(
    poc2_counter: MakeCounter,
) -> None:
    """A statement that prints one average prints the figure."""
    filings = poc2_counter({2025: {BASIC: (101 * _M,) * 4}}, labels=_LABELS)

    judgement = _judge(filings, _row(BASIC))

    assert judgement.kept and _years(judgement) == {2025: 101 * _M}


def test_one_line_for_basic_and_diluted_is_read_in_a_year_of_loss(
    poc2_counter: MakeCounter,
) -> None:
    """A report states one or the other for a period, so one line of the answer names both."""
    filings = poc2_counter(
        {
            2024: {BOTH: (90 * _M,) * 4, DILUTED: (None,) * 4},
            2025: {DILUTED: (104 * _M,) * 4, BASIC: (101 * _M,) * 4},
        },
        labels=_LABELS,
    )

    judgement = _judge(filings, _row(DILUTED, BOTH))

    assert judgement.kept
    assert _years(judgement) == {2024: 90 * _M, 2025: 104 * _M}


def test_one_count_a_report_states_under_two_tags_is_read_once(
    poc2_counter: MakeCounter,
) -> None:
    """A year of loss tagged as the one line for both averages and as the diluted one too."""
    filings = poc2_counter(
        {2025: {BOTH: (90 * _M,) * 4, DILUTED: (90 * _M,) * 4, BASIC: (90 * _M,) * 4}},
        labels=_LABELS,
    )

    judgement = _judge(filings, _row(DILUTED, BOTH))

    assert judgement.kept and not _keys(judgement)
    assert _years(judgement) == {2025: 90 * _M}
    assert judgement.periods is not None
    assert [len(each.parts) for each in judgement.periods.years] == [1]


def test_a_note_s_line_under_a_standard_tag_is_the_figure_and_one_of_the_company_s_own_is_asked(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """Many companies print the average in a note only."""
    year = (date(2025, 1, 1), date(2025, 12, 31))

    def in_a_note(tag: str) -> CompanyFilings:
        report = poc_report("10-K", date(2026, 2, 1), {year: {REVENUE: 400}}, labels=_LABELS)
        # The count is stated by the report and stands on no statement of it.
        printed = report.printed
        noted = replace(
            printed.report,
            instance=replace(
                printed.report.instance,
                facts=(*printed.report.instance.facts, Fact(tag, *year, SHARES, 104 * _M, 1, None)),
            ),
        )
        return poc_filings([as_read(replace(printed, report=noted), "Alpha")])

    standard = _judge(in_a_note(DILUTED), _row(DILUTED))
    own = _judge(in_a_note(CLASS_A), _row(CLASS_A))

    assert standard.kept and not _keys(standard)
    assert _years(standard) == {2025: 104 * _M}
    assert _keys(own) == [f"outside:{CLASS_A}"]


def test_a_quarter_no_report_counts_shares_for_is_no_gap(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """A quarter's end is wanted where money is stated to it; shares may never be.

    The quarterly report prints its revenue for the first quarter and no
    number of shares: the quarter is inside its year, as the fourth is. A
    quarter whose shares a report does count, under a tag the answer does
    not name, is still an unfinished answer.
    """
    year = (date(2025, 1, 1), date(2025, 12, 31))
    first = (date(2025, 1, 1), date(2025, 3, 31))
    yearly = poc_report(
        "10-K",
        date(2026, 2, 1),
        {year: {REVENUE: 400}},
        labels=_LABELS,
        counts={year: {DILUTED: 104 * _M}},
    )

    def quarterly(counts: Mapping[str, int]) -> Report:
        return poc_report(
            "10-Q",
            date(2025, 5, 1),
            {first: {REVENUE: 100}},
            labels=_LABELS,
            counts={first: counts},
        )

    never_counted = _judge(poc_filings([quarterly({}), yearly]), _row(DILUTED))
    under_another_tag = _judge(poc_filings([quarterly({BASIC: 101 * _M}), yearly]), _row(DILUTED))

    assert never_counted.kept and never_counted.periods is not None
    assert [each.state for each in never_counted.periods.quarters] == [DayState.JOINED] * 2
    assert any("No amount for the quarters" in each for each in under_another_tag.refusals)


def test_another_report_s_statement_of_a_period_is_no_second_line(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """A year of loss stated under the one tag, and again under the diluted one a year later."""

    def year(number: int) -> tuple[date, date]:
        return date(number, 1, 1), date(number, 12, 31)

    first = poc_report(
        "10-K",
        date(2025, 2, 1),
        {year(2024): {REVENUE: 400}},
        labels=_LABELS,
        counts={year(2024): {BOTH: 90 * _M}},
    )
    second = poc_report(
        "10-K",
        date(2026, 2, 1),
        {year(2024): {REVENUE: 400}, year(2025): {REVENUE: 400}},
        labels=_LABELS,
        counts={year(2024): {DILUTED: 91 * _M}, year(2025): {DILUTED: 104 * _M}},
    )

    judgement = _judge(poc_filings([first, second]), _row(DILUTED, BOTH))

    assert judgement.kept and not _keys(judgement)
    assert _years(judgement) == {2024: 91 * _M, 2025: 104 * _M}


def test_two_counts_added_in_one_period_are_asked_about(poc2_counter: MakeCounter) -> None:
    """The equivalent of one class and of another count the same shares twice."""
    filings = poc2_counter(
        {2025: {CLASS_A: (2 * _M,) * 4, CLASS_B: (3000 * _M,) * 4}}, labels=_LABELS
    )

    asked = _judge(filings, _row(CLASS_A, CLASS_B))
    key = f"two:{CLASS_A}+{CLASS_B}"

    assert not asked.kept and key in _keys(asked)
    assert _judge(filings, _row(CLASS_A, CLASS_B), reasons={key: "two classes"}).kept
    assert _judge(filings, _row(CLASS_A)).kept


def test_a_diluted_average_the_answer_leaves_beside_the_line_it_reads_is_asked_about(
    poc2_counter: MakeCounter,
) -> None:
    """Another diluted line of the statement, with another count."""
    filings = poc2_counter(
        {2025: {DILUTED: (104 * _M,) * 4, CLASS_A: (2 * _M,) * 4}},
        labels=_LABELS | {CLASS_A: "Diluted, Class A (in shares)"},
    )

    judgement = _judge(filings, _row(CLASS_A))

    assert _keys(judgement) == [f"beside:{DILUTED}"]
    assert not _keys(_judge(filings, _row(DILUTED)))[1:]


def test_none_is_refused(steady: CompanyFilings) -> None:
    """Every company has shares."""
    none = AgentRow(_FIGURE, RowKind.NOT_PRINTED, ())

    judgement = _judge(steady, none)

    assert any("Every company has shares" in each for each in judgement.refusals)


def test_a_year_no_line_states_is_refused_until_it_is_said_not_stated(
    poc2_counter: MakeCounter,
) -> None:
    """A period without a count and without a word is an unfinished answer."""
    filings = poc2_counter(
        {2024: {BASIC: (98 * _M,) * 4}, 2025: {DILUTED: (104 * _M,) * 4}}, labels=_LABELS
    )

    left_empty = _judge(filings, _row(DILUTED))
    said = _judge(
        filings,
        _row(DILUTED),
        not_stated=[
            NotStated(day, "no report")
            for day in (date(2024, 3, 31), date(2024, 6, 30), date(2024, 9, 30), date(2024, 12, 31))
        ],
    )

    assert any("No amount for" in each for each in left_empty.refusals)
    assert said.kept and _years(said) == {2024: None, 2025: 104 * _M}


def test_the_counts_stand_on_the_basis_of_the_newest_report(split: CompanyFilings) -> None:
    """A split of two for one and a report a million times off (ADR 0169)."""
    judgement = _judge(split, _row(DILUTED))

    assert judgement.kept
    assert _years(judgement) == {2023: 196 * _M, 2024: 200 * _M, 2025: 202 * _M, 2026: 205 * _M}
    assert judgement.periods is not None
    times = {each.day.year: each.times for each in judgement.periods.years}
    made = {each.day.year: each.made for each in judgement.periods.years}
    # 2023 is stated last by the report of 2025, which is after the split:
    # nothing is multiplied. The three years of the newest report are.
    assert times == {2023: None, 2024: Fraction(_M), 2025: Fraction(_M), 2026: Fraction(_M)}
    assert made[2023] is Made.PRINTED and made[2026] is Made.WORKED_OUT
    # The quarters of 2023 are stated last by the reports of 2024, before it.
    assert _quarters(judgement)[:3] == [196 * _M] * 3
    assert judgement.periods.quarters[0].times == Fraction(2)
    assert judgement.periods.basis is not None
    assert [each.ratio for each in judgement.periods.basis.splits] == [Fraction(2)]


def test_what_a_count_was_multiplied_by_is_shown_and_written(
    split: CompanyFilings, tmp_path: Path
) -> None:
    """To the agent beside the period, and in the file's column of reasons."""
    answer = Answer(SHARE_COUNT, (_row(DILUTED),))
    desk = desk_of(split, (SHARE_COUNT,)).for_figure(SHARE_COUNT)
    judgement = desk.judge(answer, {}, Pages())
    outcome = FigureOutcome(SHARE_COUNT, Verdict.KEPT, answer, {}, judgement)

    files = write_run(
        tmp_path / "run", [SHARE_COUNT], [CompanyWorked(split.company, (), None, (outcome,))]
    )

    written = files.days["diluted_shares_average"].read_text(encoding="utf-8").splitlines()[1:]
    by_period = {(row.split(",")[2], row.split(",")[4]): row for row in written}
    assert "2 times what the report states" in by_period[("quarter", "2023-03-31")]
    assert '"1,000,000 times what the report states' in by_period[("fiscal_year", "2026-12-31")]
    assert "times" not in by_period[("fiscal_year", "2023-12-31")]
    assert ",196000000," in by_period[("quarter", "2023-03-31")]


def test_a_tiny_count_is_shown_whole_and_not_as_no_million(split: CompanyFilings) -> None:
    """A report that states 205 million shares as 205 is seen for what it is."""
    desk = desk_of(split, (SHARE_COUNT,)).for_figure(SHARE_COUNT)

    opening = _opening(SHARE_COUNT, desk, MAX_TURNS)

    assert "| 196 | 200 shares | 202 shares | 205 shares" in opening


def test_a_year_far_from_the_year_before_is_asked_about(poc2_counter: MakeCounter) -> None:
    """Twice the shares, and the newer reports state the older year as it was: no split."""
    filings = poc2_counter({2024: _steady(100, 98), 2025: _steady(200, 196)}, labels=_LABELS)

    asked = _judge(filings, _row(DILUTED))

    assert _keys(asked) == ["jump:2025-12-31"]
    assert _years(asked) == {2024: 100 * _M, 2025: 200 * _M}
    assert _judge(filings, _row(DILUTED), reasons={"jump:2025-12-31": "a takeover"}).kept


def test_a_report_whose_ratios_are_not_one_number_is_asked_about(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """One year stated again as it was and the other a fifth higher: code takes no ratio."""

    def year(number: int) -> tuple[date, date]:
        return date(number, 1, 1), date(number, 12, 31)

    def yearly(filed: int, counts: Mapping[int, int]) -> Report:
        return poc_report(
            "10-K",
            date(filed, 2, 1),
            {year(number): {REVENUE: 100} for number in counts},
            labels=_LABELS,
            counts={year(number): {DILUTED: shares * _M} for number, shares in counts.items()},
        )

    filings = poc_filings(
        [yearly(2025, {2023: 100, 2024: 100}), yearly(2026, {2023: 100, 2024: 120, 2025: 121})]
    )

    judgement = _judge(filings, _row(DILUTED))

    (key,) = (key for key in _keys(judgement) if key.startswith("basis:"))
    assert key == f"basis:{filings.reports[-1].printed.report.filing}"
    assert _years(judgement) == {2023: 100 * _M, 2024: 120 * _M, 2025: 121 * _M}


def test_a_conversation_is_mended(
    tmp_path: Path, steady: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer names the basic average, and is told to name the diluted one."""
    sent: list[str] = []
    opened: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        opened.append(opening)
        if not isinstance(told, str):
            sent.append(told[0].text)
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": BASIC if turn == 1 else DILUTED, "sign": "+", "part": ""}],
                    "since": "",
                    "until": "",
                }
            ],
            "page_amounts": [],
            "not_stated": [],
            "reasons": [],
            "reason": "the foot of the income statement",
        }
        return Reply("", (ToolCall("call", SUBMIT, answer),), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))
    desk = desk_of(steady, (SHARE_COUNT,)).for_figure(SHARE_COUNT)

    outcome = work_figure(SHARE_COUNT, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert "a basic average" in sent[0]
    assert REVENUE not in opened[0]
    assert outcome.judgement is not None and _years(outcome.judgement) == {2025: 104 * _M}
