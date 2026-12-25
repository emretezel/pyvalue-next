"""Tests for the agent's ``tools``, ``answer_form``, ``views`` and ``prompt``: what it may ask.

The company is Alpha Corp, made up by hand (``tests/conftest.py``): its
capital expenditure is under a standard tag in 2024 and under a tag of its
own in 2025.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from pyvalue.poc.agent.answer_form import parse_amounts, parse_rows, text_of, whole_of
from pyvalue.poc.agent.conversation import ToolSpec
from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc.agent.prompt import MEANINGS, PROMPT_VERSION, SYSTEM, brief
from pyvalue.poc.agent.tools import (
    READ_PAGE,
    SEARCH_LINES,
    SEARCH_PAGES,
    SHOW_HISTORY,
    SHOW_STATEMENT,
    SHOW_SUM,
    SPECS,
    SUBMIT,
    TRY_ROWS,
    Desk,
    looking_tools,
    reading_tools,
)
from pyvalue.poc.agent.views import millions, sum_history
from pyvalue.poc.cases import cases
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping, Term, packaged_plain_mapping
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.poc.pipeline import checked
from pyvalue.poc.screen import needs
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]
type PocYear = Callable[..., list[Report]]

_REVENUE: str = "us-gaap:Revenues"
_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
_OWN_CAPEX: str = "alph:PurchasesOfEquipment"
_INTEREST: str = "us-gaap:InterestExpense"
_LABELS: Mapping[str, str] = {
    _REVENUE: "Net sales",
    _CAPEX: "Purchases of property and equipment",
    _OWN_CAPEX: "Purchases of equipment and software",
}
_FILING_2025: str = "0001001001-26-020100"


@pytest.fixture
def desk(poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping) -> Desk:
    """Return the case of Alpha's capital expenditure, absent from 2025."""
    filings = poc_filings(
        [
            poc_report(
                "10-K",
                date(2025, 2, 1),
                {(date(2024, 1, 1), date(2024, 12, 31)): {_REVENUE: 400, _CAPEX: 20}},
                labels=_LABELS,
            ),
            poc_report(
                "10-K",
                date(2026, 2, 1),
                {(date(2025, 1, 1), date(2025, 12, 31)): {_REVENUE: 420, _OWN_CAPEX: 24}},
                notes={(date(2025, 1, 1), date(2025, 12, 31)): {_INTEREST: 8}},
                labels=_LABELS,
                on_cash_flow=[_OWN_CAPEX],
            ),
        ]
    )
    state = checked(filings, poc_mapping)
    case = next(
        each
        for each in cases(filings.company, state.problems)
        if each.figure is Figure.CAPITAL_EXPENDITURE
    )
    return Desk(filings, poc_mapping, (), case, state)


def _row(
    figure: str = "capital_expenditure",
    kind: str = "read_as",
    tags: Sequence[tuple[str, str]] = ((_OWN_CAPEX, "+"),),
    since: str = "2025-01-01",
    until: str = "",
) -> dict[str, object]:
    """Make a row as a model writes it."""
    return {
        "figure": figure,
        "kind": kind,
        "tags": [{"tag": tag, "sign": sign} for tag, sign in tags],
        "since": since,
        "until": until,
    }


# --- The tools the model is told about ---------------------------------------------------------


def test_the_model_has_eight_tools_and_no_other() -> None:
    """No file, no shell, no web (ADR 0068); two tools read the saved pages (ADR 0070).

    One shows a total's lines over ten years (ADR 0087).
    """
    assert [spec.name for spec in SPECS] == [
        SHOW_STATEMENT,
        SEARCH_LINES,
        SHOW_HISTORY,
        SHOW_SUM,
        SEARCH_PAGES,
        READ_PAGE,
        TRY_ROWS,
        SUBMIT,
    ]


def _properties(schema: object) -> list[str]:
    """Return every property name of a schema, the nested ones too."""
    names: list[str] = []
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key == "properties" and isinstance(value, dict):
                names.extend(str(name) for name in value)
            names.extend(_properties(value))
    elif isinstance(schema, list):
        for each in schema:
            names.extend(_properties(each))
    return names


@pytest.mark.parametrize("spec", SPECS, ids=lambda spec: spec.name)
def test_a_tools_arguments_are_all_required_and_nothing_else_is_allowed(spec: ToolSpec) -> None:
    """The form is exact, so that a strict tool can be held to it."""
    schema = spec.schema
    properties = schema["properties"]

    assert schema["additionalProperties"] is False
    assert isinstance(properties, dict)
    assert schema["required"] == list(properties)


def test_an_answer_has_no_place_for_an_amount_of_the_agents_own() -> None:
    """The agent chooses lines; code computes the amounts.

    A page amount (ADR 0070) holds numbers too, but each is a quote: the
    number as a named line of a page prints it, which code looks up there.
    """
    names = {name for spec in SPECS for name in _properties(dict(spec.schema))}

    assert names == {
        "filing",
        "statement",
        "words",
        "name",
        "total",
        "page",
        "line",
        "rows",
        "figure",
        "kind",
        "tags",
        "tag",
        "sign",
        "part",
        "since",
        "until",
        "page_amounts",
        "first_day",
        "last_day",
        "scale",
        "numbers",
        "printed",
        "answer",
        "label",
        "reason",
    }


def test_the_tools_whose_form_is_the_answer_are_strict() -> None:
    """A wrong shape of a row would be a wrong answer."""
    assert {spec.name for spec in SPECS if spec.strict} == {TRY_ROWS, SUBMIT}


# --- Rows, read strictly -----------------------------------------------------------------------


