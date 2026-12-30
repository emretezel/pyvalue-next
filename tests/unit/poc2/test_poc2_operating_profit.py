"""Tests for operating profit, the second trial's first figure of a period (ADR 0145).

Its description (``pyvalue.poc2.operating_profit``), its opening, its doubts
(``pyvalue.poc2.operating_profit_doubts``), its file, and a conversation on it with a
scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.operating_profit import (
    OPERATING_PROFIT,
    speaks_of_interest,
    speaks_of_operating_profit,
    speaks_of_something_besides_interest,
)
from pyvalue.poc2.output import PERIODS_HEADER, write_run
from pyvalue.poc2.pretax_income import speaks_of_pretax_income
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer
from pyvalue.poc2.run import CompanyWorked
from pyvalue.poc2.score import READINGS_HEADER, Agreement, score_figure
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs, figure_tools
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure

LINE: str = "us-gaap:OperatingIncomeLoss"
PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
OTHER_PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "MinorityInterestAndIncomeLossFromEquityMethodInvestments"
)
EXPENSE: str = "us-gaap:InterestExpense"
INCOME: str = "us-gaap:InvestmentIncomeInterest"
OTHER_NET: str = "us-gaap:OtherNonoperatingIncomeExpense"
OWN_LINE: str = "alph:ProfitFromOperations"
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
NET: str = "us-gaap:ProfitLoss"

type MakeEarner = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    LINE: "Operating income",
    PRETAX: "Income before income taxes",
    OTHER_PRETAX: "Income before income taxes and equity earnings",
    EXPENSE: "Interest expense",
    INCOME: "Interest income",
    OTHER_NET: "Interest and other, net",
    OWN_LINE: "Profit from operations",
    TAX: "Income tax expense",
    NET: "Net income",
}


def _row(*terms: tuple[str, int], since: date | None = None, until: date | None = None) -> AgentRow:
    return AgentRow(
        OPERATING_PROFIT.figure,
        RowKind.READ_ANY,
        tuple(Term(tag, 1 if weight > 0 else -1) for tag, weight in terms),
        since=since,
        until=until,
    )


def _judge(
    filings: CompanyFilings, *rows: AgentRow, reasons: Mapping[str, str] | None = None
) -> Judgement:
    desk = desk_of(filings, (OPERATING_PROFIT,))
    return desk.judge(Answer(OPERATING_PROFIT, rows), reasons or {}, Pages())


def _keys(judgement: Judgement) -> set[str]:
    return {doubt.key for doubt in judgement.doubts}


@pytest.fixture
def prints_none(poc2_earner: MakeEarner) -> CompanyFilings:
    """No operating line: 90 before tax, 15 of interest paid, 5 earned; a note's segments 97."""
    years = (2024, 2025)
    return poc2_earner(
        {year: {PRETAX: (90,) * 4, EXPENSE: (15,) * 4, INCOME: (5,) * 4} for year in years},
        notes={year: {LINE: (97,) * 4} for year in years},
        labels=_LABELS,
    )


def test_the_words_on_operating_profit_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(OPERATING_PROFIT)
        ],
        sort_keys=True,
    )

    assert OPERATING_PROFIT.version == "5"
    assert (
        hashlib.sha256(OPERATING_PROFIT.system.encode()).hexdigest()
        == "875e79ade4b28861dc4b27131550380d35f0c7686994d99e7e3c3ff1d1d925d2"
    )
    assert (
        hashlib.sha256(told.encode()).hexdigest()
        == "5eb1cf9a245eae69486b9442385ba1cf5bd4520c630faef0634c99665cf16b83"
    )


def test_it_is_a_figure_a_run_can_ask_for_on_twenty_two_companies() -> None:
    """Equity's without the bank and the broker, with HCA and Chevron."""
    companies = picked_for(["operating_income"]) + DRAWN
    names = {company.name for company in companies}

    assert FIGURES["operating_income"] is OPERATING_PROFIT and OPERATING_PROFIT.of_a_period
    assert len(picked_for(["operating_income"])) == 17 and len(companies) == 22
    assert {"HCA Healthcare", "Chevron"} <= names
    assert not {"Northern Trust", "Charles Schwab"} & names


