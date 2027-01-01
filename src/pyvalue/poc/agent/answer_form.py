"""The form of an answer: a row and a page amount as the model writes them (ADR 0068, ADR 0070).

An answer is given through a tool, as arguments in a fixed form. This module
holds that form and its strict reading:

- **A row** names lines of the company's filings by their tags, each with a
  sign and, where a report gives the line only by a breakdown, the part of
  the company it is read for. It has no place for an amount, so none can be
  given.
- **A page amount** is a figure of one report and period that the tagged
  data gives nothing for, made of numbers the report's page prints. Each
  number is named by its page and line and quoted as printed; code looks it
  up there and works the amount out. The numbers are quotes, never amounts
  of the model's own.

Whatever arrives is read strictly: a figure that is no figure, a tag without
a vocabulary, a day that is no day or a number that is not printed like one
is told back to the model as an error, never guessed at.

Author: Emre Tezel
"""

from collections.abc import Mapping
from datetime import date

from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc.errors import PocError
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import FIRST_TRIAL_KINDS, AgentRow, RowKind
from pyvalue.poc.page_amounts import READ_BY_AN_ANSWER, PageAmount, PrintedNumber, Scale
from pyvalue.statements.figures import STATEMENT_FIGURES, Figure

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
            "enum": [kind.value for kind in FIRST_TRIAL_KINDS],
            "description": (
                "read_all: the figure is all the tags named together, and where a report "
                "leaves one out the figure has no amount there. read_as: the figure is "
                "whichever of the tags a report states, added up; for one tag, or for lines "
                "a company prints apart that are each whole by themselves. not_printed: the "
                "company prints no line with this figure's meaning. as_loaded: you looked, "
                "and the figure is right as it is loaded. quarters_missing: no report gives "
                "the figure for one of the quarters of the newest twelve months, so they "
                "cannot be formed; give 'since' and 'until' the last day of the newest period."
            ),
        },
        "tags": {
            "type": "array",
            "description": "For read_all and read_as, the tags; empty for the other kinds.",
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
            "description": (
                "The last such day. Empty for to the newest period; never empty for "
                "quarters_missing."
            ),
        },
    },
    "required": ["figure", "kind", "tags", "since", "until"],
    "additionalProperties": False,
}

ROWS_PROPERTY: Mapping[str, object] = {
    "type": "array",
    "items": _ROW,
    "description": "The rows of the answer. Together they are tried, and kept or refused, as one.",
}

# The form of one page amount: one figure of one report for one period, made
# of numbers quoted from the report's pages. The numbers are quotes, which
# code looks up in the page; the amount is worked out by code.
_PAGE_AMOUNT: Mapping[str, object] = {
    "type": "object",
    "properties": {
        "figure": {
            "type": "string",
            "enum": sorted(figure.value for figure in STATEMENT_FIGURES),
            "description": "The figure the amount is of.",
        },
        "filing": {
            "type": "string",
            "description": "The filing number of the report whose page prints the numbers.",
        },
        "first_day": {
            "type": "string",
            "description": (
                "The first day of the period the numbers are for, as 2015-01-01: one of the "
                "periods the report's statements show. Empty for a balance-sheet figure."
            ),
        },
        "last_day": {
            "type": "string",
            "description": (
                "The last day of the period, or the day of the balance: a day of the report's "
                "balance sheet, or one that opens or closes a period of its income statement."
            ),
        },
        "scale": {
            "type": "string",
            "enum": [scale.value for scale in Scale],
            "description": "What the page prints these numbers in, as the head of the table says.",
        },
        "numbers": {
            "type": "array",
            "description": "The numbers the amount is made of. Code adds them up.",
            "items": {
                "type": "object",
                "properties": {
                    "page": {"type": "string", "description": "The page's name."},
                    "line": {
                        "type": "integer",
                        "description": "The line of the page, as search_pages showed it.",
                    },
                    "printed": {
                        "type": "string",
                        "description": (
                            "The number exactly as the line prints it, with its commas and "
                            "its brackets, such as 35,782 or (41). No space, no currency sign. "
                            "A dash, as the cell prints it, where the table prints none."
                        ),
                    },
                    "sign": {
                        "type": "string",
                        "enum": ["+", "-"],
                        "description": (
                            "+ where the number is added as printed, - where it is taken "
                            "away: a cost the page prints in brackets is a positive figure "
                            "with -."
                        ),
                    },
                },
                "required": ["page", "line", "printed", "sign"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["figure", "filing", "first_day", "last_day", "scale", "numbers"],
    "additionalProperties": False,
}

AMOUNTS_PROPERTY: Mapping[str, object] = {
    "type": "array",
    "items": _PAGE_AMOUNT,
    "description": (
        "Amounts read from a report's page, each for one figure, report and period that the "
        "tagged data gives nothing for, neither for the company as a whole nor by a part. "
        "Empty where the answer needs none, which is nearly always."
    ),
}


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
        if figure not in READ_BY_AN_ANSWER:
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


def parse_amounts(arguments: Mapping[str, object]) -> tuple[PageAmount, ...]:
    """Read the page amounts of a tool call, strictly; none where the call names none.

    Raises:
        ToolError: If anything is not what the form asks for. The words say
            what, so that the model can write the amount again.
    """
    given = arguments.get("page_amounts", [])
    if not isinstance(given, list):
        raise ToolError("'page_amounts' has to be a list, empty where the answer needs none.")
    amounts: list[PageAmount] = []
    for each in given:
        if not isinstance(each, dict):
            raise ToolError(
                "A page amount has to be an object with figure, filing, first_day, last_day, "
                "scale and numbers."
            )
        try:
            figure = Figure(str(each.get("figure")))
            scale = Scale(str(each.get("scale")))
        except ValueError:
            raise ToolError(
                f"'{each.get('figure')}' in '{each.get('scale')}' is not a figure with a scale."
            ) from None
        listed = each.get("numbers")
        if not isinstance(listed, list):
            raise ToolError("'numbers' has to be a list of the numbers the page prints.")
        numbers: list[PrintedNumber] = []
        for number in listed:
            if not isinstance(number, dict) or number.get("sign") not in ("+", "-"):
                raise ToolError(
                    "A number names its page, its line, the number as printed and + or -."
                )
            numbers.append(
                PrintedNumber(
                    text_of(number, "page"),
                    whole_of(number, "line"),
                    text_of(number, "printed"),
                    1 if number["sign"] == "+" else -1,
                )
            )
        last_day = _day(each.get("last_day"), "last_day")
        if last_day is None:
            raise ToolError("'last_day' has to be the last day of the period, as 2015-12-31.")
        try:
            amounts.append(
                PageAmount(
                    figure,
                    text_of(each, "filing"),
                    _day(each.get("first_day"), "first_day"),
                    last_day,
                    tuple(numbers),
                    scale,
                )
            )
        except PocError as failure:
            raise ToolError(str(failure)) from None
    return tuple(amounts)