def test_a_row_is_read_as_the_model_wrote_it() -> None:
    """Tags with their signs, and days where it names them."""
    rows = parse_rows(
        {
            "rows": [
                _row(tags=[(_OWN_CAPEX, "+"), ("alph:Proceeds", "-")]),
                _row("cash", "not_printed", (), "", "2024-12-31"),
            ]
        }
    )

    assert rows == (
        AgentRow(
            Figure.CAPITAL_EXPENDITURE,
            RowKind.READ_AS,
            (Term(_OWN_CAPEX, 1), Term("alph:Proceeds", -1)),
            date(2025, 1, 1),
        ),
        AgentRow(Figure.CASH, RowKind.NOT_PRINTED, (), None, date(2024, 12, 31)),
    )


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({}, "'rows' has to be a list"),
        ({"rows": ["capital_expenditure"]}, "A row has to be an object"),
        ({"rows": [_row(figure="capex")]}, "is not a figure with a kind of row"),
        ({"rows": [_row(kind="guess")]}, "is not a figure with a kind of row"),
        ({"rows": [_row(figure="shares_outstanding")]}, "is a share count"),
        ({"rows": [{**_row(), "tags": "alph:X"}]}, "'tags' has to be a list"),
        (
            {"rows": [_row(tags=[("PurchasesOfEquipment", "+")])]},
            "A tag is written as a tool showed it",
        ),
        ({"rows": [_row(tags=[(_OWN_CAPEX, "plus")])]}, "A tag is written as a tool showed it"),
        ({"rows": [_row(since="2025")]}, "is not a day written as"),
        ({"rows": [{**_row(), "until": None}]}, "'until' has to be a day"),
        ({"rows": [_row(kind="not_printed")]}, "only a row that reads the figure from tags"),
        (
            {"rows": [_row("cash", "quarters_missing", (), "2026-09-30", "")]},
            "names in 'until' the last day of the newest period",
        ),
        ({"rows": [_row(since="2026-01-01", until="2025-01-01")]}, "first day is after its last"),
    ],
)
def test_a_row_that_is_not_what_the_form_asks_for_is_told_back(
    arguments: Mapping[str, object], message: str
) -> None:
    """Never guessed at: the model writes the row again."""
    with pytest.raises(ToolError, match=message):
        parse_rows(arguments)


def test_an_argument_that_has_to_be_text_is_asked_for() -> None:
    """Missing, or a number where words are meant."""
    assert text_of({"words": " interest "}, "words") == "interest"
    with pytest.raises(ToolError, match="'words' has to be given, as text"):
        text_of({"words": 3}, "words")


# --- Looking and trying ------------------------------------------------------------------------


def test_a_statement_is_shown_with_the_companys_labels_tags_and_amounts(desk: Desk) -> None:
    """What an answer rests on: the label, beside the tag and the amount as tagged."""
    shown = reading_tools(desk)[SHOW_STATEMENT]({"filing": _FILING_2025, "statement": "cash_flow"})

    lines = shown.text.splitlines()
    assert lines[0] == (
        f"Cash-flow statement of 10-K {_FILING_2025}, filed 2026-02-01. Amounts as tagged, "
        "in millions of USD."
    )
    assert lines[1] == "label | tag | 12m to 2025-12-31"
    assert f"Purchases of equipment and software | {_OWN_CAPEX} | 24" in lines
    assert not shown.done


def test_the_tools_that_only_look_need_the_reports_and_no_case(desk: Desk) -> None:
    """A conversation that is about no case of the trial offers them too (ADR 0139).

    They are handed the reports and the fiscal years, and show what the
    case's own tools show: those are the same five.
    """
    looking = looking_tools(desk.filings, desk.before.loaded)
    arguments = {"filing": _FILING_2025, "statement": "cash_flow"}

    assert list(looking) == [SHOW_STATEMENT, SEARCH_LINES, SHOW_SUM, SEARCH_PAGES, READ_PAGE]
    assert looking[SHOW_STATEMENT](arguments) == reading_tools(desk)[SHOW_STATEMENT](arguments)
    assert looking[SEARCH_LINES]({"words": "purchases equipment"}) == reading_tools(desk)[
        SEARCH_LINES
    ]({"words": "purchases equipment"})
    # The order the model is told of the case's seven did not move.
    assert list(reading_tools(desk)) == [spec.name for spec in SPECS if spec.name != SUBMIT]


def test_a_report_or_a_statement_that_is_not_there_is_told_back(desk: Desk) -> None:
    """The model takes a filing number from the list in the case."""
    show = reading_tools(desk)[SHOW_STATEMENT]

    with pytest.raises(ToolError, match="Alpha has no report with the filing number"):
        show({"filing": "0000000000-00-000000", "statement": "income"})
    with pytest.raises(ToolError, match="'statement' has to be one of"):
        show({"filing": _FILING_2025, "statement": "notes"})


def test_lines_are_found_by_the_words_of_their_label_in_statements_and_notes(desk: Desk) -> None:
    """The company's own line by what it calls it; a line of a note says so."""
    search = reading_tools(desk)[SEARCH_LINES]

    purchases = search({"words": "purchases equipment"}).text
    interest = search({"words": "InterestExpense"}).text

    assert (
        f"Purchases of equipment and software | {_OWN_CAPEX} | cash-flow statement | " in purchases
    )
    assert "2025-12-31: 24" in purchases
    assert f"| {_INTEREST} | a note only | 2025-12-31: 8" in interest
    assert "No line of Alpha's reports has 'dividends'" in search({"words": "dividends"}).text


