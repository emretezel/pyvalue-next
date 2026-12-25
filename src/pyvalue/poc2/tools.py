"""The tools of the second trial's two conversations (ADR 0139).

A model has these and nothing else: no file, no shell and no web. What sets
them apart from the first trial's is their reach. Each of the new ones
answers for every report of the company at once, yearly and quarterly,
because the agent is to name the lines for ten years of quarter ends and
cannot open forty reports one by one:

- ``list_lines``: every line the company states a balance for.
- ``show_lines_over_time``: lines on every wanted day.
- ``search_all_reports``: one search of all tagged lines and printed pages.
- ``try_lines``: what an answer gives, and what code doubts about it.
- ``show_company_profile``: what says what kind of business it is.

Four of the first trial's tools that only look are offered as they are
(``pyvalue.poc.agent.tools.looking_tools``). The two tools that give an
answer end a conversation and are the worker's own (``work``); their forms
are here.

Author: Emre Tezel
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.agent.answer_form import text_of
from pyvalue.poc.agent.conversation import ToolSpec
from pyvalue.poc.agent.loop import Tool, ToolOutput
from pyvalue.poc.agent.tools import (
    READ_PAGE,
    SEARCH_PAGES,
    SHOW_STATEMENT,
    SHOW_SUM,
    looking_tools,
)
from pyvalue.poc.agent.tools import SPECS as FIRST_TRIAL_SPECS
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.load import Loaded
from pyvalue.poc.mapping import tag_key
from pyvalue.poc.pages import Pages
from pyvalue.poc2.doubts import judge
from pyvalue.poc2.form import ANSWER_PROPERTIES, parse_answer
from pyvalue.poc2.kinds import kinds_listed
from pyvalue.poc2.lines import Line, census, current_lines, found
from pyvalue.poc2.reading import wanted_days, years_of
from pyvalue.poc2.views import (
    MOST_LINES_OVER_TIME,
    census_text,
    judgement_text,
    over_time_text,
    profile_text,
    search_text,
)

LIST_LINES: str = "list_lines"
SHOW_LINES_OVER_TIME: str = "show_lines_over_time"
SEARCH_ALL_REPORTS: str = "search_all_reports"
TRY_LINES: str = "try_lines"
SUBMIT: str = "submit"
SHOW_COMPANY_PROFILE: str = "show_company_profile"
SUBMIT_KIND: str = "submit_kind"

# The two answers a model can give on short-term debt.
LINES: str = "lines"
CANNOT_TELL: str = "cannot_tell"


@dataclass(frozen=True, slots=True)
class Desk:
    """What a conversation about one company works on.

    Attributes:
        filings: The company and its reports.
        loaded: Its fiscal years, read with no figure.
        days: The days short-term debt is wanted on, the oldest first.
        lines: Every line the company states a balance for.
    """

    filings: CompanyFilings
    loaded: Loaded
    days: tuple[date, ...]
    lines: tuple[Line, ...]


def desk_of(filings: CompanyFilings) -> Desk:
    """Lay a company's reports out for its conversations: years, wanted days and lines."""
    loaded = years_of(filings)
    return Desk(filings, loaded, wanted_days(filings, loaded), census(filings))


def _words_schema(description: str) -> Mapping[str, object]:
    """Return the form of a tool that takes some words and nothing else."""
    return {
        "type": "object",
        "properties": {"words": {"type": "string", "description": description}},
        "required": ["words"],
        "additionalProperties": False,
    }


_SEARCH_WORDS: str = (
    "Words that all have to be in a line, found also inside longer words and whatever their "
    "capitals. Alternatives are separated by |, such as: commercial paper | current portion "
    "debt | short-term borrow. No wildcard signs."
)

_LIST_LINES: ToolSpec = ToolSpec(
    LIST_LINES,
    "List every line the company states a balance for, over all its reports and for the "
    "company as a whole: its printed name, its tag, whether it stands under current "
    "liabilities, elsewhere on a balance sheet or in a note only, the first and the last day "
    "it is stated on, on how many wanted days, and its newest amount. With words, only the "
    "lines that match. The whole list is in the opening words already.",
    _words_schema("Empty for every line. Else: " + _SEARCH_WORDS),
)

