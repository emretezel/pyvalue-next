"""Tests for pretax income, the line the income tax is taken from (ADR 0146).

Its description (``pyvalue.poc2.pretax_income``), its opening, its doubts
(``pyvalue.poc2.pretax_income_doubts``) and a conversation on it with a
scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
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
from pyvalue.poc2.operating_profit import OPERATING_PROFIT
from pyvalue.poc2.pretax_income import PRETAX_INCOME, is_the_companys_pretax_income
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer, Made
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure

_BEFORE_TAX: str = "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
PRETAX: str = f"{_BEFORE_TAX}ExtraordinaryItemsNoncontrollingInterest"
BEFORE_EQUITY: str = f"{_BEFORE_TAX}MinorityInterestAndIncomeLossFromEquityMethodInvestments"
DOMESTIC: str = f"{_BEFORE_TAX}Domestic"
FOREIGN: str = f"{_BEFORE_TAX}Foreign"
# PayPal's tag for its income before income taxes since 2022.
MISNAMED: str = "us-gaap:IncomeLossAttributableToParent"
EQUITY_EARNINGS: str = "us-gaap:IncomeLossFromEquityMethodInvestments"
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
NET: str = "us-gaap:ProfitLoss"
OPERATING: str = "us-gaap:OperatingIncomeLoss"

type Period = tuple[date, date]
type MakeEarner = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    PRETAX: "Income before income taxes",
    BEFORE_EQUITY: "Income before income taxes and equity earnings",
    DOMESTIC: "Income (Loss) from Continuing Operations before Income Taxes, Domestic",
    FOREIGN: "Income (Loss) from Continuing Operations before Income Taxes, Foreign",
    MISNAMED: "Income before income taxes",
    EQUITY_EARNINGS: "Equity earnings",
    TAX: "Income tax expense",
    NET: "Net income",
    OPERATING: "Operating income",
}


def _row(*tags: str, since: date | None = None, until: date | None = None) -> AgentRow:
    terms = tuple(Term(tag, 1) for tag in tags)
    return AgentRow(PRETAX_INCOME.figure, RowKind.READ_ANY, terms, since=since, until=until)


def _judge(
    filings: CompanyFilings,
    *rows: AgentRow,
    reasons: Mapping[str, str] | None = None,
    spec: FigureSpec = PRETAX_INCOME,
) -> Judgement:
    desk = desk_of(filings, (spec,))
    return desk.judge(Answer(spec, rows), reasons or {}, Pages())


def _values(judgement: Judgement) -> set[int | None]:
    assert judgement.periods is not None
    return {each.value for each in judgement.periods.quarters}


@pytest.fixture
def equity_above(poc2_earner: MakeEarner) -> CompanyFilings:
    """Berkshire Hathaway's form: 90, equity earnings of 10, 100 before a tax of 20."""
    return poc2_earner(
        {
            2025: {
                BEFORE_EQUITY: (90,) * 4,
                EQUITY_EARNINGS: (10,) * 4,
                PRETAX: (100,) * 4,
                TAX: (20,) * 4,
                NET: (80,) * 4,
            }
        },
        labels=_LABELS,
        sums={NET: (PRETAX, f"-{TAX}"), PRETAX: (BEFORE_EQUITY, EQUITY_EARNINGS)},
    )


@pytest.fixture
def equity_below(poc2_earner: MakeEarner) -> CompanyFilings:
    """Sempra's form: 90 before a tax of 20, equity earnings of 10 below it, and a note's 100."""
    return poc2_earner(
        {
            2025: {
                BEFORE_EQUITY: (90,) * 4,
                TAX: (20,) * 4,
                EQUITY_EARNINGS: (10,) * 4,
                NET: (80,) * 4,
            }
        },
        notes={2025: {PRETAX: (100,) * 4}},
        labels=_LABELS,
        sums={NET: (BEFORE_EQUITY, f"-{TAX}", EQUITY_EARNINGS)},
    )