def test_a_figures_history_says_where_it_has_no_amount_and_what_it_rests_on(desk: Desk) -> None:
    """By fiscal year, then the newest period, then the newest rows."""
    history = reading_tools(desk)[SHOW_HISTORY]({"name": "capital_expenditure"}).text

    assert "fiscal year to 2024-12-31 | 20 | stated | " + _CAPEX in history
    assert "fiscal year to 2025-12-31 | - | no amount" in history
    assert "trailing twelve months | - | cannot be formed" in history


def test_a_figures_history_says_when_the_twelve_months_are_formed_from_the_years_to_date(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A year below its nine months: no four quarters, and the model is told how else (ADR 0095)."""
    filings = poc_filings(
        [
            *poc_year(2025, {_REVENUE: (100, 200, 300, 400), _CAPEX: (5, 15, 22, 20)}),
            *poc_year(2026, {_REVENUE: (100, 200, 300, 400), _CAPEX: (6, 12, 18, 24)})[:3],
        ]
    )
    state = checked(filings, poc_mapping)
    case = cases(filings.company, state.problems)[0]
    history = reading_tools(Desk(filings, poc_mapping, (), case, state))[SHOW_HISTORY]

    capex = history({"name": "capital_expenditure"}).text
    revenue = history({"name": "revenue"}).text

    assert (
        "trailing twelve months to 2026-09-30 | 16 | the fiscal year plus this year to date "
        "less the year before's | "
    ) in capex
    assert "trailing twelve months to 2026-09-30 | 400 | 4 rows | " in revenue


def test_a_tags_history_says_in_which_years_the_company_uses_it(desk: Desk) -> None:
    """The own tag appears in 2025: a row for it holds from then."""
    history = reading_tools(desk)[SHOW_HISTORY]

    assert history({"name": _OWN_CAPEX}).text.splitlines()[2:] == [
        "fiscal year to 2024-12-31 | - |",
        f"fiscal year to 2025-12-31 | 24 | {_FILING_2025}",
    ]
    assert "No report gives this tag an amount" in history({"name": "alph:Nothing"}).text
    with pytest.raises(ToolError, match="is neither a figure nor a tag"):
        history({"name": "capex"})


def test_trying_rows_says_what_code_would_do_and_changes_nothing(desk: Desk) -> None:
    """Kept, with the amounts that change; refused, with the reasons."""
    attempt = reading_tools(desk)[TRY_ROWS]

    kept = attempt({"rows": [_row()]}).text
    refused = attempt({"rows": [_row(since="")]}).text

    assert kept.splitlines()[0] == "Code would keep this answer."
    assert "- capital_expenditure, fiscal year to 2025-12-31: - -> 24" in kept
    assert refused.splitlines()[0] == "Code would refuse this answer:"
    assert "- lost: capital_expenditure of 20000000 for the fiscal year to 2024-12-31" in refused
    assert desk.kept == ()


# --- A line a report gives only by a breakdown (ADR 0070) ---------------------------------------

_PRODUCT: str = "srt:ProductOrServiceAxis=us-gaap:ProductMember"
_SERVICE: str = "srt:ProductOrServiceAxis=us-gaap:ServiceMember"
_COST: str = "us-gaap:CostOfGoodsAndServicesSold"
_OTHER_COST: str = "us-gaap:OtherCostOfOperatingRevenue"
_FILING_2026: str = "0001001001-27-020100"


@pytest.fixture
def by_product(poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping) -> Desk:
    """Return the case of Alpha's cost of revenue, one line of which is given only by product."""
    filings = poc_filings(
        [
            poc_report(
                "10-K",
                date(2027, 2, 1),
                {(date(2026, 1, 1), date(2026, 12, 31)): {_REVENUE: 500, _OTHER_COST: 60}},
                parts={
                    (date(2026, 1, 1), date(2026, 12, 31)): {
                        _COST: {
                            _PRODUCT: 40,
                            _SERVICE: 15,
                            f"{_PRODUCT}|srt:StatementGeographicalAxis=country:US": 30,
                        },
                    }
                },
                labels={_COST: "Cost of equipment", _OTHER_COST: "Other cost of sales"},
            )
        ]
    )
    state = checked(filings, poc_mapping)
    case = next(
        each
        for each in cases(filings.company, state.problems)
        if each.figure is Figure.GROSS_PROFIT
    )
    return Desk(filings, poc_mapping, (), case, state)


def test_a_row_may_name_the_part_of_the_company_a_tag_is_read_for() -> None:
    """The part as a tool showed it; an empty part, or none, is the company as a whole."""
    rows = parse_rows(
        {
            "rows": [
                {
                    "figure": "cost_of_revenue",
                    "kind": "read_as",
                    "tags": [
                        {"tag": _OTHER_COST, "sign": "+", "part": ""},
                        {"tag": _COST, "sign": "+", "part": f" {_PRODUCT} "},
                        {"tag": "us-gaap:Rebates", "sign": "-"},
                    ],
                    "since": "",
                    "until": "",
                }
            ]
        }
    )

    assert rows[0].terms == (
        Term(_OTHER_COST, 1),
        Term(_COST, 1, _PRODUCT),
        Term("us-gaap:Rebates", -1),
    )


@pytest.mark.parametrize("part", [7, None, "not a part", "a=b c"])
def test_a_part_that_is_no_part_is_told_back(part: object) -> None:
    """Something else than text, or text that names no axis and member."""
    row = _row(figure="cost_of_revenue")
    row["tags"] = [{"tag": _COST, "sign": "+", "part": part}]

    with pytest.raises(ToolError, match="part"):
        parse_rows({"rows": [row]})


def test_a_line_given_only_by_a_breakdown_is_shown_with_its_parts(by_product: Desk) -> None:
    """ADR 0070: each part with its amount, under the name a row can read it by."""
    shown = reading_tools(by_product)[SHOW_STATEMENT](
        {"filing": _FILING_2026, "statement": "income"}
    )

    lines = shown.text.splitlines()
    start = lines.index(f"Cost of equipment | {_COST} | (amounts only by a breakdown: its parts)")
    assert lines[start + 1 : start + 4] == [
        f"  part {_PRODUCT} | 40",
        f"  part {_SERVICE} | 15",
        # A part of a part, by country, comes after the single ones.
        f"  part {_PRODUCT}|srt:StatementGeographicalAxis=country:US | 30",
    ]
    assert f"Other cost of sales | {_OTHER_COST} | 60" in lines


def test_a_tags_history_lists_the_parts_reports_state_it_for(by_product: Desk) -> None:
    """Where the company as a whole has no amount, the parts say what a row could read."""
    history = reading_tools(by_product)[SHOW_HISTORY]({"name": _COST}).text

    assert history.splitlines()[2:] == [
        "fiscal year to 2026-12-31 | - |",
        "No report gives this tag an amount for the company as a whole in a fiscal year a "
        "statement shows.",
        "Its parts, where a report states the tag by a breakdown; a row can read a part:",
        "part | to 2026-12-31",
        f"{_PRODUCT} | 40",
        f"{_SERVICE} | 15",
        f"{_PRODUCT}|srt:StatementGeographicalAxis=country:US | 30",
    ]
    # A tag stated for the company as a whole only lists no part.
    assert "Its parts" not in reading_tools(by_product)[SHOW_HISTORY]({"name": _OTHER_COST}).text


def test_a_search_says_where_a_line_is_given_only_by_a_breakdown(by_product: Desk) -> None:
    """The model is sent to the tag's history for the parts."""
    found = reading_tools(by_product)[SEARCH_LINES]({"words": "cost of equipment"}).text

    assert (
        f"Cost of equipment | {_COST} | income statement | (amounts only by a breakdown: "
        "show_history with the tag lists its parts)"
    ) in found


def test_trying_a_row_that_names_parts_says_what_code_would_do(by_product: Desk) -> None:
    """The cost of revenue is the other cost and the cost of equipment and of services."""
    row = _row(figure="cost_of_revenue", since="")
    row["tags"] = [
        {"tag": _OTHER_COST, "sign": "+", "part": ""},
        {"tag": _COST, "sign": "+", "part": _PRODUCT},
        {"tag": _COST, "sign": "+", "part": _SERVICE},
    ]

    text = reading_tools(by_product)[TRY_ROWS]({"rows": [row]}).text

    assert "Code would keep this answer." in text
    assert "cost_of_revenue, fiscal year to 2026-12-31: - -> 115" in text
    assert "gross_profit, fiscal year to 2026-12-31: - -> 385" in text

    row["tags"] = [{"tag": _COST, "sign": "+", "part": "srt:ProductOrServiceAxis=us-gaap:Ships"}]
    refused = reading_tools(by_product)[TRY_ROWS]({"rows": [row]}).text
    assert f"{_COST} has no amount for the part srt:ProductOrServiceAxis=us-gaap:Ships" in refused


# --- A figure read from a report's page (ADR 0070) ----------------------------------------------


def _page_amount(**changed: object) -> dict[str, object]:
    """Make a page amount as a model writes it: Alpha's cost of revenue of 2025, two lines."""
    amount: dict[str, object] = {
        "figure": "cost_of_revenue",
        "filing": _FILING_2025,
        "first_day": "2025-01-01",
        "last_day": "2025-12-31",
        "scale": "millions",
        "numbers": [
            {"page": "annual-report-2015.htm", "line": 7, "printed": "190", "sign": "+"},
            {"page": "annual-report-2015.htm", "line": "8", "printed": " 350 ", "sign": "+"},
        ],
    }
    return {**amount, **changed}


def test_a_page_amount_is_read_as_the_model_wrote_it() -> None:
    """The numbers are quotes with their place; a line written as text is its number."""
    amounts = parse_amounts({"page_amounts": [_page_amount()]})

    assert amounts == (
        PageAmount(
            Figure.COST_OF_REVENUE,
            _FILING_2025,
            date(2025, 1, 1),
            date(2025, 12, 31),
            (
                PrintedNumber("annual-report-2015.htm", 7, "190", 1),
                PrintedNumber("annual-report-2015.htm", 8, "350", 1),
            ),
            Scale.MILLIONS,
        ),
    )
    assert amounts[0].value == 540_000_000
    # An answer written before there were page amounts names none.
    assert parse_amounts({"rows": []}) == ()
    assert parse_amounts({"page_amounts": []}) == ()


def test_a_balance_read_from_a_page_has_no_first_day() -> None:
    """An empty first day is a day's figure."""
    (cash,) = parse_amounts(
        {
            "page_amounts": [
                _page_amount(
                    figure="cash",
                    first_day="",
                    numbers=[{"page": "r.htm", "line": 3, "printed": "$5,121", "sign": "+"}],
                )
            ]
        }
    )

    assert (cash.first_day, cash.last_day, cash.value) == (None, date(2025, 12, 31), 5_121_000_000)


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"page_amounts": "none"}, "'page_amounts' has to be a list"),
        ({"page_amounts": ["cost"]}, "A page amount has to be an object"),
        ({"page_amounts": [_page_amount(figure="costs")]}, "is not a figure with a scale"),
        ({"page_amounts": [_page_amount(scale="dozens")]}, "is not a figure with a scale"),
        ({"page_amounts": [_page_amount(numbers="190")]}, "'numbers' has to be a list"),
        (
            {
                "page_amounts": [
                    _page_amount(numbers=[{"page": "r.htm", "line": 7, "printed": "1"}])
                ]
            },
            "A number names its page, its line, the number as printed and \\+ or -",
        ),
        (
            {
                "page_amounts": [
                    _page_amount(
                        numbers=[{"page": "r.htm", "line": "seven", "printed": "1", "sign": "+"}]
                    )
                ]
            },
            "'line' has to be given, as a whole number",
        ),
        ({"page_amounts": [_page_amount(last_day="")]}, "'last_day' has to be the last day"),
        ({"page_amounts": [_page_amount(first_day="January")]}, "is not a day written as"),
        ({"page_amounts": [_page_amount(first_day="")]}, "a balance-sheet figure is for a day"),
        ({"page_amounts": [_page_amount(numbers=[])]}, "names no number of a page"),
        (
            {
                "page_amounts": [
                    _page_amount(
                        numbers=[{"page": "r.htm", "line": 7, "printed": "about 190", "sign": "+"}]
                    )
                ]
            },
            "is not a number as a page prints one",
        ),
    ],
)
def test_a_page_amount_that_is_not_what_the_form_asks_for_is_told_back(
    arguments: dict[str, object], message: str
) -> None:
    """Told back in words, so that the model can write it again."""
    with pytest.raises(ToolError, match=message):
        parse_amounts(arguments)


