"""The answers of a run, kept as files and read again with no request (ADR 0139, 0141).

Every conversation that ended is written down whole: what the model wrote as
its answer, and the conversation that led to it, for whoever checks the run.
A later run of the same name finds the file and asks nothing: the answer is
judged again by the code of the day from what the model wrote (ADR 0070: a
saved answer is replayed, so a figure does not move without a new report).

A file is named by everything that would change the answer: the version of
the conversation's words, the model and its settings, which conversation it
is, and the reports the company has saved. A new report, or a change of the
words, gives another name, and the company is asked again. Each conversation
has a version of its own (ADR 0141): new words for one figure leave the
answers on another found.

A conversation the money limit ended is not written: it is held again once
there is money.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pyvalue.poc.agent.conversation import ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.loop import Talk
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.work import Spent

# The folder of a run's saved answers.
ANSWERS_FOLDER: str = "answers"


@dataclass(frozen=True, slots=True)
class Saved:
    """A conversation's end, as its file holds it.

    Attributes:
        verdict: How it ended then.
        note: What the answer rests on, or why none came.
        arguments: The answer as the model wrote it; None where none came.
        spent: What the conversation took, marked as replayed.
    """

    verdict: Verdict
    note: str
    arguments: Mapping[str, object] | None
    spent: Spent


def answer_file(
    run_dir: Path, filings: CompanyFilings, what: str, version: str, model: str, settings: str
) -> Path:
    """Name the file of one conversation of one company.

    Args:
        run_dir: The run's folder.
        filings: The company and its reports.
        what: Which conversation: the figure, or the kind.
        version: The version of that conversation's words.
        model: The model's name.
        settings: The run's settings that change an answer, such as the
            effort.
    """
    named_by = hashlib.sha256()
    # The order is the one the files of the first runs were named by.
    for part in (version, model, settings, what):
        named_by.update(part.encode())
        named_by.update(b"\0")
    for report in filings.reports:
        saved = report.printed.report
        named_by.update(f"{saved.filing}:{saved.checksum}\0".encode())
    name = f"{filings.company.number}-{what}-{named_by.hexdigest()[:16]}.json"
    return run_dir / ANSWERS_FOLDER / name


def _conversation(talk: Talk | None) -> list[dict[str, object]]:
    """Write a conversation down turn by turn, for a person to read."""
    if talk is None:
        return []
    turns: list[dict[str, object]] = []
    for turn in talk.turns:
        sent: object = (
            turn.sent if isinstance(turn.sent, str) else [_result(result) for result in turn.sent]
        )
        turns.append(
            {
                "sent": sent,
                "said": turn.reply.text,
                "asked": [
                    {"tool": call.name, "arguments": dict(call.arguments)}
                    for call in turn.reply.calls
                ],
                "stop": turn.reply.stop,
            }
        )
    return turns


def _result(result: ToolResult) -> dict[str, object]:
    """Write one tool's answer down."""
    return {"text": result.text, "error": result.is_error}


def save_answer(
    path: Path,
    filings: CompanyFilings,
    what: str,
    version: str,
    model: str,
    settings: str,
    verdict: Verdict,
    note: str,
    arguments: Mapping[str, object] | None,
    spent: Spent,
) -> None:
    """Write one conversation's end and its turns into its file.

    Args:
        path: The file (``answer_file``).
        filings: The company and its reports.
        what: Which conversation.
        version: The version of that conversation's words.
        model: The model's name.
        settings: The run's settings.
        verdict: How the conversation ended.
        note: What the answer rests on, or why none came.
        arguments: The answer as the model wrote it; None where none came.
        spent: What the conversation took.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    content: dict[str, object] = {
        "company": filings.company.name,
        "number": filings.company.number,
        "what": what,
        "model": model,
        "settings": settings,
        "prompt_version": version,
        "verdict": verdict.value,
        "note": note,
        "arguments": None if arguments is None else dict(arguments),
        "turns": spent.turns,
        "usage": {
            "input": spent.usage.input,
            "output": spent.usage.output,
            "cache_read": spent.usage.cache_read,
            "cache_write": spent.usage.cache_write,
        },
        "cost": f"{spent.cost:.8f}",
        "conversation": _conversation(spent.talk),
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content, indent=1, ensure_ascii=False), encoding="utf-8")
    except OSError as failure:
        raise Poc2Error(f"cannot write the answer {path}: {failure}") from failure


def load_answer(path: Path) -> Saved | None:
    """Read one conversation's end from its file; None where there is no file.

    Raises:
        Poc2Error: If the file is there and is not a saved answer.
    """
    if not path.is_file():
        return None
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
        usage = content["usage"]
        arguments = content["arguments"]
        if arguments is not None and not isinstance(arguments, dict):
            raise TypeError("the arguments are no object")
        spent = Spent(
            turns=int(content["turns"]),
            usage=Usage(
                int(usage["input"]),
                int(usage["output"]),
                int(usage["cache_read"]),
                int(usage["cache_write"]),
            ),
            cost=Decimal(str(content["cost"])),
            replayed=True,
        )
        return Saved(Verdict(content["verdict"]), str(content["note"]), arguments, spent)
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation) as failure:
        raise Poc2Error(f"{path} is not a saved answer: {failure}") from failure
