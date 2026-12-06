"""A progress bar on one line, for a command that runs for a while.

The bar is redrawn in place: each update returns to the start of the line
and writes over what was there, so a long run never scrolls the screen. The
counts a command prints at its end start on a line of their own.

Nothing is drawn when the output is not a terminal. A bar that is redrawn
into a file or a log is thousands of lines of noise. Plain ``conda run``
holds a command's output back until it ends, so the bar shows only with
``conda run --no-capture-output``, or in an activated environment.

Author: Emre Tezel
"""

import time
from collections.abc import Callable
from typing import TextIO

# How many characters the bar itself has, between its brackets.
_WIDTH: int = 30

_SECONDS_IN_A_MINUTE: int = 60


def _time_left(seconds: float) -> str:
    """Say how long the rest takes, in words a person reads at a glance."""
    if seconds < _SECONDS_IN_A_MINUTE:
        return "under a minute left"
    return f"about {round(seconds / _SECONDS_IN_A_MINUTE):,} min left"


def progress_line(done: int, total: int, elapsed: float) -> str:
    """Return the text of the bar for one moment of a run.

    Args:
        done: How many steps are done.
        total: How many there are in all; more than none.
        elapsed: The seconds since the run began.

    Returns:
        The bar, the two counts, the percentage and, while the run is under
        way, an estimate of the time left. The estimate assumes the rest goes
        at the pace so far.
    """
    filled = _WIDTH * done // total
    line = (
        f"[{'#' * filled}{'.' * (_WIDTH - filled)}] {done:,} of {total:,}  {100 * done // total}%"
    )
    if 0 < done < total and elapsed > 0:
        line += f"  {_time_left(elapsed * (total - done) / done)}"
    return line


class ProgressBar:
    """One line that shows how far a run is, redrawn in place.

    A command creates the bar just before the work starts, hands ``update``
    to the component as its progress function, and calls ``finish`` when the
    work is over, whatever the outcome.
    """

    def __init__(
        self,
        stream: TextIO,
        clock: Callable[[], float] = time.monotonic,
        label: str = "",
    ) -> None:
        """Prepare a bar on one stream.

        Args:
            stream: Where to draw. Nothing is drawn unless it is a terminal.
            clock: What returns the seconds that have passed. Tests pass
                their own.
            label: A word or two in front of the bar that say what it
                counts. A command with one bar needs none.
        """
        self._stream = stream
        self._clock = clock
        self._label = label
        self._shown = stream.isatty()
        self._started = clock()
        # The length of the line that is on the screen, so that a shorter
        # one can cover it completely.
        self._drawn = 0

    def update(self, done: int, total: int) -> None:
        """Redraw the bar.

        Args:
            done: How many steps are done.
            total: How many there are in all.
        """
        if not self._shown or total <= 0:
            return
        line = progress_line(done, total, self._clock() - self._started)
        if self._label:
            line = f"{self._label} {line}"
        # The carriage return goes back to the start of the line without
        # starting a new one. The padding wipes what a longer line left.
        self._stream.write(f"\r{line.ljust(self._drawn)}")
        self._stream.flush()
        self._drawn = len(line)

    def finish(self) -> None:
        """End the bar's line, so that what is printed next starts on a new one."""
        if self._drawn:
            self._stream.write("\n")
            self._stream.flush()
            self._drawn = 0


class SuccessiveBars:
    """Several bars, one after the other, each on a line of its own.

    A command whose work has phases cannot show one bar over all of them when
    the size of a later phase is known only after an earlier one: the time
    left would be a guess. It shows one bar per phase instead. The bar of a
    phase is made at the phase's first step, so its clock starts with the
    phase, and the bar before it is ended there.
    """

    def __init__(self, stream: TextIO, clock: Callable[[], float] = time.monotonic) -> None:
        """Prepare the bars on one stream.

        Args:
            stream: Where to draw. Nothing is drawn unless it is a terminal.
            clock: What returns the seconds that have passed. Tests pass
                their own.
        """
        self._stream = stream
        self._clock = clock
        # The bar on the screen now, and the phase it belongs to.
        self._bar: ProgressBar | None = None
        self._phase: str | None = None

    def bar(self, label: str) -> Callable[[int, int], None]:
        """Return the progress function of one phase.

        Args:
            label: What the phase is called in front of its bar.
        """

        def update(done: int, total: int) -> None:
            if self._bar is None or self._phase != label:
                self.finish()
                self._bar = ProgressBar(self._stream, self._clock, label)
                self._phase = label
            self._bar.update(done, total)

        return update

    def finish(self) -> None:
        """End the line of the bar that is on the screen, if there is one."""
        if self._bar is not None:
            self._bar.finish()
            self._bar = None
            self._phase = None
