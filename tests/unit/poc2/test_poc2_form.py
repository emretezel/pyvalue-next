"""Tests for ``pyvalue.poc2.form``: an answer as the model writes it, read strictly.

Author: Emre Tezel
"""

from collections.abc import Mapping
from datetime import date

import pytest

from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import Scale
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.form import answer_properties, parse_answer, parse_kind
from pyvalue.poc2.kinds import Kind, KindAnswer, PageQuote
from pyvalue.poc2.reading import NotStated

CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"


def _line(read: str = "sum", since: str = "", until: str = "") -> dict[str, object]:
    tags = [] if read == "none" else [{"tag": CURRENT_PART, "sign": "+", "part": ""}]
    return {"read": read, "tags": tags, "since": since, "until": until}


def test_an_answer_is_read_into_rows_quotes_days_and_reasons() -> None:
    """The form names no figure and no amount: one figure is asked about, and code reads it."""
    arguments: dict[str, object] = {
        "lines": [_line("sum", "2020-01-01"), _line("none", until="2019-12-31")],
        "page_amounts": [
            {
                "filing": "0001001001-26-000001",
                "day": "2019-12-31",
                "scale": "millions",
                "numbers": [{"page": "a.htm", "line": 12, "printed": "1,305", "sign": "+"}],
            }
        ],
        "not_stated": [{"day": "2021-03-31", "reason": " the note is yearly "}],
        "reasons": [{"doubt": " hole:2020-03-31 ", "reason": " repaid in between "}],
    }

    answer, reasons = parse_answer(SHORT_TERM_DEBT, arguments)

    assert answer.rows == (
        AgentRow(
            SHORT_TERM_DEBT.figure, RowKind.READ_ANY, (Term(CURRENT_PART, 1),), date(2020, 1, 1)
        ),
        AgentRow(SHORT_TERM_DEBT.figure, RowKind.NOT_PRINTED, (), None, date(2019, 12, 31)),
    )
    (quote,) = answer.amounts
    assert (quote.figure, quote.first_day, quote.last_day) == (
        SHORT_TERM_DEBT.figure,
        None,
        date(2019, 12, 31),
    )
    assert (quote.scale, quote.value) == (Scale.MILLIONS, 1_305_000_000)
    assert answer.not_stated == (NotStated(date(2021, 3, 31), "the note is yearly"),)
    assert reasons == {"hole:2020-03-31": "repaid in between"}


def test_the_parts_of_an_answer_that_are_left_out_are_empty() -> None:
    """A saved answer of an older form is still an answer."""
    answer, reasons = parse_answer(SHORT_TERM_DEBT, {"lines": [_line()]})

    assert len(answer.rows) == 1
    assert (answer.amounts, answer.not_stated, reasons) == ((), (), {})


def test_every_part_of_the_form_is_required_and_nothing_else_allowed() -> None:
    """A strict tool holds the model to the form exactly."""

    def check(schema: Mapping[str, object]) -> None:
        if schema.get("type") == "object":
            properties = schema["properties"]
            assert isinstance(properties, dict)
            assert schema["required"] == list(properties)
            assert schema["additionalProperties"] is False
            for each in properties.values():
                check(each)
        items = schema.get("items")
        if isinstance(items, dict):
            check(items)

    for each in answer_properties(SHORT_TERM_DEBT).values():
        assert isinstance(each, dict)
        check(each)


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"lines": "all of them"}, "'lines' has to be a list of objects"),
        ({"lines": [_line("maybe")]}, "'read' is one of: sum, all, none"),
        (
            {"lines": [{**_line(), "tags": [{"tag": "DebtCurrent", "sign": "+", "part": ""}]}]},
            "A tag is written as a tool showed it",
        ),
        ({"lines": [_line(since="2020")]}, "is not a day written as"),
        (
            {
                "lines": [
                    {**_line("none"), "tags": [{"tag": CURRENT_PART, "sign": "+", "part": ""}]}
                ]
            },
            "only a row that reads the figure from tags",
        ),
        ({"lines": [], "not_stated": [{"day": "2021-03-31", "reason": " "}]}, "needs a reason"),
        ({"lines": [], "not_stated": [{"day": "March", "reason": "x"}]}, "'March' is not a day"),
        ({"lines": [], "reasons": [{"doubt": "hole", "reason": 3}]}, "names the doubt's key"),
        (
            {
                "lines": [],
                "page_amounts": [
                    {"filing": "f", "day": "2019-12-31", "scale": "dozens", "numbers": []}
                ],
            },
            "is not a figure with a scale",
        ),
    ],
)
def test_an_answer_that_is_not_what_the_form_asks_for_is_told_back(
    arguments: Mapping[str, object], message: str
) -> None:
    """Never guessed at: the model writes it again."""
    with pytest.raises(ToolError, match=message):
        parse_answer(SHORT_TERM_DEBT, arguments)


def test_an_answer_on_the_kind_is_read_with_its_evidence() -> None:
    """A tag, a quoted line, both or neither."""
    base: dict[str, object] = {
        "kind": "lending_arm",
        "left_out": True,
        "reason": " the arm's debt is two thirds of the debt ",
        "tag": " us-gaap:NotesAndLoansReceivableNetNoncurrent ",
        "filing": "0001001001-26-000001",
        "page": "a.htm",
        "line": 40,
        "words": "Financing receivables",
    }

    quoted = parse_kind(base)
    plain = parse_kind({"kind": "ordinary", "left_out": False, "reason": "a maker", "line": 0})

    assert quoted == KindAnswer(
        Kind.LENDING_ARM,
        True,
        "the arm's debt is two thirds of the debt",
        "us-gaap:NotesAndLoansReceivableNetNoncurrent",
        PageQuote("0001001001-26-000001", "a.htm", 40, "Financing receivables"),
    )
    assert plain == KindAnswer(Kind.ORDINARY, False, "a maker")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"kind": "bank"}, "'kind' is one of: ordinary, lender_or_insurer"),
        ({"left_out": "yes"}, "'left_out' is true or false"),
        ({"reason": 3}, "'reason' has to be text"),
        ({"page": "a.htm", "line": "forty"}, "names its filing, its page, its line and its words"),
    ],
)
def test_an_answer_on_the_kind_that_is_not_what_the_form_asks_for_is_told_back(
    change: Mapping[str, object], message: str
) -> None:
    """The model writes it again."""
    arguments = {"kind": "ordinary", "left_out": False, "reason": "a maker", **change}

    with pytest.raises(ToolError, match=message):
        parse_kind(arguments)
