"""Tests for ``pyvalue.poc2.figures``: a figure is a description the code is handed (ADR 0141).

The words of short-term debt are held to their version, and a second figure,
made up from the first
(``poc2_second_figure``), is put through the form, the reading, the doubts,
the tools and the opening: the seam is tested before a figure is built on it.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from pyvalue.poc.agent.conversation import ToolSpec
from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.answers import answer_file
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.figures import CURRENT_LIABILITIES, FIGURES, SHORT_TERM_DEBT
from pyvalue.poc2.form import answer_properties, parse_answer
from pyvalue.poc2.judgement import Judgement, judge
from pyvalue.poc2.lines import census, current_lines
from pyvalue.poc2.prompt import KIND_VERSION, SYSTEM_KIND, figure_opening
from pyvalue.poc2.reading import Answer, wanted_days, years_of
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.tags import every_tag
from pyvalue.poc2.tools import (
    KIND_SPECS,
    LIST_LINES,
    SHOW_LINES_OVER_TIME,
    TRY_LINES,
    desk_of,
    figure_specs,
    figure_tools,
)
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.statements.figures import Figure

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"
CURRENT_TOTAL: str = "us-gaap:LiabilitiesCurrent"
LIABILITIES: str = "us-gaap:Liabilities"

type MakeCompany = Callable[..., CompanyFilings]


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _forms(tools: Sequence[ToolSpec]) -> str:
    """Write the tools of a conversation as the model is told of them, for a digest."""
    return json.dumps(
        [[tool.name, tool.description, tool.schema, tool.strict] for tool in tools], sort_keys=True
    )


def _sum(spec: FigureSpec, *tags: str) -> AgentRow:
    return AgentRow(spec.figure, RowKind.READ_ANY, tuple(Term(tag, 1) for tag in tags))


def _judge(filings: CompanyFilings, answer: Answer) -> Judgement:
    """Judge an answer for a company made in memory, which has no pages."""
    days = wanted_days(filings, years_of(filings))
    return judge(filings, census(filings), days, answer, {}, Pages())


def _doubts(judgement: Judgement) -> Mapping[str, str]:
    return {doubt.key: doubt.words for doubt in judgement.doubts}


def _written(*lines: Mapping[str, object]) -> dict[str, object]:
    """An answer as the model writes it, of some lines and nothing else."""
    return {"lines": list(lines), "page_amounts": [], "not_stated": [], "reasons": []}


# One line that adds up the long-term debt, as the model writes it.
_LONG_TERM_LINE: Mapping[str, object] = {
    "read": "sum",
    "tags": [{"tag": LONG_TERM, "sign": "+", "part": ""}],
    "since": "",
    "until": "",
}


def test_short_term_debt_is_a_figure_and_says_where_its_lines_stand() -> None:
    """What the code of the first phase held in constants is the first description."""
    assert FIGURES["short_term_debt"] is SHORT_TERM_DEBT
    assert (SHORT_TERM_DEBT.figure, SHORT_TERM_DEBT.key) == (
        Figure.SHORT_TERM_DEBT,
        "short_term_debt",
    )
    assert SHORT_TERM_DEBT.within_a_year
    assert SHORT_TERM_DEBT.place is CURRENT_LIABILITIES
    assert CURRENT_LIABILITIES.words == "current liabilities"
    assert CURRENT_LIABILITIES.lines is current_lines


def test_debt_and_cash_cannot_be_below_zero_and_equity_profits_and_revenue_can() -> None:
    """The kind is read from the list of ADR 0052, which no figure repeats (ADR 0152).

    Revenue is the total a statement takes its costs off, and an investment
    firm's is below zero in a quarter of losses (ADR 0153). A net income
    below zero is a loss (ADR 0155), and an operating cash flow below zero is
    cash the company used (ADR 0157). Depreciation and amortisation is a cost
    charged, and the first figure of a period that cannot be below zero (ADR
    0159); interest expense is the second (ADR 0161).
    """
    cannot = {key for key, spec in FIGURES.items() if spec.never_below_zero}

    assert cannot == {
        "total_debt",
        "short_term_debt",
        "cash",
        "depreciation_amortization",
        "interest_expense",
    }
    assert set(FIGURES) - cannot == {
        "total_equity",
        "operating_income",
        "pretax_income",
        "income_tax",
        "revenue",
        "net_income",
        "operating_cash_flow",
    }


def test_the_place_of_short_term_debt_is_the_current_liabilities(
    poc2_alpha: CompanyFilings,
) -> None:
    """The lines a balance sheet adds into its current liabilities, and their sum."""
    lines = {line.tag: line for line in census(poc2_alpha)}
    place = SHORT_TERM_DEBT.place

    assert place.holds(lines[COMMERCIAL_PAPER]) and place.holds(lines[CURRENT_PART])
    assert not place.holds(lines[LONG_TERM])
    assert place.is_total(lines[CURRENT_TOTAL]) and not place.is_total(lines[CURRENT_PART])
    assert [line.tag for line in place.lines(tuple(lines.values()))][-1] == CURRENT_TOTAL


def test_the_words_to_the_model_are_held_to_their_version() -> None:
    """A change of the words is a change of their version (ADR 0141).

    A saved answer is named by the version, and a run is measured against
    the runs before it: words that moved under a version would make both
    mean nothing. Whoever changes the words, or the form of a tool, changes
    the version and these digests with it.

    Version 4 of short-term debt had the digests 4e97dba1... of its words
    and dfe81b02... of its tools' forms, before and after the code took a
    figure's description (step 2). Version 5 lists the lines that can be the
    figure in place of every line (step 3). Version 6 ends the opening with
    every tag of the company's reports (ADR 0151).
    """
    assert (SHORT_TERM_DEBT.version, _digest(SHORT_TERM_DEBT.system)) == (
        "6",
        "39b04a2243ef84c666f00b37a65199a6784793f8689023e8aa8bf94eca2b9516",
    )
    assert _digest(_forms(figure_specs(SHORT_TERM_DEBT))) == (
        "d61170102516815bde33385c2c113a325ed322555c226600ba0db6aa87abf018"
    )
    # The conversation on the kind has words and a version of its own.
    assert (KIND_VERSION, _digest(SYSTEM_KIND)) == (
        "5",
        "d317ea15375dea6992037c483ad28400e9823324321e6a14628cd49d78f36cfc",
    )
    assert _digest(_forms(KIND_SPECS)) == (
        "dd925e229b02bf8a5bf05d7f404524052b447dc4b0105ae6694fb396b3b59fc1"
    )


def test_a_saved_answer_is_named_as_the_first_runs_named_theirs(
    poc2_alpha: CompanyFilings, tmp_path: Path
) -> None:
    """A file is named as it was when one version named every conversation.

    So an answer saved under the words of then is found by a run that asks
    with those words, and not by one that asks with newer ones.
    """
    named_by = hashlib.sha256()
    for part in ("4", "claude-haiku-5-5", "effort=high", "short_term_debt"):
        named_by.update(part.encode())
        named_by.update(b"\0")
    for report in poc2_alpha.reports:
        saved = report.printed.report
        named_by.update(f"{saved.filing}:{saved.checksum}\0".encode())

    def named(version: str) -> str:
        return answer_file(
            tmp_path, poc2_alpha, SHORT_TERM_DEBT.key, version, "claude-haiku-5-5", "effort=high"
        ).name

    assert named("4") == f"0000001001-short_term_debt-{named_by.hexdigest()[:16]}.json"
    assert named(SHORT_TERM_DEBT.version) != named("4")


def test_the_opening_lists_the_lines_that_can_be_a_debt_and_every_tag_below_them(
    poc2_company: MakeCompany,
) -> None:
    """ADR 0141: assets, equity and the notes that do not speak of borrowing are in no table.

    A line of the balance sheet outside its assets and its equity is, under
    whatever name: a borrowing may stand inside accrued expenses. The others
    were counted, and since ADR 0151 they are in the list of every tag.
    """
    filings = poc2_company(
        {
            2025: {
                "us-gaap:Cash": (5, 5, 5, 5),
                "us-gaap:Assets": (500, 500, 500, 500),
                "us-gaap:AccruedLiabilitiesCurrent": (9, 9, 9, 9),
                CURRENT_PART: (7, 7, 7, 7),
                CURRENT_TOTAL: (16, 16, 16, 16),
                "us-gaap:CommonStockValue": (1, 1, 1, 1),
                "us-gaap:StockholdersEquity": (484, 484, 484, 484),
            }
        },
        notes={
            2025: {
                "us-gaap:LineOfCredit": (3, 3, 3, 3),
                "alph:SecuritiesSoldUnderRepurchaseAgreements": (2, 2, 2, 2),
                "us-gaap:Goodwill": (40, 40, 40, 40),
            }
        },
        sums={
            "us-gaap:Assets": ("us-gaap:Cash",),
            CURRENT_TOTAL: ("us-gaap:AccruedLiabilitiesCurrent", CURRENT_PART),
            "us-gaap:StockholdersEquity": ("us-gaap:CommonStockValue",),
        },
    )
    lines = census(filings)
    days = wanted_days(filings, years_of(filings))

    listed = {line.tag for line in lines if SHORT_TERM_DEBT.listed(line)}
    opening = figure_opening(SHORT_TERM_DEBT, filings, lines, days, every_tag(filings), 32)
    tables, _, tags = opening.partition(TAGS_HEAD)

    assert {line.tag for line in lines if line.asset_or_equity} == {
        "us-gaap:Cash",
        "us-gaap:Assets",
        "us-gaap:CommonStockValue",
        "us-gaap:StockholdersEquity",
    }
    assert listed == {
        "us-gaap:AccruedLiabilitiesCurrent",
        CURRENT_PART,
        CURRENT_TOTAL,
        "us-gaap:LineOfCredit",
        "alph:SecuritiesSoldUnderRepurchaseAgreements",
    }
    assert (
        "THE LINES THAT CAN BE SHORT-TERM DEBT: every line a balance sheet prints outside its "
        "assets and its equity, and every line of the notes whose name speaks of borrowing.\n"
    ) in tables
    listing = tables.partition("THE LINES THAT CAN BE SHORT-TERM DEBT")[2]
    assert "| us-gaap:LineOfCredit | note only |" in listing
    # The five lines that can be no debt are in no table, and are not counted
    # any more: the list of every tag holds them (ADR 0151).
    assert "us-gaap:Goodwill" not in tables and "us-gaap:Cash" not in tables
    assert "more lines, which are not listed here" not in opening
    assert "| us-gaap:Goodwill | day |" in tags and "| us-gaap:Cash | day |" in tags
    # The tool that lists lines still shows every one of them.
    every = figure_tools(SHORT_TERM_DEBT, desk_of(filings), Pages())[LIST_LINES]({"words": ""}).text
    assert "us-gaap:Goodwill" in every and "us-gaap:Cash" in every


def test_an_opening_that_lists_every_line_does_not_speak_of_others(
    poc2_alpha: CompanyFilings,
) -> None:
    """Alpha's five lines are all of its liabilities."""
    desk = desk_of(poc2_alpha)

    opening = figure_opening(
        SHORT_TERM_DEBT, desk.filings, desk.listed(SHORT_TERM_DEBT), desk.days, desk.tags, 32
    )

    assert "whose name speaks of borrowing.\n5 lines state a balance" in opening
    assert "more lines, which are not listed here" not in opening