def test_the_words_on_pretax_income_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(PRETAX_INCOME)
        ],
        sort_keys=True,
    )

    assert PRETAX_INCOME.version == "3"
    assert (
        hashlib.sha256(PRETAX_INCOME.system.encode()).hexdigest()
        == "cd1b2d8b10ad8c5fb065db4478788db6559b08e09ca9528165e71b6c2dd9086b"
    )
    assert (
        hashlib.sha256(told.encode()).hexdigest()
        == "09a2282442958b2423506dd843d5d17eace8476afc37449de9ab06776b21cdbd"
    )


def test_it_is_a_figure_a_run_can_ask_for_on_twenty_four_companies() -> None:
    """Operating profit's, with Berkshire Hathaway and Kimberly-Clark."""
    picked = picked_for(["pretax_income"])
    added = set(picked) - set(picked_for(["operating_income"]))

    assert FIGURES["pretax_income"] is PRETAX_INCOME and PRETAX_INCOME.of_a_period
    assert len(picked) == 19 and len(set(picked + DRAWN)) == 24
    assert {company.name for company in added} == {"Berkshire Hathaway", "Kimberly-Clark"}


@pytest.mark.parametrize(
    ("name", "whole"),
    [
        (f"income before income taxes {MISNAMED.lower()}", True),
        # PulteGroup tags the whole as the domestic part.
        (f"income before income taxes {DOMESTIC.lower()}", True),
        (f"{_LABELS[DOMESTIC].lower()} {DOMESTIC.lower()}", False),
        (f"{_LABELS[FOREIGN].lower()} {FOREIGN.lower()}", False),
        ("net income us-gaap:netincomeloss", False),
    ],
)
def test_the_printed_name_tells_the_whole_companys_line(name: str, whole: bool) -> None:
    """And not the tag, which may speak of something else."""
    assert is_the_companys_pretax_income(name) is whole


def test_the_opening_shows_the_statements_lines_and_then_the_notes(
    equity_below: CompanyFilings,
) -> None:
    """Quarters and years, and no line that cannot be the figure."""
    desk = desk_of(equity_below, (PRETAX_INCOME,))
    flows = desk.flows_of(PRETAX_INCOME)

    opening = period_opening(
        PRETAX_INCOME, desk.filings, flows.lines, flows.calendar, desk.tags, 12
    )

    tables, _, every_tag = opening.partition(TAGS_HEAD)
    first, more = tables.split("MORE LINES THAT CAN BE")
    assert f"| {BEFORE_EQUITY} | income statement | 90 | 90 | 90 | 90" in first
    assert PRETAX not in first and f"| {PRETAX} | note only | 100 | 100" in more
    # The tax can be no pretax income: no table shows it, and the list does.
    assert TAX not in tables and f"| {TAX} | period |" in every_tag


def test_the_line_after_equity_earnings_is_read_where_the_tax_is_taken_from_it(
    equity_above: CompanyFilings,
) -> None:
    """Berkshire Hathaway: 100, and not the 90 before its equity earnings."""
    right = _judge(equity_above, _row(PRETAX))
    wrong = _judge(equity_above, _row(BEFORE_EQUITY))

    assert right.kept and right.doubts == () and _values(right) == {100_000_000}
    (refusal,) = wrong.refusals
    assert "takes the income tax from there" in refusal and PRETAX in refusal


@pytest.mark.regression
def test_an_operating_profit_may_be_worked_out_from_the_line_after_equity_earnings(
    equity_above: CompanyFilings,
) -> None:
    """The check on a note's pretax income refused the statement's own line there."""
    row = AgentRow(OPERATING_PROFIT.figure, RowKind.READ_ANY, (Term(PRETAX, 1),))

    assert not _judge(equity_above, row, spec=OPERATING_PROFIT).refusals


def test_a_note_that_takes_equity_earnings_in_is_refused(equity_below: CompanyFilings) -> None:
    """Sempra: 90, though the note's 100 leads to the same net income."""
    assert _judge(equity_below, _row(BEFORE_EQUITY)).kept
    assert any(BEFORE_EQUITY in each for each in _judge(equity_below, _row(PRETAX)).refusals)