def test_trying_a_page_amount_says_what_code_would_do(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping, saved_pages: Path
) -> None:
    """The same judgement an answer gets: the quote is looked up in the page."""
    reports = poc_year(2025, {_REVENUE: (250, 500, 750, 1000)})
    reports[-1] = replace(reports[-1], path=saved_pages)
    filings = poc_filings(reports)
    state = checked(filings, poc_mapping)
    case = next(
        each
        for each in cases(filings.company, state.problems)
        if each.figure is Figure.GROSS_PROFIT
    )
    tools = reading_tools(Desk(filings, poc_mapping, (), case, state))
    yearly = "0001001001-26-010100"

    kept = tools[TRY_ROWS]({"rows": [], "page_amounts": [_page_amount(filing=yearly)]}).text
    wrong = _page_amount(
        filing=yearly,
        numbers=[{"page": "annual-report-2015.htm", "line": 7, "printed": "191", "sign": "+"}],
    )
    refused = tools[TRY_ROWS]({"rows": [], "page_amounts": [wrong]}).text

    assert kept.splitlines()[0] == "Code would keep this answer."
    assert "cost_of_revenue, fiscal year to 2025-12-31: - -> 540" in kept
    assert "gross_profit, fiscal year to 2025-12-31: - -> 460" in kept
    assert refused.splitlines()[0] == "Code would refuse this answer:"
    assert "line 7 of annual-report-2015.htm: '191' does not stand in the line" in refused