def test_an_answer_is_an_answer_to_one_figure(poc2_second_figure: FigureSpec) -> None:
    """Its rows are rows of that figure, and the refusal names it."""
    row = _sum(SHORT_TERM_DEBT, CURRENT_PART)

    assert Answer(SHORT_TERM_DEBT, (row,)).spec is SHORT_TERM_DEBT
    with pytest.raises(Poc2Error, match="is no answer for long_term_debt"):
        Answer(poc2_second_figure, (row,))


def test_the_form_and_the_tools_say_the_name_of_the_figure_they_are_made_for(
    poc2_second_figure: FigureSpec,
) -> None:
    """The same form, in the words of another figure."""
    lines = answer_properties(poc2_second_figure)["lines"]
    assert isinstance(lines, dict)
    words = json.dumps(answer_properties(poc2_second_figure))
    by_name = {tool.name: tool for tool in figure_specs(poc2_second_figure)}

    assert lines["description"].startswith("The lines long-term debt is read from.")
    assert "such as notes and bonds, and for every spelling" in words
    assert "us-gaap:LongTermDebtNoncurrent" in words
    assert "no report states long-term debt" in words
    assert "short-term debt" not in words
    assert "long-term debt on every wanted day" in by_name[TRY_LINES].description
    # And the form of the first figure is not touched by the second.
    assert "short-term debt" in json.dumps(answer_properties(SHORT_TERM_DEBT))


