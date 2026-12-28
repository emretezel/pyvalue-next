"""The tools of the second trial's conversations (ADR 0139, 0140, 0141).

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

The tools of a conversation on a figure are made for that figure (ADR 0141):
the form of an answer and the words of the two tools that take one say its
name, and the lines shown when nothing is asked for are those of its place.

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
from pyvalue.poc2.form import answer_properties, parse_answer
from pyvalue.poc2.judgement import judge
from pyvalue.poc2.kinds import kinds_listed
from pyvalue.poc2.lines import (
    Line,
    Side,
    census,
    found,
    in_order,
    never_whole,
    parts_of,
    printed_by_parts,
)
from pyvalue.poc2.reading import wanted_days, years_of
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.views import (
    MOST_LINES_OVER_TIME,
    MOST_PARTS_OVER_TIME,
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

# The two answers a model can give on a figure.
LINES: str = "lines"
CANNOT_TELL: str = "cannot_tell"


@dataclass(frozen=True, slots=True)
class Desk:
    """What a conversation about one company works on.

    Attributes:
        filings: The company and its reports.
        loaded: Its fiscal years, read with no figure.
        days: The days a balance is wanted on, the oldest first.
        lines: Every line the company states a balance for, as a whole.
        parts: The parts of every line a balance sheet prints by parts of
            the company only, each a line of its own (ADR 0140), by the side
            of the balance sheet they stand on. Of what the company owns and
            of its owners' share, only where a wanted day has no amount for
            the company as a whole (ADR 0143).
    """

    filings: CompanyFilings
    loaded: Loaded
    days: tuple[date, ...]
    lines: tuple[Line, ...]
    parts: Mapping[Side, tuple[Line, ...]]

    def listed(self, spec: FigureSpec) -> tuple[Line, ...]:
        """Every line the agent is shown in a list, in a conversation on a figure.

        Those of the whole company, and the parts of the lines printed by
        parts only on the figure's side of the balance sheet.
        """
        return in_order((*self.lines, *self.parts[spec.place.side]))


def desk_of(filings: CompanyFilings) -> Desk:
    """Lay a company's reports out for its conversations: years, wanted days and lines."""
    loaded = years_of(filings)
    days = wanted_days(filings, loaded)
    lines = census(filings)
    return Desk(
        filings,
        loaded,
        days,
        lines,
        {
            Side.OWED: printed_by_parts(filings),
            **{
                side: never_whole(printed_by_parts(filings, side), lines, days)
                for side in (Side.OWNED, Side.OWNERS)
            },
        },
    )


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
    "it is stated on, on how many wanted days, and its newest amount. A line a balance sheet "
    "prints by parts of the company only is listed once for each part, as tag[part]. With "
    "words, only the lines that match. The opening words list the lines that can be the "
    "figure; with no words this lists every line, those of assets, of equity and of every "
    "note included.",
    _words_schema("Empty for every line. Else: " + _SEARCH_WORDS),
)


