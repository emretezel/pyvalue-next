"""The form of an answer in the second trial, as the model writes it (ADR 0139, 0140, 0141).

One figure is asked about in a conversation, so the form is smaller than the
first trial's: a line needs no figure and a quoted number no period. The form
is made for the figure it is handed, whose name its words say (ADR 0141).
What the model writes is turned into the first trial's rows and page amounts
and read by its strict readers (``pyvalue.poc.agent.answer_form``), so that a
tag without a vocabulary or a number that is not printed like one is told
back in the same words. The form has no place for an amount (ADR 0070).

Author: Emre Tezel
"""

from collections.abc import Mapping
from datetime import date

from pyvalue.poc.agent.answer_form import parse_amounts, parse_rows
from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc.overrides import RowKind
from pyvalue.poc.page_amounts import Scale
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.kinds import Kind, KindAnswer, PageQuote
from pyvalue.poc2.reading import Answer, NotStated
from pyvalue.poc2.spec import FigureSpec

# How a line is read, in the form's words, and the first trial's kind of row
# each stands for. A sum is a sum also where a line is named for a part of
# the company, which the first trial's ``read_as`` is not (ADR 0140).
_READ: Mapping[str, RowKind] = {
    "sum": RowKind.READ_ANY,
    "all": RowKind.READ_ALL,
    "none": RowKind.NOT_PRINTED,
}

_DAY_WORDS: str = "A day is written as 2022-01-31."


def _lines_property(spec: FigureSpec) -> Mapping[str, object]:
    """Return the form of the lines a figure is read from."""
    return {
        "type": "array",
        "description": (
            f"The lines {spec.name} is read from. Each holds from 'since' to 'until'. Each day "
            "is read from one line: no two lines may hold for the same day, and a line neither "
            "adds to another nor replaces it."
            + (" A period is read from the line that holds on its last day." * spec.of_a_period)
        ),
        "items": {
            "type": "object",
            "properties": {
                "read": {
                    "type": "string",
                    "enum": list(_READ),
                    "description": (
                        f"sum: {spec.name} is whichever of the tags a report states, added up, "
                        "also where a tag is named for a part of the company; for one line, for "
                        f"lines printed apart that are each whole, such as {spec.printed_apart}, "
                        "and for every spelling a line or its parts "
                        "have had over the years. all: the tags "
                        "are only together the figure, and a report that leaves one out gives no "
                        "amount. none: "
                        + (
                            spec.none_means
                            or f"the company has no {spec.name} in these days, which is zero"
                        )
                        + "; no tags."
                    ),
                },
                "tags": {
                    "type": "array",
                    "description": "The tags for sum and all; empty for none.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "tag": {
                                "type": "string",
                                "description": f"A tag as a tool showed it: {spec.tag_example}.",
                            },
                            "sign": {
                                "type": "string",
                                "enum": ["+", "-"],
                                "description": (
                                    "+ where the line is added, - where it is taken away."
                                ),
                            },
                            "part": {
                                "type": "string",
                                "description": (
                                    "Empty for the company as a whole. For a line stated only by a "
                                    "breakdown, the part, as a tool showed it in square brackets."
                                ),
                            },
                        },
                        "required": ["tag", "sign", "part"],
                        "additionalProperties": False,
                    },
                },
                "since": {
                    "type": "string",
                    "description": f"The first day the line holds for; empty for all. {_DAY_WORDS}",
                },
                "until": {
                    "type": "string",
                    "description": "The last day the line holds for; empty for the newest.",
                },
            },
            "required": ["read", "tags", "since", "until"],
            "additionalProperties": False,
        },
    }