_SHOW_LINES_OVER_TIME: ToolSpec = ToolSpec(
    SHOW_LINES_OVER_TIME,
    "Show lines on every wanted day, quarter ends included, one row a line and one column a "
    "day, each amount from the newest report that states the day. Use it to see where a tag "
    "starts and stops, and whether two tags are the same line under two names.",
    {
        "type": "object",
        "properties": {
            "lines": {
                "type": "string",
                "description": (
                    "Empty for the lines under current liabilities. Tags separated by spaces, "
                    "as a tool showed them, for those lines wherever a report states them, in "
                    "a statement or a note. Or words, for the lines that match: " + _SEARCH_WORDS
                ),
            }
        },
        "required": ["lines"],
        "additionalProperties": False,
    },
)

_SEARCH_ALL_REPORTS: ToolSpec = ToolSpec(
    SEARCH_ALL_REPORTS,
    "Search every report of the company at once, yearly and quarterly: the tagged lines, each "
    "once with the days it is stated on, and the printed pages, report by report, each line "
    "with its page and its number. It says in which reports nothing is printed. Use it to "
    "find a figure the balance sheet does not print, and the line to quote where no tag "
    "gives it.",
    _words_schema(_SEARCH_WORDS),
)

_TRY_LINES: ToolSpec = ToolSpec(
    TRY_LINES,
    "Have code read a candidate answer and see what it gives: short-term debt on every wanted "
    "day, the lines each amount came from and where they stand, what refuses the answer, and "
    "the doubts to mend or to give a reason for. It changes nothing. Use it before you submit.",
    {
        "type": "object",
        "properties": dict(ANSWER_PROPERTIES),
        "required": list(ANSWER_PROPERTIES),
        "additionalProperties": False,
    },
    # Not held to its form by the API, as the answer itself is: the form is
    # large, and the API refuses a request that carries it twice as a strict
    # tool ("the compiled grammar is too large"; the first live try,
    # 2026-12-25). Nothing is lost by it: what is tried is read as strictly
    # by code (``form.parse_answer``), which tells the model what is wrong,
    # and trying keeps nothing.
)

_SUBMIT: ToolSpec = ToolSpec(
    SUBMIT,
    "Give your answer. With 'lines', code reads the answer and keeps it only if nothing "
    "refuses it and every doubt has a reason; else you are told why and may answer again. "
    "With 'cannot_tell' the company goes to a person, with your reason.",
    {
        "type": "object",
        "properties": {
            "answer": {
                "type": "string",
                "enum": [LINES, CANNOT_TELL],
                "description": "lines, or cannot_tell.",
            },
            **ANSWER_PROPERTIES,
            "reason": {
                "type": "string",
                "description": (
                    "What the answer rests on, in two or three sentences a person can check; "
                    "for cannot_tell, what is missing."
                ),
            },
        },
        "required": ["answer", *ANSWER_PROPERTIES, "reason"],
        "additionalProperties": False,
    },
    strict=True,
)