@pytest.mark.parametrize(
    ("name", "operating", "pretax", "interest"),
    [
        ("operating income us-gaap:operatingincomeloss", True, False, False),
        ("total income from operations", True, False, False),
        ("other nonoperating income us-gaap:othernonoperatingincomeexpense", False, False, False),
        ("income (loss) from discontinued operations", False, False, False),
        (f"earnings before income taxes {PRETAX.lower()}", False, True, False),
        (f"income before income taxes {OTHER_PRETAX.lower()}", False, True, False),
        ("equity in earnings us-gaap:incomelossfromequitymethodinvestments", False, False, False),
        ("interest expense us-gaap:interestexpense", False, False, True),
        ("interest income us-gaap:investmentincomeinterest", False, False, True),
        ("net income attributable to noncontrolling interests", False, False, False),
        ("investment income us-gaap:investmentincomenet", False, False, True),
        ("income from equity affiliates cvx:equitymethodinvestmentincome", False, False, False),
        ("cash paid for interest us-gaap:interestpaidnet", False, False, False),
    ],
)
def test_the_names_tell_the_lines(name: str, operating: bool, pretax: bool, interest: bool) -> None:
    """An operating profit, a profit before tax, an interest, or none of them."""
    assert speaks_of_operating_profit(name) is operating
    assert speaks_of_pretax_income(name) is pretax
    assert speaks_of_interest(name) is interest


def test_the_opening_shows_the_statements_lines_first_then_the_notes(
    prints_none: CompanyFilings,
) -> None:
    """Quarters and years apart, and each line told by where it stands."""
    desk = desk_of(prints_none, (OPERATING_PROFIT,))
    flows = desk.flows_of(OPERATING_PROFIT)

    opening = period_opening(
        OPERATING_PROFIT, desk.filings, flows.lines, flows.calendar, desk.tags, 12
    )

    first, more = opening.partition(TAGS_HEAD)[0].split("MORE LINES THAT CAN BE")
    assert "2 fiscal years" in first and "8 quarters" in first
    assert first.count(f"| {PRETAX} | income statement | 360 | 360") == 1
    assert f"| {EXPENSE} | income statement | 15 | 15 | 15 | 15" in first
    assert LINE not in first and f"| {LINE} | note only | 388 | 388" in more


def test_worked_out_where_no_line_is_printed_is_kept(prints_none: CompanyFilings) -> None:
    """90 + 15 - 5 is 100, and a segment total in a note is not asked about."""
    judgement = _judge(prints_none, _row((PRETAX, 1), (EXPENSE, 1), (INCOME, -1)))

    assert judgement.kept and judgement.doubts == ()
    assert judgement.periods is not None
    assert {each.value for each in judgement.periods.quarters} == {100_000_000}


def test_a_line_of_a_note_is_asked_about(prints_none: CompanyFilings) -> None:
    """Deere's operating income is the total of its segments: 97, and not 100."""
    judgement = _judge(prints_none, _row((LINE, 1)))
    answered = _judge(prints_none, _row((LINE, 1)), reasons={f"outside:{LINE}": "it is printed"})

    assert not judgement.kept and _keys(judgement) == {f"outside:{LINE}"}
    assert answered.kept


def test_a_printed_line_is_never_worked_out(poc2_earner: MakeEarner) -> None:
    """Coeur Mining: worked out until it began to print the line, and read from it after."""
    filings = poc2_earner(
        {
            2024: {PRETAX: (90,) * 4, EXPENSE: (15,) * 4},
            2025: {LINE: (97,) * 4, PRETAX: (90,) * 4, EXPENSE: (15,) * 4},
        },
        labels=_LABELS,
    )

    throughout = _judge(filings, _row((PRETAX, 1), (EXPENSE, 1)))
    split = _judge(
        filings,
        _row((PRETAX, 1), (EXPENSE, 1), until=date(2024, 12, 31)),
        _row((LINE, 1), since=date(2025, 1, 1)),
    )

    (refusal,) = throughout.refusals
    assert "prints an operating line" in refusal and "2025-12-31" in refusal
    assert "2024-12-31" not in refusal
    assert split.kept and split.doubts == ()


def test_the_companys_own_operating_line_is_asked_about(poc2_earner: MakeEarner) -> None:
    """A tag of its own cannot be told by a list, and is by its name."""
    filings = poc2_earner(
        {2025: {OWN_LINE: (97,) * 4, PRETAX: (90,) * 4, EXPENSE: (15,) * 4}}, labels=_LABELS
    )

    assert _keys(_judge(filings, _row((PRETAX, 1), (EXPENSE, 1)))) == {f"unnamed:{OWN_LINE}"}
    assert _judge(filings, _row((OWN_LINE, 1))).kept


