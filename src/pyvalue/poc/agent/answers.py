"""Saved answers: a case that was asked is not asked again (ADR 0038, ADR 0068).

Every case that ends is written to a file under the run's ``answers``
folder: how it ended, the rows, the reason, the tokens, and the whole
conversation, so that a person can read why the model answered as it did.

The file's name holds a checksum of what the model was given: the prompt's
version, the model and its settings, the case's problems, the rows kept
before it, the plain mapping, and the reports. A second run with the same
inputs finds the file, asks nothing and spends nothing; with anything
changed it asks again. So a run is repeatable given its saved answers.

Author: Emre Tezel
"""

import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from pyvalue.poc.agent.conversation import Reply, ToolResult, Usage
from pyvalue.poc.agent.fixer import Outcome, Verdict
from pyvalue.poc.agent.prompt import PROMPT_VERSION
from pyvalue.poc.agent.tools import Desk
from pyvalue.poc.errors import PocError
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.statements.figures import Figure

ANSWERS_FOLDER: str = "answers"


def answer_file(run_dir: Path, desk: Desk, model: str, settings: str) -> Path:
    """Return where a case's answer is kept, for what the model is given.

    Args:
        run_dir: The run's folder.
        desk: The case, with the rows kept before it.
        model: The model's name.
        settings: The run's other settings that change an answer, such as
            the effort.
    """
    given = "\n".join(
        (
            PROMPT_VERSION,
            model,
            settings,
            desk.case.key,
            repr(sorted(problem.place for problem in (*desk.case.problems, *desk.case.others))),
            repr(desk.kept),
            repr(desk.kept_amounts),
            repr(sorted((figure.value, readings) for figure, readings in desk.mapping.items())),
            repr([report.printed.report.checksum for report in desk.filings.reports]),
        )
    )
    checksum = hashlib.sha256(given.encode("utf-8")).hexdigest()[:16]
    return run_dir / ANSWERS_FOLDER / f"{desk.case.key}-{checksum}.json"


def _usage(usage: Usage) -> dict[str, int]:
    """Tokens, as the file writes them."""
    return {
        "input": usage.input,
        "output": usage.output,
        "cache_read": usage.cache_read,
        "cache_write": usage.cache_write,
    }


def _row(row: AgentRow) -> dict[str, object]:
    """A row, as the file writes it."""
    return {
        "figure": row.figure.value,
        "kind": row.kind.value,
        "tags": [
            {"tag": term.tag, "weight": term.weight, "breakdown": term.breakdown}
            for term in row.terms
        ],
        "since": None if row.since is None else row.since.isoformat(),
        "until": None if row.until is None else row.until.isoformat(),
    }


def _amount(amount: PageAmount) -> dict[str, object]:
    """A page amount, as the file writes it."""
    return {
        "figure": amount.figure.value,
        "filing": amount.filing,
        "first_day": None if amount.first_day is None else amount.first_day.isoformat(),
        "last_day": amount.last_day.isoformat(),
        "scale": amount.scale.value,
        "numbers": [
            {
                "page": number.page,
                "line": number.line,
                "printed": number.printed,
                "weight": number.weight,
            }
            for number in amount.numbers
        ],
    }


def _sent(sent: str | tuple[ToolResult, ...]) -> object:
    """What was sent in a turn, as the file writes it."""
    if isinstance(sent, str):
        return sent
    return [{"call": each.call, "text": each.text, "is_error": each.is_error} for each in sent]


def _reply(reply: Reply) -> dict[str, object]:
    """What the model said in a turn, as the file writes it."""
    return {
        "text": reply.text,
        "calls": [
            {"id": call.id, "name": call.name, "arguments": dict(call.arguments)}
            for call in reply.calls
        ],
        "stop": reply.stop,
        "usage": _usage(reply.usage),
    }


