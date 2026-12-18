"""The fixer's tools: what the model may ask for, and how its rows are read (ADR 0068, ADR 0070).

Seven tools, and nothing else: the model has no file, no shell and no web.

- ``show_statement``, ``search_lines`` and ``show_history`` show what the
  company's reports state as tagged data (``views``).
- ``search_pages`` and ``read_page`` show the pages a person reads, where
  they are saved with a report (``pages``, ADR 0070).
- ``try_rows`` loads and checks the company with candidate rows and says
  what code would do with them (``accept``): the same judgement an answer
  gets.
- ``submit`` gives the answer. It ends the case, and is the fixer's own
  (``fixer``); its description and the form of its arguments are here.

A row arrives as the model wrote it and is read strictly: a figure that is
no figure, a tag without a vocabulary or a day that is no day is told back
to the model as an error, never guessed at. A row has no place for an
amount, so none can be given.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.accept import Trial, try_rows
from pyvalue.poc.agent.conversation import ToolSpec
from pyvalue.poc.agent.loop import Tool, ToolError, ToolOutput
from pyvalue.poc.agent.pages import Pages, found, part
from pyvalue.poc.agent.views import (
    figure_history,
    find_report,
    lines,
    millions,
    problems_text,
    statement,
    tag_history,
)
from pyvalue.poc.cases import Case
from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import PlainMapping, Term
from pyvalue.poc.output import Checked
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import STATEMENT_FIGURES, Figure

SHOW_STATEMENT: str = "show_statement"
SEARCH_LINES: str = "search_lines"
SHOW_HISTORY: str = "show_history"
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
        before: The company loaded and checked with the rows kept so far.
    """

    filings: CompanyFilings
    mapping: PlainMapping
    kept: tuple[AgentRow, ...]
    case: Case
    before: Checked


# The form of one row. Every property is required and nothing else is
# allowed, so that the model's rows are held to it exactly. There is no
# property for an amount.
_ROW: Mapping[str, object] = {
    "type": "object",
    "properties": {
        "figure": {
            "type": "string",
            "enum": sorted(figure.value for figure in STATEMENT_FIGURES),
            "description": "The figure the row is about.",
        },
        "kind": {
            "type": "string",
            "enum": [kind.value for kind in RowKind],
            "description": (
                "read_as: the figure is the sum of the tags named. not_printed: the company "
                "prints no line with this figure's meaning. as_loaded: you looked, and the "
                "figure is right as it is loaded."
            ),
        },
        "tags": {
            "type": "array",
            "description": "For read_as, the tags; empty for the other kinds.",
            "items": {
                "type": "object",
                "properties": {
                    "tag": {
                        "type": "string",
                        "description": "A tag as a tool showed it, such as us-gaap:Revenues.",
                    },
                    "sign": {
                        "type": "string",
                        "enum": ["+", "-"],
                        "description": "+ where the amount is added, - where it is taken away.",
                    },
                    "part": {
                        "type": "string",
                        "description": (
                            "Empty for the company as a whole. For a line a report gives only "
                            "by a breakdown, the part to read, as a tool showed it, such as "
                            "srt:ProductOrServiceAxis=us-gaap:ProductMember."
                        ),
                    },
                },
                "required": ["tag", "sign", "part"],
                "additionalProperties": False,
            },
        },
        "since": {
            "type": "string",
            "description": (
                "The first day a period may end on for the row to hold, as 2022-01-01. Empty "
                "for from the first period."
            ),
        },
        "until": {
            "type": "string",
            "description": "The last such day. Empty for to the newest period.",
        },
    },
    "required": ["figure", "kind", "tags", "since", "until"],
    "additionalProperties": False,
}