def _with_pages(desk: Desk, saved_pages: Path) -> Desk:
    """Give the newest report of a desk's company the sample pages."""
    *older, newest = desk.filings.reports
    filings = replace(desk.filings, reports=(*older, replace(newest, path=saved_pages)))
    return replace(desk, filings=filings)


def test_the_pages_of_a_report_are_searched_by_its_filing_number(
    desk: Desk, saved_pages: Path
) -> None:
    """ADR 0070: the page a person reads, found by the words of a line."""
    tools = reading_tools(_with_pages(desk, saved_pages))

    text = tools[SEARCH_PAGES](
        {"filing": _FILING_2025, "words": "interest expense", "page": ""}
    ).text

    assert "8: Interest expense | (25) | (20)   [us-gaap:InterestExpense]" in text
    # A model that leaves the page out means the report itself.
    assert tools[SEARCH_PAGES]({"filing": _FILING_2025, "words": "interest expense"}).text == text


def test_a_part_of_a_page_is_read_from_a_line(desk: Desk, saved_pages: Path) -> None:
    """The line number comes from a search; a model may write it as text."""
    tools = reading_tools(_with_pages(desk, saved_pages))

    as_number = tools[READ_PAGE]({"filing": _FILING_2025, "page": "alph-20251231.htm", "line": 8})
    as_text = tools[READ_PAGE]({"filing": _FILING_2025, "page": "alph-20251231.htm", "line": "8"})

    assert as_number.text.splitlines()[1].startswith("8: Interest expense | (25) | (20)")
    assert as_text.text == as_number.text
    assert not as_number.done


def test_a_page_tool_asked_wrongly_is_told_back(desk: Desk, saved_pages: Path) -> None:
    """A report that is not the company's, a page that is not saved, a line that is no number."""
    tools = reading_tools(_with_pages(desk, saved_pages))

    with pytest.raises(ToolError, match="has no report with the filing number"):
        tools[SEARCH_PAGES]({"filing": "0000000000-00-000000", "words": "revenue", "page": ""})
    with pytest.raises(ToolError, match="has no saved page named 'nowhere.htm'"):
        tools[READ_PAGE]({"filing": _FILING_2025, "page": "nowhere.htm", "line": 1})
    with pytest.raises(ToolError, match="'line' has to be given, as a whole number"):
        tools[READ_PAGE]({"filing": _FILING_2025, "page": "alph-20251231.htm", "line": "eight"})
    with pytest.raises(ToolError, match="'page' has to be a page's name"):
        tools[SEARCH_PAGES]({"filing": _FILING_2025, "words": "revenue", "page": 3})