def test_a_sum_that_is_not_the_companys_says_nothing(poc2_earner: MakeEarner) -> None:
    """A subsidiary in the same report takes its tax from the note's tag: 100 less 20 is not 75."""
    filings = poc2_earner(
        {2025: {BEFORE_EQUITY: (90,) * 4, TAX: (20,) * 4, NET: (75,) * 4}},
        notes={2025: {PRETAX: (100,) * 4}},
        labels=_LABELS,
        sums={NET: (PRETAX, f"-{TAX}")},
    )

    assert _judge(filings, _row(BEFORE_EQUITY)).kept
    # The statement prints another amount than the note, which is told without a sum.
    (refusal,) = _judge(filings, _row(PRETAX)).refusals
    assert "prints another line for it" in refusal


def test_a_tag_that_speaks_of_something_else_is_read_by_its_printed_name(
    poc2_earner: MakeEarner,
) -> None:
    """PayPal changed to a tag of net income: both are named, and each year states one."""
    after: dict[str, tuple[int, ...]] = {TAX: (20,) * 4, NET: (80,) * 4}
    filings = poc2_earner(
        {2024: {PRETAX: (100,) * 4, **after}, 2025: {MISNAMED: (100,) * 4, **after}},
        labels=_LABELS,
        sums={NET: (PRETAX, MISNAMED, f"-{TAX}")},
    )

    judgement = _judge(filings, _row(PRETAX, MISNAMED))

    assert judgement.kept and judgement.doubts == () and _values(judgement) == {100_000_000}
    assert judgement.periods is not None
    assert {each.made for each in judgement.periods.years} == {Made.PRINTED}


@pytest.mark.regression
def test_the_domestic_and_the_foreign_part_are_not_one_amount(poc2_earner: MakeEarner) -> None:
    """Where no line of the whole is stated the two are added: 60 and 40 are 100."""
    filings = poc2_earner(
        {2025: {OPERATING: (110,) * 4}},
        notes={2025: {DOMESTIC: (60,) * 4, FOREIGN: (40,) * 4}},
        labels=_LABELS,
    )
    reasons = {f"outside:{tag}": "no line of the whole" for tag in (DOMESTIC, FOREIGN)}

    judgement = _judge(filings, _row(DOMESTIC, FOREIGN), reasons=reasons)

    assert judgement.kept and _values(judgement) == {100_000_000}
    assert judgement.periods is not None
    assert judgement.periods.years[0].made is Made.WORKED_OUT


def test_one_income_under_two_tags_is_refused(poc2_earner: MakeEarner) -> None:
    """The year states it under one tag on the statement and another in the note: 200 for 100."""
    filings = poc2_earner(
        {2025: {PRETAX: (100,) * 4}}, yearly={2025: {BEFORE_EQUITY: 400}}, labels=_LABELS
    )

    refusals = _judge(filings, _row(PRETAX, BEFORE_EQUITY)).refusals

    assert any("one amount under two tags" in each for each in refusals)