_SHOW_COMPANY_PROFILE: ToolSpec = ToolSpec(
    SHOW_COMPANY_PROFILE,
    "Show what says what kind of business the company is: the industry the SEC assigns it, "
    "its newest yearly balance sheet and the one five years before with each line's share of "
    "total assets, and the parts it reports by with their revenue and assets. It is in the "
    "opening words already.",
    {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
)

_SUBMIT_KIND: ToolSpec = ToolSpec(
    SUBMIT_KIND,
    "Give your answer on the kind of company. Code keeps it where it is consistent and its "
    "evidence is where you say; else you are told why and may answer again.",
    {
        "type": "object",
        "properties": {
            "kind": {"type": "string", "enum": kinds_listed(), "description": "The kind."},
            "left_out": {
                "type": "boolean",
                "description": "Whether the whole company is left out of the screen.",
            },
            "reason": {
                "type": "string",
                "description": "Why, with what you measured, in a few sentences.",
            },
            "tag": {
                "type": "string",
                "description": "A tagged line as evidence, as a tool showed it. Empty for none.",
            },
            "filing": {
                "type": "string",
                "description": "For a printed line as evidence: its report. Empty for none.",
            },
            "page": {"type": "string", "description": "The page's name. Empty for none."},
            "line": {"type": "integer", "description": "The line of the page. 0 for none."},
            "words": {
                "type": "string",
                "description": "Words that line prints, exactly. Empty for none.",
            },
        },
        "required": ["kind", "left_out", "reason", "tag", "filing", "page", "line", "words"],
        "additionalProperties": False,
    },
    strict=True,
)

_FIRST_TRIAL: Mapping[str, ToolSpec] = {spec.name: spec for spec in FIRST_TRIAL_SPECS}

# The tools of the conversation on short-term debt, in the order the model
# is told of them: the wide views first, one report next, the answer last.
DEBT_SPECS: tuple[ToolSpec, ...] = (
    _LIST_LINES,
    _SHOW_LINES_OVER_TIME,
    _SEARCH_ALL_REPORTS,
    _FIRST_TRIAL[SHOW_STATEMENT],
    _FIRST_TRIAL[SHOW_SUM],
    _FIRST_TRIAL[SEARCH_PAGES],
    _FIRST_TRIAL[READ_PAGE],
    _TRY_LINES,
    _SUBMIT,
)

# The tools of the conversation on the kind of company.
KIND_SPECS: tuple[ToolSpec, ...] = (
    _SHOW_COMPANY_PROFILE,
    _SEARCH_ALL_REPORTS,
    _FIRST_TRIAL[SHOW_STATEMENT],
    _FIRST_TRIAL[SEARCH_PAGES],
    _FIRST_TRIAL[READ_PAGE],
    _SUBMIT_KIND,
)


def _chosen(desk: Desk, asked: str) -> tuple[tuple[Line, ...], str]:
    """Return the lines ``show_lines_over_time`` is asked for, and what to call them."""
    if not asked:
        return current_lines(desk.lines), "The lines under current liabilities."
    if ":" in asked:
        # Tags, as a tool showed them: every one is looked up, and one that
        # no report states is told back by its absence from the rows.
        keys = {tag_key(tag) for tag in asked.replace(",", " ").split()}
        chosen = tuple(line for line in desk.lines if line.key in keys)
        missing = sorted(keys - {line.key for line in chosen})
        head = "The lines asked for."
        if missing:
            head += f" No report states a balance for: {', '.join(missing)}."
        return chosen, head
    matching = found(desk.lines, asked)
    head = f"{len(matching)} lines with '{asked}'."
    if len(matching) > MOST_LINES_OVER_TIME:
        head += f" The first {MOST_LINES_OVER_TIME} are shown."
    return matching[:MOST_LINES_OVER_TIME], head


def debt_tools(desk: Desk, pages: Pages) -> dict[str, Tool]:
    """Return the tools of the conversation on short-term debt that look and try.

    Args:
        desk: The company, laid out.
        pages: The company's saved pages, shared with the tool that gives
            the answer: a page is read when first asked for, and kept.
    """
    looking = looking_tools(desk.filings, desk.loaded, pages)

    def list_lines(arguments: Mapping[str, object]) -> ToolOutput:
        words = text_of(arguments, "words")
        lines = found(desk.lines, words) if words else desk.lines
        return ToolOutput(census_text(lines, desk.days))

    def show_lines_over_time(arguments: Mapping[str, object]) -> ToolOutput:
        lines, head = _chosen(desk, text_of(arguments, "lines"))
        return ToolOutput(over_time_text(lines, desk.days, head))

    def search_all_reports(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(
            search_text(desk.filings, pages, desk.lines, desk.days, text_of(arguments, "words"))
        )

    def try_lines(arguments: Mapping[str, object]) -> ToolOutput:
        answer, reasons = parse_answer(arguments)
        judgement = judge(desk.filings, desk.lines, desk.days, answer, reasons, pages)
        return ToolOutput(judgement_text(judgement, reasons))

    return {
        LIST_LINES: list_lines,
        SHOW_LINES_OVER_TIME: show_lines_over_time,
        SEARCH_ALL_REPORTS: search_all_reports,
        SHOW_STATEMENT: looking[SHOW_STATEMENT],
        SHOW_SUM: looking[SHOW_SUM],
        SEARCH_PAGES: looking[SEARCH_PAGES],
        READ_PAGE: looking[READ_PAGE],
        TRY_LINES: try_lines,
    }


def kind_tools(desk: Desk, pages: Pages) -> dict[str, Tool]:
    """Return the tools of the conversation on the kind of company that look.

    Args:
        desk: The company, laid out.
        pages: The company's saved pages, shared with the tool that gives
            the answer.
    """
    looking = looking_tools(desk.filings, desk.loaded, pages)

    def show_company_profile(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(profile_text(desk.filings))

    def search_all_reports(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(
            search_text(desk.filings, pages, desk.lines, desk.days, text_of(arguments, "words"))
        )

    return {
        SHOW_COMPANY_PROFILE: show_company_profile,
        SEARCH_ALL_REPORTS: search_all_reports,
        SHOW_STATEMENT: looking[SHOW_STATEMENT],
        SEARCH_PAGES: looking[SEARCH_PAGES],
        READ_PAGE: looking[READ_PAGE],
    }