def _show_lines_over_time(spec: FigureSpec) -> ToolSpec:
    """Return the tool that shows lines on every wanted day, for a figure."""
    return ToolSpec(
        SHOW_LINES_OVER_TIME,
        "Show lines on every wanted day, quarter ends included, one row a line and one column a "
        "day, each amount from the newest report that states the day. Use it to see where a tag "
        "starts and stops, and whether two tags are the same line under two names. Asked for a "
        "tag, it shows the parts of the company the tag is stated for as well, each as "
        "tag[part]: use it to see every way a company has spelled a part over the years.",
        {
            "type": "object",
            "properties": {
                "lines": {
                    "type": "string",
                    "description": (
                        f"Empty for {spec.place.shown}. Tags separated by spaces, "
                        "as a tool showed them and without a part, for those lines and their "
                        "parts wherever a report states them, in a statement or a note. Or "
                        "words, for the lines that match: " + _SEARCH_WORDS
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


def _try_lines(spec: FigureSpec) -> ToolSpec:
    """Return the tool that has code read a candidate answer on a figure."""
    properties = answer_properties(spec)
    return ToolSpec(
        TRY_LINES,
        f"Have code read a candidate answer and see what it gives: {spec.name} on every wanted "
        "day, the lines each amount came from and where they stand, what refuses the answer, and "
        "the doubts to mend or to give a reason for. It changes nothing. Use it before you submit.",
        {
            "type": "object",
            "properties": dict(properties),
            "required": list(properties),
            "additionalProperties": False,
        },
        # Not held to its form by the API, as the answer itself is: the form is
        # large, and the API refuses a request that carries it twice as a strict
        # tool ("the compiled grammar is too large"; the first live try,
        # 2026-12-25). Nothing is lost by it: what is tried is read as strictly
        # by code (``form.parse_answer``), which tells the model what is wrong,
        # and trying keeps nothing.
    )


def _submit(spec: FigureSpec) -> ToolSpec:
    """Return the tool that gives the answer on a figure."""
    properties = answer_properties(spec)
    return ToolSpec(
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
                **properties,
                "reason": {
                    "type": "string",
                    "description": (
                        "What the answer rests on, in two or three sentences a person can check; "
                        "for cannot_tell, what is missing."
                    ),
                },
            },
            "required": ["answer", *properties, "reason"],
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


def figure_specs(spec: FigureSpec) -> tuple[ToolSpec, ...]:
    """Return the tools of the conversation on a figure, as the model is told of them.

    In the order it is told: the wide views first, one report next, the
    answer last. A short exchange has no tool to try an answer: the form of
    an answer is most of what the tools take, and giving an answer that is
    not kept says all that trying it does (ADR 0143).

    Args:
        spec: The figure.
    """
    return (
        _LIST_LINES,
        _show_lines_over_time(spec),
        _SEARCH_ALL_REPORTS,
        _FIRST_TRIAL[SHOW_STATEMENT],
        _FIRST_TRIAL[SHOW_SUM],
        _FIRST_TRIAL[SEARCH_PAGES],
        _FIRST_TRIAL[READ_PAGE],
        *(() if spec.short else (_try_lines(spec),)),
        _submit(spec),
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


def _largest(lines: tuple[Line, ...], days: tuple[date, ...], most: int) -> tuple[Line, ...]:
    """Return the lines with the largest amount on a wanted day, in the order of the list."""
    wanted = set(days)

    def size(line: Line) -> int:
        return max(
            (abs(each.value) for day, each in line.by_day.items() if day in wanted), default=0
        )

    kept = sorted(lines, key=lambda line: (-size(line), line.written))[:most]
    return in_order(kept)


def _chosen(spec: FigureSpec, desk: Desk, asked: str) -> tuple[tuple[Line, ...], str]:
    """Return the lines ``show_lines_over_time`` is asked for, and what to call them."""
    if not asked:
        return spec.place.lines(desk.listed(spec)), f"{spec.place.shown.capitalize()}."
    if ":" in asked:
        # Tags, as a tool showed them, a part in square brackets passed over:
        # every one is looked up, for the company as a whole and for each
        # part a report states it for. A tag stated by parts only is not "no
        # report states a balance": Ford's debt payable within one year is on
        # every one of its balance sheets (ADR 0140).
        keys = {tag_key(tag.partition("[")[0]) for tag in asked.replace(",", " ").split()}
        whole = tuple(line for line in desk.lines if line.key in keys)
        parts = parts_of(desk.filings, keys)
        shown = _largest(parts, desk.days, MOST_PARTS_OVER_TIME)
        missing = sorted(keys - {line.key for line in (*whole, *parts)})
        head = "The lines asked for."
        if parts:
            head += (
                f" {len(shown)} of the {len(parts)} parts of the company they are stated for "
                "are shown, the largest, each as tag[part]."
            )
        if missing:
            head += f" No report states a balance for: {', '.join(missing)}."
        return in_order((*whole, *shown)), head
    matching = found(desk.listed(spec), asked)
    head = f"{len(matching)} lines with '{asked}'."
    if len(matching) > MOST_LINES_OVER_TIME:
        head += f" The first {MOST_LINES_OVER_TIME} are shown."
    return matching[:MOST_LINES_OVER_TIME], head


def figure_tools(spec: FigureSpec, desk: Desk, pages: Pages) -> dict[str, Tool]:
    """Return the tools of the conversation on a figure that look and try.

    Args:
        spec: The figure.
        desk: The company, laid out.
        pages: The company's saved pages, shared with the tool that gives
            the answer: a page is read when first asked for, and kept.
    """
    looking = looking_tools(desk.filings, desk.loaded, pages)
    every = desk.listed(spec)

    def list_lines(arguments: Mapping[str, object]) -> ToolOutput:
        words = text_of(arguments, "words")
        lines = found(every, words) if words else every
        return ToolOutput(census_text(lines, desk.days))

    def show_lines_over_time(arguments: Mapping[str, object]) -> ToolOutput:
        lines, head = _chosen(spec, desk, text_of(arguments, "lines"))
        return ToolOutput(over_time_text(lines, desk.days, head))

    def search_all_reports(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(
            search_text(desk.filings, pages, desk.lines, desk.days, text_of(arguments, "words"))
        )

    def try_lines(arguments: Mapping[str, object]) -> ToolOutput:
        answer, reasons = parse_answer(spec, arguments)
        judgement = judge(desk.filings, every, desk.days, answer, reasons, pages)
        return ToolOutput(judgement_text(spec.name, judgement, reasons))

    tools: dict[str, Tool] = {
        LIST_LINES: list_lines,
        SHOW_LINES_OVER_TIME: show_lines_over_time,
        SEARCH_ALL_REPORTS: search_all_reports,
        SHOW_STATEMENT: looking[SHOW_STATEMENT],
        SHOW_SUM: looking[SHOW_SUM],
        SEARCH_PAGES: looking[SEARCH_PAGES],
        READ_PAGE: looking[READ_PAGE],
    }
    if not spec.short:
        tools[TRY_LINES] = try_lines
    return tools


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