def test_what_the_model_writes_is_read_as_rows_of_the_figure(
    poc2_second_figure: FigureSpec,
) -> None:
    """The form has no place for a figure: the conversation says which it is."""
    answer, _ = parse_answer(poc2_second_figure, _written(_LONG_TERM_LINE))

    assert answer.spec is poc2_second_figure
    assert [row.figure for row in answer.rows] == [Figure.LONG_TERM_DEBT]
    # Two lines that hold for the same days are refused in the figure's name.
    with pytest.raises(ToolError, match="put every tag that makes long-term debt on those days"):
        parse_answer(poc2_second_figure, _written(_LONG_TERM_LINE, _LONG_TERM_LINE))


def test_a_figure_that_stands_elsewhere_is_read_and_doubted_by_its_own_place(
    poc2_alpha: CompanyFilings, poc2_second_figure: FigureSpec
) -> None:
    """Long-term debt on the whole balance sheet: read, and asked about in its own words."""
    judgement = _judge(
        poc2_alpha, Answer(poc2_second_figure, (_sum(poc2_second_figure, LONG_TERM),))
    )

    doubts = _doubts(judgement)
    assert [each.value for each in judgement.days] == [400_000_000] * 4 + [380_000_000] * 4
    assert judgement.refusals == ()
    # The two borrowings under the current liabilities stand in this
    # figure's place too, and are not named.
    assert set(doubts) == {f"unnamed:{COMMERCIAL_PAPER}", f"unnamed:{CURRENT_PART}"}
    assert (
        "under its liabilities, its name speaks of borrowing" in doubts[f"unnamed:{CURRENT_PART}"]
    )