def test_interest_has_to_be_taken_back_out(poc2_earner: MakeEarner) -> None:
    """By its tag's name, or by the report's own sums where they say what a line does."""
    plain = poc2_earner(
        {2025: {PRETAX: (90,) * 4, EXPENSE: (15,) * 4, INCOME: (5,) * 4}}, labels=_LABELS
    )
    own = "alph:InterestCharges"
    with_sums = poc2_earner(
        {2025: {PRETAX: (90,) * 4, own: (15,) * 4}},
        labels={**_LABELS, own: "Interest charges"},
        sums={PRETAX: (f"-{own}",)},
    )

    wrong = _judge(plain, _row((PRETAX, 1), (EXPENSE, -1), (INCOME, 1)))

    assert len([each for each in wrong.refusals if "its sign has to be" in each]) == 2
    assert _judge(plain, _row((PRETAX, 1), (EXPENSE, 1), (INCOME, -1))).kept
    assert _judge(with_sums, _row((PRETAX, 1), (own, -1))).refusals
    assert _judge(with_sums, _row((PRETAX, 1), (own, 1))).kept


@pytest.mark.regression
def test_one_income_under_two_tags_is_refused(poc2_earner: MakeEarner) -> None:
    """Intuit tags it one way on the statement and another in the note: 12,290 for 5,884."""
    filings = poc2_earner(
        {2025: {PRETAX: (90,) * 4, EXPENSE: (15,) * 4}},
        yearly={2025: {OTHER_PRETAX: 360}},
        labels=_LABELS,
    )

    judgement = _judge(filings, _row((PRETAX, 1), (OTHER_PRETAX, 1), (EXPENSE, 1)))

    assert any("one amount under two tags" in each for each in judgement.refusals)


def test_interest_income_stated_once_a_year_spoils_the_last_quarter(
    poc2_earner: MakeEarner,
) -> None:
    """20 for the year falls into the fourth quarter whole: 85 for 105."""
    filings = poc2_earner(
        {2025: {PRETAX: (90,) * 4, EXPENSE: (15,) * 4}},
        yearly={2025: {INCOME: 20}},
        labels=_LABELS,
    )

    judgement = _judge(filings, _row((PRETAX, 1), (EXPENSE, 1), (INCOME, -1)))

    assert judgement.periods is not None
    assert judgement.periods.quarters[-1].value == 85_000_000
    assert "uneven:2025-12-31" in _keys(judgement)
    assert _judge(filings, _row((PRETAX, 1), (EXPENSE, 1))).kept


def test_a_tag_that_changed_is_no_uneven_quarter(poc2_earner: MakeEarner) -> None:
    """The year states its income under another tag than the nine months: both have one."""
    filings = poc2_earner(
        {2025: {PRETAX: (90, 90, 90, None), EXPENSE: (15,) * 4}},
        yearly={2025: {OTHER_PRETAX: 360}},
        labels=_LABELS,
    )

    judgement = _judge(filings, _row((PRETAX, 1), (OTHER_PRETAX, 1), (EXPENSE, 1)))

    assert judgement.periods is not None
    assert judgement.periods.quarters[-1].value == 105_000_000
    assert not any(key.startswith(("uneven", "same")) for key in _keys(judgement))


def test_interest_alone_is_refused_and_income_alone_asked_about(poc2_earner: MakeEarner) -> None:
    """A tag of one of the two that changed between the years."""
    filings = poc2_earner(
        {
            2024: {OTHER_PRETAX: (90,) * 4, EXPENSE: (15,) * 4},
            2025: {PRETAX: (90,) * 4, "alph:InterestCost": (15,) * 4},
        },
        labels={**_LABELS, "alph:InterestCost": "Interest cost"},
    )

    judgement = _judge(filings, _row((PRETAX, 1), (EXPENSE, 1)))
    without = _judge(filings, _row((PRETAX, 1), (OTHER_PRETAX, 1), (EXPENSE, 1)))

    assert any("only interest is read" in each for each in judgement.refusals)
    assert (
        _keys(without) == {"bare:2025-03-31", "interest:alph:InterestCost"} and not without.refusals
    )


def test_the_standard_name_of_a_notes_interest_joins_nothing() -> None:
    """PulteGroup's "Interest expense, other" is interest, "Interest and other, net" is more."""
    assert not speaks_of_something_besides_interest("interest expense, other")
    assert speaks_of_something_besides_interest("interest and other, net")
    assert speaks_of_something_besides_interest("investment income")