_ROWS_PROPERTY: Mapping[str, object] = {
    "type": "array",
    "items": _ROW,
    "description": "The rows of the answer. Together they are tried, and kept or refused, as one.",
}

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
        SEARCH_PAGES,
        "Find lines in the pages of one report as a person reads them: the page the company "
        "filed, not the tagged data. Give words of a label, a number as printed (25,424), or a "
        "tag's name. Each line found comes with its page and line number, the tags of its "
        "amounts where the page carries them (reports filed since about 2020), and the head "
        "of its table, which says the columns and the scale. Use it to see whether a line is "
        "printed at all, what the words around a label say, and what a line the tagged data "
        "gives only by a breakdown looks like in print.",
        {
            "type": "object",
            "properties": {
                "filing": {
                    "type": "string",
                    "description": "The filing number of the report, from the list in the case.",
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
        "Load and check the company with candidate rows, and see what code would do with them: "
        "kept or refused and why, which amounts change, which problems go and which come. It "
        "changes nothing. Use it before you submit.",
        {
            "type": "object",
            "properties": {"rows": _ROWS_PROPERTY},
            "required": ["rows"],
            "additionalProperties": False,
        },
        strict=True,
    ),
    ToolSpec(
        SUBMIT,
        "Give your answer to the case. With 'rows', code tries the rows and keeps them only if "
        "its check holds; if it refuses them you are told why and may answer once more. With "
        "'cannot_tell' the case goes to a person, with your reason.",
        {
            "type": "object",
            "properties": {
                "answer": {
                    "type": "string",
                    "enum": [ROWS, CANNOT_TELL],
                    "description": "rows, or cannot_tell.",
                },
                "rows": _ROWS_PROPERTY,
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
            "required": ["answer", "rows", "label", "filing", "reason"],
            "additionalProperties": False,
        },
        strict=True,
    ),
)


def text_of(arguments: Mapping[str, object], name: str) -> str:
    """Return an argument that has to be text.

    Raises:
        ToolError: If it is missing or something else.
    """
    value = arguments.get(name)
    if not isinstance(value, str):
        raise ToolError(f"'{name}' has to be given, as text.")
    return value.strip()


def whole_of(arguments: Mapping[str, object], name: str) -> int:
    """Return an argument that has to be a whole number.

    A model sometimes writes a number as text; digits are taken as the
    number they spell.

    Raises:
        ToolError: If it is missing or something else.
    """
    value = arguments.get(name)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    # A truth value is a whole number to Python, and never meant as one.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ToolError(f"'{name}' has to be given, as a whole number.")
    return value


def _day(value: object, name: str) -> date | None:
    """Read a day of a row; None for an empty one."""
    if not isinstance(value, str):
        raise ToolError(f"'{name}' has to be a day written as 2022-01-01, or empty.")
    if not value.strip():
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise ToolError(f"'{value}' is not a day written as 2022-01-01.") from None


def parse_rows(arguments: Mapping[str, object]) -> tuple[AgentRow, ...]:
    """Read the rows of a tool call, strictly.

    Raises:
        ToolError: If anything is not what the form asks for. The words say
            what, so that the model can write the row again.
    """
    given = arguments.get("rows")
    if not isinstance(given, list):
        raise ToolError("'rows' has to be a list of rows.")
    rows: list[AgentRow] = []
    for each in given:
        if not isinstance(each, dict):
            raise ToolError("A row has to be an object with figure, kind, tags, since and until.")
        try:
            figure = Figure(str(each.get("figure")))
            kind = RowKind(str(each.get("kind")))
        except ValueError:
            raise ToolError(
                f"'{each.get('figure')}' with kind '{each.get('kind')}' is not a figure with a "
                "kind of row."
            ) from None
        if figure not in STATEMENT_FIGURES:
            raise ToolError(f"{figure.value} is a share count, which the trial does not read.")
        tags = each.get("tags")
        if not isinstance(tags, list):
            raise ToolError("'tags' has to be a list, empty where the row names no tag.")
        terms: list[Term] = []
        for tag in tags:
            name = tag.get("tag") if isinstance(tag, dict) else None
            sign = tag.get("sign") if isinstance(tag, dict) else None
            # A row written before a tag could name a part has none.
            part = tag.get("part", "") if isinstance(tag, dict) else None
            if (
                not isinstance(name, str)
                or ":" not in name
                or sign not in ("+", "-")
                or not isinstance(part, str)
            ):
                raise ToolError(
                    "A tag is written as a tool showed it, such as us-gaap:Revenues, with the "
                    "sign + or -, and with its part where the line is given only by a "
                    "breakdown, else an empty part."
                )
            terms.append(Term(name.strip(), 1 if sign == "+" else -1, part.strip() or None))
        try:
            rows.append(
                AgentRow(
                    figure,
                    kind,
                    tuple(terms),
                    _day(each.get("since"), "since"),
                    _day(each.get("until"), "until"),
                )
            )
        except PocError as failure:
            raise ToolError(str(failure)) from None
    return tuple(rows)


def trial_text(trial: Trial) -> str:
    """Write what trying some rows gave, for the model."""
    out = ["Code would keep these rows." if trial.kept else "Code would refuse these rows:"]
    out.extend(f"- {reason}" for reason in trial.refusals)
    if trial.changes:
        out.append("Amounts that change, in millions (before -> with the rows):")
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


def reading_tools(desk: Desk) -> dict[str, Tool]:
    """Return the six tools that look and try, for one case."""
    # A page is read when it is first asked for, and kept for the case.
    pages = Pages()

    def report_of(arguments: Mapping[str, object]) -> Report:
        filing = text_of(arguments, "filing")
        report = find_report(desk.filings, filing)
        if report is None:
            raise ToolError(
                f"{desk.filings.company.name} has no report with the filing number '{filing}'. "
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
        return ToolOutput(lines(desk.filings, text_of(arguments, "words")))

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

    def search_pages(arguments: Mapping[str, object]) -> ToolOutput:
        page = arguments.get("page", "")
        if not isinstance(page, str):
            raise ToolError("'page' has to be a page's name, or left out.")
        return ToolOutput(
            found(pages, report_of(arguments), text_of(arguments, "words"), page.strip())
        )

    def read_page(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(
            part(
                pages,
                report_of(arguments),
                text_of(arguments, "page"),
                whole_of(arguments, "line"),
            )
        )

    def try_them(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(trial_text(try_answer(desk, parse_rows(arguments))))

    return {
        SHOW_STATEMENT: show_statement,
        SEARCH_LINES: search_lines,
        SHOW_HISTORY: show_history,
        SEARCH_PAGES: search_pages,
        READ_PAGE: read_page,
        TRY_ROWS: try_them,
    }


def try_answer(desk: Desk, rows: Sequence[AgentRow]) -> Trial:
    """Try some rows as an answer to the desk's case."""
    return try_rows(desk.filings, desk.mapping, desk.kept, desk.case, rows, desk.before)