# What a quoted amount is made of, by name.
_QUOTED: Mapping[str, object] = {
    "filing": {
        "type": "string",
        "description": "The filing number of the report whose page prints the numbers.",
    },
    "day": {
        "type": "string",
        "description": f"The day of the balance the numbers are for. {_DAY_WORDS}",
    },
    "scale": {
        "type": "string",
        "enum": [scale.value for scale in Scale],
        "description": "What the page prints its numbers in, as the table's head says.",
    },
    "numbers": {
        "type": "array",
        "description": "The numbers, which code adds up.",
        "items": {
            "type": "object",
            "properties": {
                "page": {"type": "string", "description": "The page's name."},
                "line": {
                    "type": "integer",
                    "description": "The line of the page, as a search showed it.",
                },
                "printed": {
                    "type": "string",
                    "description": (
                        "The number exactly as the line prints it, with its commas and "
                        "brackets, such as 1,305 or (41). No space and no currency sign."
                    ),
                },
                "sign": {
                    "type": "string",
                    "enum": ["+", "-"],
                    "description": "+ where it is added as printed, - where taken away.",
                },
            },
            "required": ["page", "line", "printed", "sign"],
            "additionalProperties": False,
        },
    },
}

_QUOTE: Mapping[str, object] = {
    "type": "object",
    "properties": _QUOTED,
    "required": ["filing", "day", "scale", "numbers"],
    "additionalProperties": False,
}

_QUOTES_PROPERTY: Mapping[str, object] = {
    "type": "array",
    "description": (
        "Numbers quoted from a report's page, each for one day that no tag gives. Empty where "
        "the answer needs none, which is nearly always."
    ),
    "items": _QUOTE,
}


def _quotes_property(spec: FigureSpec) -> Mapping[str, object]:
    """Return the form of the numbers quoted from a page: for a period, with its first day."""
    if not spec.of_a_period:
        return _QUOTES_PROPERTY
    return {
        **_QUOTES_PROPERTY,
        "description": (
            "Numbers quoted from a report's page, each for one period that no tag gives. Empty "
            "where the answer needs none, which is nearly always."
        ),
        "items": {
            **_QUOTE,
            "properties": {
                "filing": _QUOTED["filing"],
                "first_day": {
                    "type": "string",
                    "description": (
                        "The first day of the period the numbers are for, as the report states "
                        f"it: a quarter's, or the fiscal year's for a year to date. {_DAY_WORDS}"
                    ),
                },
                "day": {"type": "string", "description": "The last day of that period."},
                **{name: _QUOTED[name] for name in ("scale", "numbers")},
            },
            "required": ["filing", "first_day", "day", "scale", "numbers"],
        },
    }


def _not_stated_property(spec: FigureSpec) -> Mapping[str, object]:
    """Return the form of the days no report states a figure for."""
    return {
        "type": "array",
        "description": (
            f"The wanted {'periods, by their last days,' if spec.of_a_period else 'days'} for "
            f"which no report states {spec.name}, neither tagged nor "
            "printed. They get no amount, and are never read as zero. Empty where there are none."
        ),
        "items": {
            "type": "object",
            "properties": {
                "day": {"type": "string", "description": _DAY_WORDS},
                "reason": {
                    "type": "string",
                    "description": "Which reports you looked in, and what they print in its place.",
                },
            },
            "required": ["day", "reason"],
            "additionalProperties": False,
        },
    }


def _reasons_property(spec: FigureSpec) -> Mapping[str, object]:
    """Return the form of the agent's reasons for the doubts it does not mend."""
    # A short exchange has no try_lines (ADR 0143).
    wrote = "code" if spec.short else "try_lines"
    return {
        "type": "array",
        "description": "Your reason for each doubt code raised and you do not mend. Else empty.",
        "items": {
            "type": "object",
            "properties": {
                "doubt": {
                    "type": "string",
                    "description": f"The doubt's key, as {wrote} wrote it.",
                },
                "reason": {
                    "type": "string",
                    "description": "Why the answer is right all the same, in a sentence or two.",
                },
            },
            "required": ["doubt", "reason"],
            "additionalProperties": False,
        },
    }


def answer_properties(spec: FigureSpec) -> Mapping[str, object]:
    """Return the properties of an answer on a figure, by name: what try_lines and submit share.

    Args:
        spec: The figure, whose name the words of the form say.
    """
    return {
        "lines": _lines_property(spec),
        "page_amounts": _quotes_property(spec),
        "not_stated": _not_stated_property(spec),
        "reasons": _reasons_property(spec),
    }


