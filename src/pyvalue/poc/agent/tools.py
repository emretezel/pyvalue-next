"""The fixer's tools: what the model may ask for, and how its rows are read (ADR 0068).

Five tools, and nothing else: the model has no file, no shell and no web.

- ``show_statement``, ``search_lines`` and ``show_history`` show what the
  company's reports print (``views``).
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
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import PlainMapping, Term
from pyvalue.poc.output import Checked
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import STATEMENT_FIGURES, Figure

SHOW_STATEMENT: str = "show_statement"
SEARCH_LINES: str = "search_lines"
SHOW_HISTORY: str = "show_history"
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
                },
                "required": ["tag", "sign"],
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
            if not isinstance(name, str) or ":" not in name or sign not in ("+", "-"):
                raise ToolError(
                    "A tag is written as a tool showed it, such as us-gaap:Revenues, with the "
                    "sign + or -."
                )
            terms.append(Term(name.strip(), 1 if sign == "+" else -1))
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
    """Return the four tools that look and try, for one case."""

    def show_statement(arguments: Mapping[str, object]) -> ToolOutput:
        filing = text_of(arguments, "filing")
        report = find_report(desk.filings, filing)
        if report is None:
            raise ToolError(
                f"{desk.filings.company.name} has no report with the filing number '{filing}'. "
                "Take one from the list in the case."
            )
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

    def try_them(arguments: Mapping[str, object]) -> ToolOutput:
        return ToolOutput(trial_text(try_answer(desk, parse_rows(arguments))))

    return {
        SHOW_STATEMENT: show_statement,
        SEARCH_LINES: search_lines,
        SHOW_HISTORY: show_history,
        TRY_ROWS: try_them,
    }


def try_answer(desk: Desk, rows: Sequence[AgentRow]) -> Trial:
    """Try some rows as an answer to the desk's case."""
    return try_rows(desk.filings, desk.mapping, desk.kept, desk.case, rows, desk.before)