def test_a_report_without_saved_pages_says_so_to_the_model(desk: Desk) -> None:
    """The made-up reports of this desk have no zip: the tool says that no page is saved."""
    with pytest.raises(ToolError, match="No page is saved for the report"):
        reading_tools(desk)[SEARCH_PAGES]({"filing": _FILING_2025, "words": "revenue", "page": ""})


def test_an_argument_that_has_to_be_a_whole_number_is_asked_for() -> None:
    """Digits written as text are the number; a truth value or a fraction is not."""
    assert whole_of({"line": 12}, "line") == 12
    assert whole_of({"line": " 12 "}, "line") == 12
    for wrong in (True, 1.5, None, "", "-3"):
        with pytest.raises(ToolError, match="'line' has to be given, as a whole number"):
            whole_of({"line": wrong}, "line")


def test_amounts_are_written_in_millions() -> None:
    """Whole where they are, with one decimal otherwise, a dash for none."""
    assert millions(38_534_000_000) == "38,534"
    assert millions(1_500_000) == "1.5"
    assert millions(-4_738_000_000) == "-4,738"
    assert millions(None) == "-"


# --- The prompt --------------------------------------------------------------------------------


def test_every_figure_the_trial_loads_or_a_gate_reads_has_its_meaning() -> None:
    """The model is told what a figure means before it is asked to find its line."""
    read = {figure for need in needs() for figure in need.any_of}

    assert (set(packaged_plain_mapping()) | read) <= set(MEANINGS)
    assert all(f"- {figure.value}: " in SYSTEM for figure in MEANINGS)


def test_cost_of_revenue_is_the_lines_wholly_a_cost_of_what_is_sold() -> None:
    """ADR 0078: a company that lists its costs one by one has a cost of revenue, labor in it.

    Darden prints food and beverage, restaurant labor and restaurant expenses
    one by one. Under the earlier meaning ("absent where it prints no cost of
    sales") the agent read Darden's tag for cost of goods sold, which leaves
    labor out, and its gross profit was 146% too high.
    """
    meaning = MEANINGS[Figure.COST_OF_REVENUE]

    assert "the labor that makes or serves it" in meaning
    assert "the sum of the lines that are wholly such a cost" in meaning
    assert "a line that mixes them with other costs" in meaning
    assert "Absent where the business has no such cost, as a bank or an asset manager" in meaning
    assert "A company's tags do not define it" in meaning
    assert f"- cost_of_revenue: {meaning}" in SYSTEM
    assert "Absent where it prints no cost of sales" not in SYSTEM


def test_working_capital_added_is_told_with_its_sign_and_what_stays_out() -> None:
    """ADR 0085: the figure's sign is the opposite of the cash-flow statement's.

    An asset manager's operating section also holds its consolidated funds'
    buying and selling, which is not its own working capital.
    """
    meaning = MEANINGS[Figure.WORKING_CAPITAL_ADDED]

    assert "changes in operating assets and liabilities" in meaning
    assert "an increase in receivables adds and an increase in payables takes away" in meaning
    assert "consolidated funds' investments" in meaning
    assert f"- working_capital_added: {meaning}" in SYSTEM


def test_the_system_prompt_says_how_a_row_reads_a_part_of_the_company() -> None:
    """ADR 0070: a tag with its part, every part of the line, and all of them or none."""
    assert "a tag may be named for a part of the company" in SYSTEM
    assert "Name every part the line is made of" in SYSTEM
    assert "A row that names a part counts only where the report states every tag" in SYSTEM


def test_the_system_prompt_tells_parts_of_a_sum_from_lines_printed_apart() -> None:
    """Found by a run (ADR 0070): a difference read with a line missing is no figure."""
    assert "- read_all: the figure is all the tags named, together." in SYSTEM
    assert "never a part of the sum" in SYSTEM
    assert "- read_as: the figure is whichever of the tags named a report states" in SYSTEM
    assert "is refused as read_as: give it as read_all" in SYSTEM
    assert "cannot be read by a row" not in SYSTEM


def test_the_system_prompt_says_when_an_answer_may_quote_a_page() -> None:
    """ADR 0070: only where no tag gives the figure, quoted as printed, the sum made by code."""
    assert "Where the tagged data has nothing" in SYSTEM
    assert "quote it exactly as the line prints it" in SYSTEM
    assert "you never type an amount of your own" in SYSTEM
    assert "Where the page names a tag for the number, name the tag in a row" in SYSTEM


def test_the_system_prompt_says_when_to_look_in_the_page() -> None:
    """ADR 0070: before "not printed", and where a label does not settle what a line is."""
    assert "search_pages and read_page" in SYSTEM
    assert "before you answer not_printed" in SYSTEM
    assert "as printed: in its own scale" in SYSTEM


def test_the_system_prompt_says_what_a_row_is_and_how_it_is_judged() -> None:
    """The three kinds, the answer that is not a row, and the tool that shows the judgement."""
    for word in (
        "read_as",
        "not_printed",
        "as_loaded",
        "cannot_tell",
        "try_rows",
        "holds no amount",
    ):
        assert word in SYSTEM
    assert PROMPT_VERSION


def test_the_case_names_the_company_the_figure_the_problems_and_the_reports(desk: Desk) -> None:
    """What the model is given to start from."""
    case = brief(desk)

    assert case.splitlines()[0] == "Company: Alpha (SEC number 0000001001)."
    assert case.splitlines()[1].startswith("Figure: capital_expenditure. Cash paid for property")
    assert "- capital_expenditure | absent | 2025-01-01 to 2025-12-31 | " in case
    assert "fiscal year to 2025-12-31 | - | no amount" in case
    assert f"{_FILING_2025} | 10-K | 2025-12-31 | 2026-02-01" in case
    assert "Rows already kept" not in case