def test_a_line_that_joins_interest_with_more_is_asked_about(poc2_earner: MakeEarner) -> None:
    """Interest and other, net."""
    filings = poc2_earner({2025: {PRETAX: (90,) * 4, OTHER_NET: (-10,) * 4}}, labels=_LABELS)

    assert f"mixed:{OTHER_NET}" in _keys(_judge(filings, _row((PRETAX, 1), (OTHER_NET, -1))))


def test_printed_interest_that_is_not_read_is_asked_about(prints_none: CompanyFilings) -> None:
    """Sempra's interest income, left out of an answer: 105 for 100."""
    judgement = _judge(prints_none, _row((PRETAX, 1), (EXPENSE, 1)))

    assert _keys(judgement) == {f"interest:{INCOME}"} and not judgement.refusals


@pytest.mark.regression
def test_a_pretax_income_of_a_note_is_refused_where_the_statement_prints_another(
    poc2_earner: MakeEarner,
) -> None:
    """Sempra's note adds its equity earnings to the line it prints: 3,218 for 2,598."""

    def company(in_note: int) -> CompanyFilings:
        return poc2_earner(
            {2025: {OTHER_PRETAX: (90,) * 4, EXPENSE: (15,) * 4}},
            notes={2025: {PRETAX: (in_note,) * 4}},
            labels=_LABELS,
        )

    def refusals(filings: CompanyFilings, pretax: str) -> tuple[str, ...]:
        return _judge(filings, _row((pretax, 1), (EXPENSE, 1))).refusals

    (refusal,) = refusals(company(110), PRETAX)
    assert "prints another line for it" in refusal and OTHER_PRETAX in refusal
    assert not refusals(company(110), OTHER_PRETAX)
    # One amount under two tags is the same line.
    assert not refusals(company(90), PRETAX)