def test_a_line_named_long_term_is_passed_over_only_for_what_falls_due_within_a_year(
    poc2_alpha: CompanyFilings, poc2_second_figure: FigureSpec
) -> None:
    """A balance sheet's long-term borrowing is no short-term debt, and is long-term debt."""
    within = replace(poc2_second_figure, within_a_year=True)

    def unnamed(spec: FigureSpec) -> set[str]:
        answer = Answer(spec, (_sum(spec, COMMERCIAL_PAPER, CURRENT_PART),))
        return {key for key in _doubts(_judge(poc2_alpha, answer)) if key.startswith("unnamed:")}

    assert unnamed(poc2_second_figure) == {f"unnamed:{LONG_TERM}"}
    assert unnamed(within) == set()


def test_a_notes_line_is_asked_about_only_for_what_falls_due_within_a_year(
    poc2_company: MakeCompany, poc2_second_figure: FigureSpec
) -> None:
    """A debt note states many lines about the debt that are not the debt (ADR 0141)."""
    filings = poc2_company(
        {2025: {LONG_TERM: (90, 90, 90, 90)}},
        notes={2025: {CURRENT_PART: (7, 7, 7, 9)}},
    )
    within = replace(poc2_second_figure, within_a_year=True)

    def notes(spec: FigureSpec) -> set[str]:
        answer = Answer(spec, (_sum(spec, LONG_TERM),))
        return {key for key in _doubts(_judge(filings, answer)) if key.startswith("note:")}

    assert notes(within) == {f"note:{CURRENT_PART}"}
    assert notes(poc2_second_figure) == set()


