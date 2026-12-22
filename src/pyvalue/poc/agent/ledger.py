"""The ledger: what every call to a model cost, and when a run has to stop (ADR 0038, ADR 0068).

One line per request, in a file that is only ever added to:
``ledger.csv`` under ``data/poc/``. A run reads what the file adds up to
before every request, and makes none that would start at or above the limit.
The limit is on the file as a whole, so two runs cannot spend it twice.

The agents of one run, which work several companies at the same time, share
one ledger (ADR 0089). A line is written, and the total is read, under one
lock, so no line is torn and none is left out of the total. What a request
costs is known only when its reply is there: the requests under way when the
limit is reached still end, so N agents can pass the limit by N-1 requests.

Money is counted in exact decimal numbers, never in floating point.

Author: Emre Tezel
"""

import csv
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pyvalue.poc.agent.conversation import Usage
from pyvalue.poc.agent.model import cost
from pyvalue.poc.errors import PocError

LEDGER_FILE: str = "ledger.csv"

# The most the trial's runs may spend together, in US dollars (ADR 0068).
DEFAULT_LIMIT: Decimal = Decimal(60)

_HEADER: tuple[str, ...] = (
    "at",
    "run",
    "case",
    "model",
    "turn",
    "input",
    "output",
    "cache_read",
    "cache_write",
    "cost_usd",
)


def _now() -> datetime:
    """The time, in UTC."""
    return datetime.now(UTC)


class Ledger:
    """The file of what was spent, and the limit.

    Attributes:
        path: The ledger's file.
        limit: The most the file may add up to, in US dollars.
    """

    def __init__(
        self, path: Path, limit: Decimal = DEFAULT_LIMIT, now: Callable[[], datetime] = _now
    ) -> None:
        """Open a ledger, reading what its file adds up to.

        Args:
            path: The ledger's file; it is made with the first line.
            limit: The most the file may add up to, in US dollars.
            now: Gives the time a line is written at; a test fixes it.

        Raises:
            PocError: If the file is there and cannot be read as a ledger.
        """
        self.path = path
        self.limit = limit
        self._now = now
        # Held while a line is written and while the total is read or added
        # to, and never while a model is asked.
        self._lock = threading.Lock()
        self._spent = self._read()

    def _read(self) -> Decimal:
        """Add up the file; nothing where there is none yet."""
        if not self.path.is_file():
            return Decimal(0)
        try:
            with self.path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.reader(handle))
            if not rows or tuple(rows[0]) != _HEADER:
                raise PocError(f"{self.path} is not a ledger: its first row is not the header")
            return sum((Decimal(row[-1]) for row in rows[1:]), Decimal(0))
        except (OSError, InvalidOperation, IndexError) as failure:
            raise PocError(f"cannot read the ledger {self.path}: {failure}") from failure

    @property
    def spent(self) -> Decimal:
        """What the file adds up to, in US dollars."""
        with self._lock:
            return self._spent

    @property
    def open(self) -> bool:
        """Whether another request may be made: the file is below the limit."""
        with self._lock:
            return self._spent < self.limit

    def record(self, run: str, case: str, model: str, turn: int, usage: Usage) -> Decimal:
        """Write one request into the file, and return what it cost.

        Args:
            run: The run's name.
            case: The case the request was for.
            model: The model's name.
            turn: The request's number within the case, from 1.
            usage: Its tokens.

        Raises:
            PocError: If the model has no price, or the file cannot be
                written.
        """
        spent = cost(model, usage)
        # One agent at a time: whether the file is new, its line and the
        # total belong together.
        with self._lock:
            new = not self.path.is_file()
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8", newline="") as handle:
                    writer = csv.writer(handle, lineterminator="\n")
                    if new:
                        writer.writerow(_HEADER)
                    writer.writerow(
                        (
                            self._now().isoformat(timespec="seconds"),
                            run,
                            case,
                            model,
                            turn,
                            usage.input,
                            usage.output,
                            usage.cache_read,
                            usage.cache_write,
                            # Exact, to a millionth of a dollar's hundredth: the
                            # smallest request of the cheapest model is not zero.
                            f"{spent:.8f}",
                        )
                    )
            except OSError as failure:
                raise PocError(f"cannot write the ledger {self.path}: {failure}") from failure
            self._spent += Decimal(f"{spent:.8f}")
        return spent