def save_answer(path: Path, outcome: Outcome) -> None:
    """Write how a case ended, with its conversation.

    Raises:
        PocError: If the file cannot be written.
    """
    turns = () if outcome.talk is None else outcome.talk.turns
    content = {
        "case": outcome.case,
        "model": outcome.model,
        "verdict": outcome.verdict.value,
        "rows": [_row(row) for row in outcome.rows],
        "amounts": [_amount(amount) for amount in outcome.amounts],
        "label": outcome.label,
        "filing": outcome.filing,
        "reason": outcome.reason,
        "refusals": list(outcome.refusals),
        "turns": outcome.turns,
        "usage": _usage(outcome.usage),
        "cost_usd": f"{outcome.cost:.8f}",
        "conversation": [{"sent": _sent(turn.sent), "reply": _reply(turn.reply)} for turn in turns],
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, TypeError) as failure:
        raise PocError(f"cannot write the answer {path}: {failure}") from failure


def _text(content: dict[str, object], key: str, where: Path) -> str:
    """Read a text of a saved answer."""
    value = content.get(key)
    if not isinstance(value, str):
        raise PocError(f"{where}: the saved answer has no {key}")
    return value


def _count(content: dict[str, object], key: str, where: Path) -> int:
    """Read a whole number of a saved answer."""
    value = content.get(key)
    if not isinstance(value, int):
        raise PocError(f"{where}: the saved answer has no {key}")
    return value


def _day(value: object) -> date | None:
    """Read a day of a saved row; None for none."""
    return date.fromisoformat(value) if isinstance(value, str) else None


def load_answer(path: Path) -> Outcome | None:
    """Read a saved answer; None where there is none.

    The answer comes back as it was, marked as saved and costing nothing:
    nothing is asked for it again.

    Raises:
        PocError: If the file is there and is not a saved answer.
    """
    if not path.is_file():
        return None
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as failure:
        raise PocError(f"cannot read the saved answer {path}: {failure}") from failure
    if not isinstance(content, dict):
        raise PocError(f"{path} is not a saved answer")
    rows: list[AgentRow] = []
    amounts: list[PageAmount] = []
    usage = content.get("usage")
    listed = content.get("rows")
    refusals = content.get("refusals")
    # An answer saved before an answer could quote a page has no amounts.
    quoted = content.get("amounts", [])
    if (
        not isinstance(listed, list)
        or not isinstance(usage, dict)
        or not isinstance(refusals, list)
        or not isinstance(quoted, list)
    ):
        raise PocError(f"{path} is not a saved answer")
    try:
        for each in listed:
            rows.append(
                AgentRow(
                    Figure(each["figure"]),
                    RowKind(each["kind"]),
                    # An answer saved before a tag could name a part has none.
                    tuple(
                        Term(str(tag["tag"]), int(tag["weight"]), tag.get("breakdown"))
                        for tag in each["tags"]
                    ),
                    _day(each["since"]),
                    _day(each["until"]),
                )
            )
        for each in quoted:
            first_day = _day(each["first_day"])
            last_day = _day(each["last_day"])
            if last_day is None:
                raise PocError(f"{path} is not a saved answer: a page amount has no last day")
            amounts.append(
                PageAmount(
                    Figure(each["figure"]),
                    str(each["filing"]),
                    first_day,
                    last_day,
                    tuple(
                        PrintedNumber(
                            str(number["page"]),
                            int(number["line"]),
                            str(number["printed"]),
                            int(number["weight"]),
                        )
                        for number in each["numbers"]
                    ),
                    Scale(each["scale"]),
                )
            )
        return Outcome(
            case=_text(content, "case", path),
            model=_text(content, "model", path),
            verdict=Verdict(_text(content, "verdict", path)),
            rows=tuple(rows),
            label=_text(content, "label", path),
            filing=_text(content, "filing", path),
            reason=_text(content, "reason", path),
            refusals=tuple(str(each) for each in refusals),
            turns=_count(content, "turns", path),
            usage=Usage(
                _count(usage, "input", path),
                _count(usage, "output", path),
                _count(usage, "cache_read", path),
                _count(usage, "cache_write", path),
            ),
            cost=Decimal(0),
            saved=True,
            amounts=tuple(amounts),
        )
    except (KeyError, TypeError, ValueError) as failure:
        raise PocError(f"{path} is not a saved answer: {failure}") from failure