@pytest.mark.regression
def test_a_quarter_worked_out_of_a_restated_half_year_is_not_held_against_older_reports(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """Kimberly-Clark's first quarter of 2024: 64 as restated, 78 in the report of the time.

    The later report states the second quarter and the half year without the
    business that was sold, under another tag. The quarter between them was
    refused, though it is right (the run `pt-picked-1`).
    """
    sums = {NET: (PRETAX, BEFORE_EQUITY, f"-{TAX}")}

    def report(form: str, filed_on: date, tag: str, amounts: Mapping[Period, int]) -> Report:
        columns = {
            period: {tag: amount, TAX: 10, NET: amount - 10} for period, amount in amounts.items()
        }
        return poc_report(form, filed_on, columns, labels=_LABELS, sums=sums)

    def period(year: int, first: tuple[int, int], last: tuple[int, int]) -> Period:
        return date(year, *first), date(year, *last)

    start, spring, june = (1, 1), (4, 1), (6, 30)
    year_end = (12, 31)
    filings = poc_filings(
        [
            report("10-Q", date(2024, 5, 1), PRETAX, {period(2024, start, (3, 31)): 78}),
            report(
                "10-Q",
                date(2025, 8, 1),
                BEFORE_EQUITY,
                {
                    period(2024, start, june): 110,
                    period(2024, spring, june): 46,
                    period(2025, start, june): 107,
                    period(2025, spring, june): 51,
                },
            ),
            report(
                "10-K",
                date(2026, 2, 1),
                BEFORE_EQUITY,
                {period(2024, start, year_end): 240, period(2025, start, year_end): 205},
            ),
        ]
    )

    judgement = _judge(filings, _row(BEFORE_EQUITY))

    assert judgement.periods is not None
    by_day = {each.day: each.value for each in judgement.periods.quarters}
    assert by_day[date(2024, 3, 31)] == 64_000_000
    assert not judgement.refusals


@pytest.mark.regression
def test_a_year_restated_under_another_tag_is_read_from_the_latest_report(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """Kimberly-Clark's 2023: 160 in its report for 2025, 202 under the tag of older reports."""
    year = {each: (date(each, 1, 1), date(each, 12, 31)) for each in (2023, 2024)}
    sums = {NET: (PRETAX, BEFORE_EQUITY, f"-{TAX}")}
    old = poc_report(
        "10-K",
        date(2024, 2, 1),
        {year[2023]: {PRETAX: 202, TAX: 10, NET: 192}},
        labels=_LABELS,
        sums=sums,
    )
    new = poc_report(
        "10-K",
        date(2025, 2, 1),
        {
            year[2023]: {BEFORE_EQUITY: 160, TAX: 10, NET: 150},
            year[2024]: {BEFORE_EQUITY: 240, TAX: 10, NET: 230},
        },
        labels=_LABELS,
        sums=sums,
    )
    filings = poc_filings([old, new])

    split = _judge(
        filings, _row(PRETAX, until=date(2023, 12, 31)), _row(BEFORE_EQUITY, since=date(2024, 1, 1))
    )

    assert any("2023-12-31" in each and BEFORE_EQUITY in each for each in split.refusals)
    assert _judge(filings, _row(BEFORE_EQUITY)).kept


@pytest.mark.regression
def test_a_later_report_that_rounds_the_same_line_is_no_other_line(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """CoStar's quarter is 6.7 million, and 7 a year later: one amount, read as first stated."""
    first = (date(2024, 1, 1), date(2024, 3, 31))
    later = (date(2025, 1, 1), date(2025, 3, 31))
    whole = (date(2024, 1, 1), date(2024, 12, 31))

    def report(form: str, filed_on: date, amounts: Mapping[Period, int]) -> Report:
        columns = {
            period: {PRETAX: amount, TAX: 10, NET: amount - 10}
            for period, amount in amounts.items()
        }
        sums = {NET: (PRETAX, f"-{TAX}")}
        return poc_report(form, filed_on, columns, labels=_LABELS, sums=sums)

    in_millions = report("10-Q", date(2024, 5, 1), {first: 7})
    exact = {TAX: 10_000_000, PRETAX: 6_700_000, NET: -3_300_000}
    in_tenths = replace(
        in_millions,
        facts={
            key: replace(fact, value=exact[fact.tag], rounded_to=100_000)
            for key, fact in in_millions.facts.items()
        },
    )
    filings = poc_filings(
        [
            in_tenths,
            report("10-K", date(2025, 2, 1), {whole: 300}),
            report("10-Q", date(2025, 5, 1), {first: 7, later: 80}),
        ]
    )

    judgement = _judge(filings, _row(PRETAX))

    assert judgement.periods is not None
    assert judgement.periods.quarters[0].value == 6_700_000
    assert judgement.kept


def test_a_company_always_has_one(equity_below: CompanyFilings) -> None:
    """And what operating profit is told in that place is not said."""
    none = _judge(equity_below, AgentRow(PRETAX_INCOME.figure, RowKind.NOT_PRINTED, ()))

    (refusal,) = none.refusals
    assert "no pretax income" in refusal and "operating line" not in refusal


def test_a_conversation_is_mended(
    tmp_path: Path, equity_above: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer reads the line before equity earnings, and is told of the other."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        tag = BEFORE_EQUITY if turn == 1 else PRETAX
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": tag, "sign": "+", "part": ""}],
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
    desk = desk_of(equity_above, (PRETAX_INCOME,))

    outcome = work_figure(PRETAX_INCOME, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert PRETAX in sent[0]