@pytest.mark.regression
def test_a_year_restated_under_another_tag_is_stale_under_the_old_one(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """110 before tax in the report of the year, 90 two years on without a business sold.

    With 10 of interest the profit is 100, and 120 by the tag of the old
    report, which pretax income refuses and operating profit did not (ADR 0147).
    """
    year = {each: (date(each, 1, 1), date(each, 12, 31)) for each in (2023, 2024)}
    sums = {NET: (PRETAX, OTHER_PRETAX, f"-{TAX}")}
    old = poc_report(
        "10-K",
        date(2024, 2, 1),
        {year[2023]: {PRETAX: 110, EXPENSE: 10, TAX: 10, NET: 100}},
        labels=_LABELS,
        sums=sums,
    )
    new = poc_report(
        "10-K",
        date(2025, 2, 1),
        {
            year[2023]: {OTHER_PRETAX: 90, EXPENSE: 10, TAX: 10, NET: 80},
            year[2024]: {OTHER_PRETAX: 95, EXPENSE: 10, TAX: 10, NET: 85},
        },
        labels=_LABELS,
        sums=sums,
    )
    filings = poc_filings([old, new])

    stale = _judge(
        filings,
        _row((PRETAX, 1), (EXPENSE, 1), until=date(2023, 12, 31)),
        _row((OTHER_PRETAX, 1), (EXPENSE, 1), since=date(2024, 1, 1)),
    )
    right = _judge(filings, _row((OTHER_PRETAX, 1), (EXPENSE, 1)))

    assert stale.periods is not None and stale.periods.years[0].value == 120_000_000
    (refusal,) = stale.refusals
    assert "2023-12-31" in refusal and OTHER_PRETAX in refusal and "takes the income tax" in refusal
    assert right.periods is not None and right.periods.years[0].value == 100_000_000
    assert not right.refusals


def test_interest_too_small_to_matter_is_not_asked_about(poc2_earner: MakeEarner) -> None:
    """PulteGroup's interest is half a million of 2,500, and a note states it for years alone."""
    filings = poc2_earner(
        {2025: {PRETAX: (2500,) * 4}}, yearly={2025: {EXPENSE: 3}}, labels=_LABELS
    )

    judgement = _judge(filings, _row((PRETAX, 1), (EXPENSE, 1)))

    assert not any(key.startswith(("uneven", "bare")) for key in _keys(judgement))


def test_interest_stated_once_a_year_is_named_where_no_quarter_is_known(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """Sempra's 2017 and 2018 are years only: a yearly line spoils no quarter of them."""
    year = (date(2025, 1, 1), date(2025, 12, 31))
    lines = {PRETAX: 360, EXPENSE: 60, INCOME: 20}
    filings = poc_filings([poc_report("10-K", date(2026, 2, 1), {year: lines}, labels=_LABELS)])

    (doubt,) = _judge(filings, _row((PRETAX, 1), (EXPENSE, 1))).doubts

    assert doubt.key == f"interest:{INCOME}" and "spoils none: name it" in doubt.words
    assert _judge(filings, _row((PRETAX, 1), (EXPENSE, 1), (INCOME, -1))).kept


def test_what_is_never_an_answer_is_refused(prints_none: CompanyFilings) -> None:
    """No operating profit at all, a tag no report states, and years left without an amount."""
    none = _judge(prints_none, AgentRow(OPERATING_PROFIT.figure, RowKind.NOT_PRINTED, ()))
    unknown = _judge(prints_none, _row((PRETAX, 1), ("us-gaap:Nothing", 1)))
    half = _judge(prints_none, _row((PRETAX, 1), (EXPENSE, 1), since=date(2025, 1, 1)))

    assert any("has one or a loss" in " ".join(each.split()) for each in none.refusals)
    assert any("No report states us-gaap:Nothing" in each for each in unknown.refusals)
    assert any("No amount for the fiscal years that end on 2024-12-31" in e for e in half.refusals)


def test_the_tools_speak_of_quarters_and_years(prints_none: CompanyFilings) -> None:
    """The lines, one line over time, and a search through every line."""
    desk = desk_of(prints_none, (OPERATING_PROFIT,))
    tools = figure_tools(OPERATING_PROFIT, desk, Pages())

    listed = tools["list_lines"]({"words": ""}).text
    over_time = tools["show_lines_over_time"]({"lines": LINE}).text

    assert PRETAX in listed and "us-gaap:Revenues" in listed
    assert "by quarter" in over_time and "by fiscal year" in over_time
    assert "| 97 | 97 | 97 | 97" in over_time


def test_a_conversation_is_mended_and_its_file_scored(
    tmp_path: Path, poc2_earner: MakeEarner, scripted: Scripted
) -> None:
    """Pretax income alone is refused where a line is printed; a year is not its last quarter."""
    filings = poc2_earner(
        {2025: {LINE: (20, 25, 25, 27), PRETAX: (18, 23, 23, 25)}}, labels=_LABELS
    )
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": PRETAX if turn == 1 else LINE, "sign": "+", "part": ""}],
                    "since": "",
                    "until": "",
                }
            ],
            "page_amounts": [],
            "not_stated": [],
            "reasons": [],
            "reason": "the income statement",
        }
        return Reply("", (ToolCall("call", SUBMIT, answer),), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))
    desk = desk_of(filings, (OPERATING_PROFIT,))

    outcome = work_figure(OPERATING_PROFIT, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert "prints an operating line" in sent[0]

    files = write_run(
        tmp_path / "run", [OPERATING_PROFIT], [CompanyWorked(filings.company, (), None, (outcome,))]
    )
    written = files.days["operating_income"].read_text(encoding="utf-8").splitlines()
    assert written[0] == ",".join(PERIODS_HEADER)
    assert [row.split(",")[2:8] for row in written[1:]] == [
        ["quarter", "2025-01-01", "2025-03-31", "read", "printed", "20000000"],
        ["quarter", "2025-04-01", "2025-06-30", "read", "printed", "25000000"],
        ["quarter", "2025-07-01", "2025-09-30", "read", "printed", "25000000"],
        ["quarter", "2025-10-01", "2025-12-31", "read", "printed", "27000000"],
        ["fiscal_year", "2025-01-01", "2025-12-31", "read", "printed", "97000000"],
        ["twelve_months", "2025-01-01", "2025-12-31", "read", "printed", "97000000"],
    ]

    readings = tmp_path / "readings.csv"
    head = ["Alpha", filings.company.number, "operating_income"]
    rows = [
        [*head, kind, first, "2025-12-31", "amount", amount, "Operating income", "", "", ""]
        for kind, first, amount in (
            ("quarter", "2025-10-01", "27000000"),
            ("fiscal_year", "2025-01-01", "97000000"),
            ("quarter", "2025-10-01", "97000000"),
        )
    ]
    readings.write_text(
        "\n".join(",".join(row) for row in [list(READINGS_HEADER), *rows]) + "\n", encoding="utf-8"
    )
    scored = score_figure("operating_income", readings, tmp_path / "run")
    assert [each.verdict for each in scored] == [
        Agreement.AGREES,
        Agreement.AGREES,
        Agreement.DIFFERS,
    ]
