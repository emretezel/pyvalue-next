"""The fixer's tools: what the model may ask for, and what each gives (ADR 0068, ADR 0070).

Seven tools, and nothing else: the model has no file, no shell and no web.

- ``show_statement``, ``search_lines`` and ``show_history`` show what the
  company's reports state as tagged data (``views``).
- ``search_pages`` and ``read_page`` show the pages a person reads, where
  they are saved with a report (``pages``, ADR 0070).
- ``try_rows`` loads and checks the company with a candidate answer and says
  what code would do with it (``accept``): the same judgement an answer
  gets.
- ``submit`` gives the answer. It ends the case, and is the fixer's own
  (``fixer``); its description and the form of its arguments are here.

The form of an answer, a row and a page amount, and its strict reading are
in ``answer_form``.

Five of the seven only look at the reports and know no case
(``looking_tools``): the second trial offers them in conversations of its
own (ADR 0139).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from pyvalue.poc.accept import Trial, try_rows
from pyvalue.poc.agent.answer_form import (
    AMOUNTS_PROPERTY,
    ROWS_PROPERTY,
    parse_amounts,
    parse_rows,
    text_of,
    whole_of,
)
from pyvalue.poc.agent.conversation import ToolSpec
from pyvalue.poc.agent.loop import Tool, ToolError, ToolOutput
from pyvalue.poc.agent.pages import found, found_everywhere, part
from pyvalue.poc.agent.views import (
    figure_history,
    find_report,
    lines,
    millions,
    problems_text,
    statement,
    sum_history,
    tag_history,
)
from pyvalue.poc.cases import Case
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Loaded
from pyvalue.poc.mapping import PlainMapping
from pyvalue.poc.output import Checked
from pyvalue.poc.overrides import AgentRow
from pyvalue.poc.page_amounts import PageAmount
from pyvalue.poc.pages import PageError, Pages
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

SHOW_STATEMENT: str = "show_statement"
SEARCH_LINES: str = "search_lines"
SHOW_HISTORY: str = "show_history"
SHOW_SUM: str = "show_sum"
SEARCH_PAGES: str = "search_pages"
READ_PAGE: str = "read_page"
TRY_ROWS: str = "try_rows"
SUBMIT: str = "submit"

# The answers a model can give.
ROWS: str = "rows"
CANNOT_TELL: str = "cannot_tell"


@dataclass(frozen=True, slots=True)
class Desk:
    """What the fixer works on in one case.

    Attributes:
        filings: The company and its reports.
        mapping: The plain mapping.
        kept: The rows already kept for the company.
        case: The case.
        before: The company loaded and checked with the rows and the page
            amounts kept so far.
        kept_amounts: The page amounts already kept for the company.
    """

    filings: CompanyFilings
    mapping: PlainMapping
    kept: tuple[AgentRow, ...]
    case: Case
    before: Checked
    kept_amounts: tuple[PageAmount, ...] = ()


SPECS: tuple[ToolSpec, ...] = (
    ToolSpec(
        SHOW_STATEMENT,
        "Show one statement of one report as the company prints it: each line with its label, "
        "its tag and its amounts by column, and the sums the report states. Use it to read "
        "what a line is called and where it stands. Look at an old report and a new one: a "
        "company changes its tags over the years.",
        {
            "type": "object",
            "properties": {
                "filing": {
                    "type": "string",
                    "description": "The filing number of the report, from the list in the case.",
                },
                "statement": {
                    "type": "string",
                    "enum": [kind.value for kind in StatementKind],
                    "description": "Which statement.",
                },
            },
            "required": ["filing", "statement"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        SEARCH_LINES,
        "Find lines in all of the company's reports, notes included, whose label or tag holds "
        "the words given. For each: its tag, its newest label, the statement it stands on or "
        "'a note only', and its amounts for the newest fiscal years.",
        {
            "type": "object",
            "properties": {
                "words": {
                    "type": "string",
                    "description": "Words to look for, such as: interest expense.",
                }
            },
            "required": ["words"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        SHOW_HISTORY,
        "Show one figure, or one tag, by fiscal year. For a figure: its amount as loaded, the "
        "tags and the report each amount rests on, the trailing twelve months and the newest "
        "quarters. For a tag: its amount in each fiscal year, to see in which years the company "
        "uses it.",
        {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "A figure's name, such as capital_expenditure, or a tag.",
                }
            },
            "required": ["name"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        SHOW_SUM,
        "Show the lines a total adds in the report's own sum, for each of the ten fiscal "
        "years in one table: each line's tag, label, the sign it is added with, and its amount "
        "in each year. Use it where a figure is made of a statement's lines, to see which "
        "lines, under which tags, in every year at once, rather than opening one report "
        "after another. A total is a line show_statement shows followed by = and its parts.",
        {
            "type": "object",
            "properties": {
                "total": {
                    "type": "string",
                    "description": (
                        "The total's tag, such as "
                        "us-gaap:NetCashProvidedByUsedInOperatingActivities."
                    ),
                }
            },
            "required": ["total"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        SEARCH_PAGES,
        "Find lines in the pages of one report as a person reads them: the page the company "
        "filed, not the tagged data. Give words of a label, a number as printed (25,424), or a "
        "tag's name. Each line found comes with its page and line number, the tags of its "
        "amounts where the page carries them (reports filed since about 2020), and the head "
        "of its table, which says the columns and the scale. Use it to see whether a line is "
        "printed at all, what the words around a label say, and what a line the tagged data "
        "gives only by a breakdown looks like in print. Leave the filing empty to search "
        "the pages of every yearly report at once, newest first, a few lines from each: one "
        "search for ten years.",
        {
            "type": "object",
            "properties": {
                "filing": {
                    "type": "string",
                    "description": (
                        "The filing number of the report, from the list in the case; empty "
                        "for every yearly report."
                    ),
                },
                "words": {
                    "type": "string",
                    "description": (
                        "What to look for, such as: cost of revenues. Every word has to be in "
                        "the line."
                    ),
                },
                "page": {
                    "type": "string",
                    "description": (
                        "A page's name, to look in that page only: an exhibit, or a PDF. Leave "
                        "it empty to look in the report itself and, where the company files "
                        "its annual report as an exhibit, in that."
                    ),
                },
            },
            "required": ["filing", "words", "page"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        READ_PAGE,
        "Read a part of one page of a report from a line on, about 80 lines: a statement as "
        "printed, or a note. Take the page and the line from search_pages.",
        {
            "type": "object",
            "properties": {
                "filing": {
                    "type": "string",
                    "description": "The filing number of the report.",
                },
                "page": {
                    "type": "string",
                    "description": "The page's name, as search_pages showed it.",
                },
                "line": {
                    "type": "integer",
                    "description": "The number of the first line to read.",
                },
            },
            "required": ["filing", "page", "line"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        TRY_ROWS,
        "Load and check the company with a candidate answer, rows and page amounts, and see "
        "what code would do with it: kept or refused and why, which amounts change, which "
        "problems go and which come. It changes nothing. Use it before you submit.",
        {
            "type": "object",
            "properties": {"rows": ROWS_PROPERTY, "page_amounts": AMOUNTS_PROPERTY},
            "required": ["rows", "page_amounts"],
            "additionalProperties": False,
        },
        strict=True,
    ),
    ToolSpec(
        SUBMIT,
        "Give your answer to the case. With 'rows', code tries the rows and the page amounts "
        "and keeps them only if its check holds; if it refuses them you are told why and may "
        "answer once more. With 'cannot_tell' the case goes to a person, with your reason.",
        {
            "type": "object",
            "properties": {
                "answer": {
                    "type": "string",
                    "enum": [ROWS, CANNOT_TELL],
                    "description": "rows, or cannot_tell.",
                },
                "rows": ROWS_PROPERTY,
                "page_amounts": AMOUNTS_PROPERTY,
                "label": {
                    "type": "string",
                    "description": (
                        "The words the company prints for the line your answer rests on, as a "
                        "tool showed them."
                    ),
                },
                "filing": {
                    "type": "string",
                    "description": "The filing number of the report those words are in.",
                },
                "reason": {
                    "type": "string",
                    "description": "Why, in two or three sentences a person can check.",
                },
            },
            "required": ["answer", "rows", "page_amounts", "label", "filing", "reason"],
            "additionalProperties": False,
        },
        strict=True,
    ),
)


def trial_text(trial: Trial) -> str:
    """Write what trying an answer gave, for the model."""
    out = ["Code would keep this answer." if trial.kept else "Code would refuse this answer:"]
    out.extend(f"- {reason}" for reason in trial.refusals)
    if trial.changes:
        out.append("Amounts that change, in millions (before -> with the answer):")
        out.extend(
            f"- {change.figure.value}, {change.period} to {change.last_day}: "
            f"{millions(change.before)} -> {millions(change.after)}"
            for change in trial.changes
        )
    elif trial.after is not None:
        out.append("No amount of a fiscal year or of the newest period changes.")
    out.append(f"Problems that go: {len(trial.difference.gone)}")
    out.append("Problems that come:")
    out.append(problems_text(trial.difference.new))
    return "\n".join(out)


def looking_tools(
    filings: CompanyFilings, loaded: Loaded, pages: Pages | None = None
) -> dict[str, Tool]:
    """Return the five tools that only look at a company's reports.

    They show a statement, find tagged lines, show a total's parts, and
    search and read the saved pages. None of them knows a case, a problem or
    a mapping: what they need is the reports and the company's fiscal years.
    So a conversation that is not about a case of the first trial can offer
    them too (ADR 0139).

    Args:
        filings: The company and its reports.
        loaded: The company's figures, read for its fiscal years alone.
        pages: The company's saved pages, where the caller shares them with
            another tool; a page is read when it is first asked for, and
            kept.
    """
    pages = Pages() if pages is None else pages

    def shown(view: Callable[[], str]) -> ToolOutput:
        """Show what a page view gives; a page that is not there is told back to the model."""
        try:
            return ToolOutput(view())
        except PageError as failure:
            raise ToolError(str(failure)) from None

    def report_of(arguments: Mapping[str, object]) -> Report:
        filing = text_of(arguments, "filing")
        report = find_report(filings, filing)
        if report is None:
            raise ToolError(
                f"{filings.company.name} has no report with the filing number '{filing}'. "
                "Take one from the list in the case."
            )
        return report

    def show_statement(arguments: Mapping[str, object]) -> ToolOutput:
        report = report_of(arguments)
        try:
            kind = StatementKind(text_of(arguments, "statement"))
        except ValueError:
            names = ", ".join(kind.value for kind in StatementKind)
            raise ToolError(f"'statement' has to be one of: {names}.") from None
        return ToolOutput(statement(report, kind))

    def search_lines(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(lines(filings, text_of(arguments, "words")))

    def show_sum(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(sum_history(filings, loaded, text_of(arguments, "total")))

    def search_pages(arguments: Mapping[str, object]) -> ToolOutput:
        page = arguments.get("page", "")
        if not isinstance(page, str):
            raise ToolError("'page' has to be a page's name, or left out.")
        words = text_of(arguments, "words")
        filing = arguments.get("filing", "")
        if isinstance(filing, str) and not filing.strip():
            # Every yearly report at once (ADR 0087).
            return shown(lambda: found_everywhere(pages, filings.reports, words))
        report = report_of(arguments)
        return shown(lambda: found(pages, report, words, page.strip()))

    def read_page(arguments: Mapping[str, object]) -> ToolOutput:
        report = report_of(arguments)
        name = text_of(arguments, "page")
        line = whole_of(arguments, "line")
        return shown(lambda: part(pages, report, name, line))

    return {
        SHOW_STATEMENT: show_statement,
        SEARCH_LINES: search_lines,
        SHOW_SUM: show_sum,
        SEARCH_PAGES: search_pages,
        READ_PAGE: read_page,
    }


def reading_tools(desk: Desk, pages: Pages | None = None) -> dict[str, Tool]:
    """Return the seven tools that look and try, for one case.

    Five of them only look at the reports (``looking_tools``). The other two
    know the case: the history of a figure as the trial loaded it, and the
    trying of an answer.

    Args:
        desk: The case.
        pages: The company's saved pages, where the caller shares them with
            the answer tool; a page is read when it is first asked for, and
            kept for the case.
    """
    pages = Pages() if pages is None else pages
    looking = looking_tools(desk.filings, desk.before.loaded, pages)

    def show_history(arguments: Mapping[str, object]) -> ToolOutput:
        name = text_of(arguments, "name")
        if ":" in name:
            return ToolOutput(tag_history(desk.filings, desk.before.loaded, name))
        try:
            return ToolOutput(figure_history(desk.before, Figure(name)))
        except ValueError:
            raise ToolError(
                f"'{name}' is neither a figure nor a tag. A tag has a vocabulary, as in "
                "us-gaap:Revenues."
            ) from None

    def try_them(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(
            trial_text(try_answer(desk, parse_rows(arguments), parse_amounts(arguments), pages))
        )

    # In the order the model is told of them (``SPECS``).
    return {
        SHOW_STATEMENT: looking[SHOW_STATEMENT],
        SEARCH_LINES: looking[SEARCH_LINES],
        SHOW_HISTORY: show_history,
        SHOW_SUM: looking[SHOW_SUM],
        SEARCH_PAGES: looking[SEARCH_PAGES],
        READ_PAGE: looking[READ_PAGE],
        TRY_ROWS: try_them,
    }


def try_answer(
    desk: Desk,
    rows: Sequence[AgentRow],
    amounts: Sequence[PageAmount] = (),
    pages: Pages | None = None,
) -> Trial:
    """Try some rows and page amounts as an answer to the desk's case."""
    return try_rows(
        desk.filings,
        desk.mapping,
        desk.kept,
        desk.case,
        rows,
        desk.before,
        kept_amounts=desk.kept_amounts,
        proposed_amounts=amounts,
        pages=pages,
    )