def test_the_case_lists_the_rows_already_kept(desk: Desk) -> None:
    """The second case of a company starts from what the first left."""
    kept = AgentRow(Figure.REVENUE, RowKind.AS_LOADED, since=date(2025, 1, 1))
    with_kept = Desk(desk.filings, desk.mapping, (kept,), desk.case, desk.before)

    assert "- revenue | as_loaded |  | since 2025-01-01 | until the newest period" in brief(
        with_kept
    )


def test_a_sum_is_shown_for_every_fiscal_year_with_its_signs_and_own_tags(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """ADR 0087: Ares and Duke opened a statement a year; one call shows them all."""
    operating = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    receivables = "us-gaap:IncreaseDecreaseInAccountsReceivable"
    leases = "alph:IncreaseDecreaseInLeaseLiability"
    sums = {operating: [f"-{receivables}", leases]}
    flows = {operating: (15, 30, 45, 60), receivables: (2, 4, 6, 8), leases: (1, 1, 1, 1)}
    filings = poc_filings([*poc_year(2024, flows, sums=sums), *poc_year(2025, flows, sums=sums)])
    loaded = load(filings, poc_mapping)

    text = sum_history(filings, loaded, operating)

    assert "line | label | to 2024-12-31 | to 2025-12-31" in text
    assert f"{receivables} | " in text
    assert "| -8 | -8" in text
    assert f"{leases} | " in text
    assert "| +1 | +1" in text
    assert "Read from: to 2024-12-31: " in text


def test_a_total_without_an_own_sum_is_told_back(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The model is told what a total is, not given an empty table."""
    filings = poc_filings(poc_year(2025, {"us-gaap:Revenues": (100, 200, 300, 400)}))

    text = sum_history(filings, load(filings, poc_mapping), "us-gaap:Revenues")

    assert text.startswith("No report of Alpha has its own sum of us-gaap:Revenues")
    assert "followed by = and its parts" in text


def test_the_system_prompt_names_the_tools_that_read_every_year() -> None:
    """ADR 0087: the model is told to look at ten years at once before one report at a time."""
    assert "show_sum shows the lines a total adds in each of the ten years" in SYSTEM
    assert "search_pages with an empty filing searches the pages of every" in SYSTEM


def test_the_system_prompt_says_what_to_do_about_twelve_months_that_cannot_be_formed() -> None:
    """ADR 0092: mend what can be mended, say which quarters are missing, and keep the years."""
    assert "There are five kinds of row" in SYSTEM
    assert "quarters_missing settles no_trailing_twelve_months and nothing else" in SYSTEM
    assert "the screen reads the newest fiscal year in the twelve months' place" in SYSTEM
    # How twelve months are made, so that the model can see which report breaks them.
    assert "a year's last quarter as the yearly report's amount less the nine months" in SYSTEM
    assert "a read_all row of the net figure adds the one and takes the other away" in SYSTEM
    assert "Answer not_printed only for periods in which no report prints the line at all" in SYSTEM


def test_the_system_prompt_says_what_the_open_gates_of_the_us_companies_needed() -> None:
    """Version 13 (ADR 0095 to ADR 0101): what the agent could not know or could not say."""
    # The twelve months are formed from the years to date too.
    assert "plus this year to date, less the same stretch of the year before" in SYSTEM
    # A quarter two years to date make negative is a doubt it can settle.
    assert "far_off, line_left_out, negative_quarter" in SYSTEM
    assert "answer as_loaded for the period of that quarter" in SYSTEM.replace("\n", " ")
    # A balance of the oldest year, where it is printed and how it is given.
    assert "A balance of the oldest year" in SYSTEM
    assert "quote the dash as the cell prints it: it is read as zero" in SYSTEM
    # The sign of a line a company types both ways.
    assert "Think about the sign." in SYSTEM
    assert "Only the newest report that states a period counts" in SYSTEM
    # Two answers it gave up on: interest income for EBIT, and costs listed by their nature.
    assert "EBIT is then pretax income plus interest expense" in SYSTEM
    assert "answer not_printed for gross_profit for every year and the newest period" in SYSTEM


def test_the_system_prompt_says_how_a_small_cost_is_answered() -> None:
    """Version 15 (ADR 0103): the doubt, and which statement has which answer.

    Version 14 said "not printed" for any list of costs by their nature, and
    the agent answered so for oil and gas producers, whose production and
    transport lines are most of their cost. A blind reader built a cost for
    each of them.
    """
    flat = SYSTEM.replace("\n", " ")
    # "Right as loaded" settles it, as every doubt.
    assert "line_left_out, negative_quarter, small_cost" in flat
    assert "the cost is under 30% of everything the company spends to operate" in flat
    # A cost of revenue the company prints above costs by function is right, and is not added to.
    assert "Answer as_loaded for gross_profit, with no days" in flat
    assert "The company's own cost of revenue is not added to" in flat
    # The cost of a part of what is sold, with the rest on another line, is mended.
    assert "a health insurer's medical costs beside its cost of products sold" in flat
    # Costs by their nature: the lines wholly a cost against the lines left out.
    assert "Where the lines that are wholly such a cost are the larger part" in flat
    assert "Where the lines left out are the larger part, there is no gross profit" in flat
    assert "the tag does not make purchased transportation a cost of sales" in flat
    # One year under the limit is not ten years wrong.
    assert "do not answer not_printed for ten years because one is under the limit" in flat
    assert "makes the same cost line a smaller part of the costs for a year: as_loaded" in flat


def test_the_system_prompt_says_what_the_wrong_figures_of_the_samples_needed() -> None:
    """Version 17 (ADR 0104 to ADR 0107): the doubts added for figures no check had raised.

    Version 16 was the pilot's. Its two answers on a debt of an oldest year
    were "cannot tell", because the selected data prints only the long-term
    part: version 17 says that a part of the borrowings is quoted. Version
    18 follows the sample read against the pages: a line with all the
    expenses of one business is left out, a cost read by parts adds up to
    the printed line, a lease obligation is no borrowing, and a net tag is
    not read as interest expense. Version 19 settles the four readings that
    still differed: a company's own total of working capital, commissions
    paid to merchants, customer support on a statement without a cost of
    revenue, and operation and maintenance beside a separate line of
    administration. Version 20 follows the random sample of the full run:
    a line the statement states for the company beside the one the plain
    list read, as CME Group's amortisation of purchased intangibles.
    Version 21 adds the doubt of ADR 0110, and a word on the years
    without an amount beside a doubt, for Edwards' non-operating line.
    Version 22 adds the hole of ADR 0111, a tag stated only by a part.
    Version 23 adds the lines a balance read from a note passes over
    (ADR 0113), and the days a row for debt held for sale holds for.
    Version 24 adds the author's answer for a group whose large businesses
    print one line of all their expenses (ADR 0115). Version 25 adds the
    lines of working capital printed outside the statement's own section
    of changes (ADR 0118). Version 26 reads working capital by the
    statement's section, the author's rule of 2026-12-24 (ADR 0119), and
    names the yearly report without tagged statements (ADR 0120). Version
    27 tells of the indentation the page tool shows, and 28 asks for a
    row of working capital as read_all, which a row with both signs must be.
    Version 29 takes back the refusal of a line's sign: Starbucks tags one
    of its lines against the tag's meaning. Version 30 tells of the check
    that reads a section off the page's layout (ADR 0121), and 31 that every
    line of such a section is counted whatever its tag. Version 32 tells of
    a year held against the page of another year's report, and 33 that
    income taxes are never working capital (ADR 0123). Version 34 tells of a
    remainder named only "other" in a statement without a section (ADR 0125),
    and 35 that a page which sets no line in says nothing (ADR 0126); 36
    adds that the tagged outline is no ground for "right as loaded", and 37
    tells of lending inside one line of working capital (ADR 0128), and 38
    of the row that takes it out of the line.
    """
    assert PROMPT_VERSION == "38"
    flat = SYSTEM.replace("\n", " ")
    # The three things that raise a small cost, and the answers they add.
    assert "a line of costs by their nature, of the company's staff or of operation" in flat
    assert "does not print as its cost of sales for the whole company" in flat
    assert "A utility is read one way, whichever of its lines is the larger" in flat
    assert "An insurer's losses, loss adjustment expenses and policy benefits" in flat
    assert "add an as_loaded row for gross_profit with no days beside your rows" in flat
    # A line with all the costs of a business mixes them, and is left out.
    assert "A line with all the costs and expenses of a business" in flat
    # Working capital: the lines the report's own sum adds by part.
    assert 'a line marked "by part" is named in the row for each of its parts' in flat
    # Debt answered not printed in a year with interest.
    assert "small_cost, interest_without_debt, debt_held_for_sale)" in flat
    assert "the borrowings of a business the company is selling" in flat
    assert "look at the years without one before you answer as_loaded" in flat
    assert "comes_and_goes that names a tag stated only for parts of the company" in flat
    assert "off_statement that names lines the balance sheet of the amount's report prints" in flat
    assert "has the day named as its first and its last day" in flat
    assert "make a tenth of the company's revenue or more" in flat
    assert "whatever their tags, and no line outside it" in flat
    assert "Not a contribution to a pension or benefit plan" in flat
    assert 'marks "pages only" carries no tagged statements' in flat
    assert "shows how far in a row stands by the spaces before its words" in flat
    assert "Give a page amount for total_debt of that report for that day" in flat
    assert "borrowings a little short or a little wide are far nearer the truth than none" in flat
    # A net interest figure beside gross interest has one answer.
    assert "only not_printed for net_interest_expense ends net_beside_gross" in flat
    assert "Do not mend the sign of such a line" in flat
    assert 'such as "Interest expense, net", is not quoted as interest_expense' in flat
    assert "the tag of a net interest line is not named in a row of either" in flat
    assert "holds all the operating expenses of one business of a group" in flat
    assert "the parts add up to the amount the income statement prints on that line" in flat
    assert "A lease financing or build-to-suit obligation is a lease and no borrowing" in flat
    assert "a line the company calls its working capital changes is that total" in flat
    assert "commissions and fees paid to the merchants, partners or creators" in flat
    assert "a line of customer support and of running the platform or network" in flat
    assert "a company that liquefies, processes or stores gas" in flat
    assert "the plain list stopped at one line of two" in flat
    assert "not loans held for sale or other lending" in flat


def test_a_row_that_says_quarters_are_missing_is_read_with_its_days() -> None:
    """The fifth kind of row, as the model writes it (ADR 0092)."""
    rows = parse_rows(
        {
            "rows": [
                _row("working_capital_added", "quarters_missing", (), "2026-09-30", "2026-09-30")
            ]
        }
    )

    assert rows == (
        AgentRow(
            Figure.WORKING_CAPITAL_ADDED,
            RowKind.QUARTERS_MISSING,
            (),
            date(2026, 9, 30),
            date(2026, 9, 30),
        ),
    )
