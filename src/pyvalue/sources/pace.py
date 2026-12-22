"""Ask a source no faster than it allows, and ask again when a request fails.

A source says how many requests it takes: the SEC ten a second, OpenFIGI's
keyless service about twenty-five a minute. A client that goes faster is
blocked for a while. And a request to a busy server fails now and then for no
reason that lasts. One small object per source holds both habits, so that the
code that downloads says only what it wants.

Several downloads that run side by side share one pace (ADR 0088): the limit
is the source's, however many ask. Each request takes the next free start and
waits for it on its own, so a request that waits a minute before its next try
holds up no other.

The clock and the wait are handed in, so a test runs without waiting.

Author: Emre Tezel
"""

import threading
import time
from collections.abc import Callable

from pyvalue.sources.errors import NotAtSourceError, SourceError


class Pace:
    """The pace of the requests to one source.

    Requests made through ``run`` are given starts at least ``interval``
    seconds apart, whichever thread makes them. A request that fails is made
    again after each of ``waits``; when the last try fails too, its error is
    the caller's.
    """

    def __init__(
        self,
        interval: float,
        waits: tuple[float, ...],
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """Set the pace for one source.

        Args:
            interval: The least number of seconds between the starts given
                to two requests.
            waits: How long to wait before each further try of a failed
                request. Its length is the number of further tries.
            clock: What returns the seconds that have passed. Tests pass
                their own.
            sleep: What waits a number of seconds. Tests pass their own.
        """
        self._interval = interval
        self._waits = waits
        self._clock = clock
        self._sleep = sleep
        # The start given to the last request; none has been given yet.
        self._last_start: float | None = None
        # Held while a start is taken, and never while anything waits.
        self._taking_a_start = threading.Lock()

    def _wait_for_the_next_turn(self) -> None:
        """Take the next free start for a request, and wait until it comes."""
        with self._taking_a_start:
            now = self._clock()
            start = now
            if self._last_start is not None:
                start = max(now, self._last_start + self._interval)
            self._last_start = start
        if start > now:
            self._sleep(start - now)

    def run(self, request: Callable[[], bytes]) -> bytes:
        """Make one request at the source's pace, trying again if it fails.

        Args:
            request: What makes the request and returns the answer.

        Returns:
            The answer of the first try that succeeds.

        Raises:
            NotAtSourceError: At once, without a further try: the source has
                no such document, and asking again gives the same.
            SourceError: If the last try fails too.
        """
        for wait in (*self._waits, None):
            self._wait_for_the_next_turn()
            try:
                return request()
            except NotAtSourceError:
                raise
            except SourceError:
                if wait is None:
                    raise
                self._sleep(wait)
        # Not reached: the last turn of the loop returns or raises.
        raise AssertionError("a request ended without an answer or an error")