def test_a_line_named_from_outside_the_place_is_asked_about_in_the_places_words(
    poc2_company: MakeCompany, poc2_second_figure: FigureSpec
) -> None:
    """Only short-term debt is told that the screen adds the long-term debt elsewhere."""
    filings = poc2_company(
        {2025: {LONG_TERM: (90, 90, 90, 90), CURRENT_TOTAL: (60, 60, 60, 60)}},
        notes={2025: {CURRENT_PART: (7, 7, 7, 9)}},
    )

    def outside(spec: FigureSpec) -> str:
        answer = Answer(spec, (_sum(spec, CURRENT_PART),))
        return _doubts(_judge(filings, answer))[f"outside:{CURRENT_PART}"]

    first, second = outside(SHORT_TERM_DEBT), outside(poc2_second_figure)
    assert "stands in a note, not under the current liabilities." in first
    assert first.endswith("the screen adds short-term and long-term debt.")
    assert "stands in a note, not under the liabilities." in second
    assert second.endswith("and that the answer does not count it twice.")


def test_more_of_a_figure_than_the_sum_of_its_place_refuses_the_answer(
    poc2_company: MakeCompany, poc2_second_figure: FigureSpec
) -> None:
    """The second figure's place is summed by the total liabilities."""
    filings = poc2_company(
        {2025: {LONG_TERM: (90, 90, 90, 90), LIABILITIES: (50, 50, 50, 120)}},
        sums={LIABILITIES: (LONG_TERM,)},
    )

    judgement = _judge(filings, Answer(poc2_second_figure, (_sum(poc2_second_figure, LONG_TERM),)))

    assert judgement.refusals == (
        "Long-term debt is more than the liabilities on 2025-03-31, 2025-06-30, 2025-09-30. A "
        "line named is not a part of them, or is counted twice.",
    )


def test_a_hole_and_a_low_stretch_are_told_in_the_name_of_the_figure(
    poc2_company: MakeCompany, poc2_second_figure: FigureSpec
) -> None:
    """The doubts any figure has say which figure they are about."""
    hole = poc2_company({2025: {LONG_TERM: (10, 0, 0, 10)}})
    low = poc2_company({2025: {LONG_TERM: (100, 5, 5, 100)}})
    answer = Answer(poc2_second_figure, (_sum(poc2_second_figure, LONG_TERM),))

    holes = _doubts(_judge(hole, answer))
    lows = _doubts(_judge(low, answer))

    assert holes["hole:2025-06-30"].startswith("Long-term debt is 10 million on 2025-03-31")
    assert lows["low:2025-06-30"].startswith("Long-term debt is 100 million on 2025-03-31")


def test_the_opening_and_the_tools_show_the_lines_of_the_figures_place(
    poc2_alpha: CompanyFilings, poc2_second_figure: FigureSpec
) -> None:
    """What the agent sees before it asks, and when it asks for nothing."""
    desk = desk_of(poc2_alpha)

    opening = figure_opening(
        poc2_second_figure, desk.filings, desk.listed(poc2_second_figure), desk.days, desk.tags, 32
    )
    tools = figure_tools(poc2_second_figure, desk, Pages())
    shown = tools[SHOW_LINES_OVER_TIME]({"lines": ""}).text
    tried = tools[TRY_LINES](_written(_LONG_TERM_LINE)).text

    assert "Name the lines its long-term debt is read from, for each of 8 wanted days" in opening
    assert "THE LINES OF THE BALANCE SHEETS. Amounts in millions" in opening
    assert "THE LINES UNDER CURRENT LIABILITIES" not in opening
    assert shown.startswith("The lines of the balance sheets. Amounts in millions")
    # Long-term debt stands outside the current liabilities, and is shown.
    assert f"| {LONG_TERM} | balance sheet | 400 |" in shown
    assert "day | long-term debt, in millions | read from | report" in tried
    assert f"{date(2025, 12, 31).isoformat()} | 380 |" in tried