def _list(arguments: Mapping[str, object], name: str) -> list[Mapping[str, object]]:
    """Return an argument that has to be a list of objects; empty where it is left out."""
    given = arguments.get(name, [])
    if not isinstance(given, list) or not all(isinstance(each, dict) for each in given):
        raise ToolError(f"'{name}' has to be a list of objects, empty where there is none.")
    return given


def _day(value: object, name: str) -> date:
    """Read a day that has to be given."""
    if not isinstance(value, str):
        raise ToolError(f"'{name}' has to be a day. {_DAY_WORDS}")
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise ToolError(f"'{value}' is not a day. {_DAY_WORDS}") from None


def parse_answer(
    spec: FigureSpec, arguments: Mapping[str, object]
) -> tuple[Answer, dict[str, str]]:
    """Read an answer on a figure from a tool call, strictly.

    Args:
        spec: The figure the answer is of.
        arguments: The call's arguments: `lines`, `page_amounts`,
            `not_stated` and `reasons`.

    Returns:
        The answer, and the agent's reasons by the doubt's key.

    Raises:
        ToolError: If anything is not what the form asks for. The words say
            what, so that the model can write it again.
    """
    rows: list[Mapping[str, object]] = []
    for line in _list(arguments, "lines"):
        read = line.get("read")
        if not isinstance(read, str) or read not in _READ:
            raise ToolError(f"'read' is one of: {', '.join(_READ)}.")
        rows.append(
            {
                "figure": spec.key,
                "kind": _READ[read].value,
                "tags": line.get("tags"),
                "since": line.get("since"),
                "until": line.get("until"),
            }
        )
    amounts = [
        {
            "figure": spec.key,
            "filing": quote.get("filing"),
            # A balance is the state on one day and has no first day.
            "first_day": quote.get("first_day") if spec.of_a_period else "",
            "last_day": quote.get("day"),
            "scale": quote.get("scale"),
            "numbers": quote.get("numbers"),
        }
        for quote in _list(arguments, "page_amounts")
    ]
    not_stated: list[NotStated] = []
    for each in _list(arguments, "not_stated"):
        reason = each.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ToolError("A day that is 'not_stated' needs a reason: where you looked.")
        not_stated.append(NotStated(_day(each.get("day"), "day"), reason.strip()))
    reasons: dict[str, str] = {}
    for each in _list(arguments, "reasons"):
        doubt, reason = each.get("doubt"), each.get("reason")
        if not isinstance(doubt, str) or not isinstance(reason, str):
            raise ToolError("A reason names the doubt's key and says why, both as text.")
        reasons[doubt.strip()] = reason.strip()
    try:
        answer = Answer(
            spec,
            parse_rows({"rows": rows}),
            parse_amounts({"page_amounts": amounts}),
            tuple(not_stated),
        )
    except Poc2Error as failure:
        raise ToolError(str(failure)) from None
    return answer, reasons


def parse_kind(arguments: Mapping[str, object]) -> KindAnswer:
    """Read an answer on the kind of a company from a tool call, strictly.

    Raises:
        ToolError: If anything is not what the form asks for.
    """
    try:
        kind = Kind(str(arguments.get("kind")))
    except ValueError:
        kinds = ", ".join(each.value for each in Kind)
        raise ToolError(f"'kind' is one of: {kinds}.") from None
    left_out = arguments.get("left_out")
    if not isinstance(left_out, bool):
        raise ToolError("'left_out' is true or false.")
    texts: dict[str, str] = {}
    for name in ("reason", "tag", "filing", "page", "words"):
        value = arguments.get(name, "")
        if not isinstance(value, str):
            raise ToolError(f"'{name}' has to be text, empty where there is none.")
        texts[name] = value.strip()
    quote: PageQuote | None = None
    if texts["filing"] or texts["page"] or texts["words"]:
        line = arguments.get("line")
        if not isinstance(line, int) or isinstance(line, bool):
            raise ToolError("A quoted line names its filing, its page, its line and its words.")
        quote = PageQuote(texts["filing"], texts["page"], line, texts["words"])
    return KindAnswer(kind, left_out, texts["reason"], texts["tag"], quote)
