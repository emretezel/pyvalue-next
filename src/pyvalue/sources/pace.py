"""Ask a source no faster than it allows, and ask again when a request fails.

A source says how many requests it takes: the SEC ten a second, OpenFIGI's
keyless service about twenty-five a minute. A client that goes faster is
blocked for a while. And a request to a busy server fails now and then for no
reason that lasts. One small object per source holds both habits, so that the
code that downloads says only what it wants.

The clock and the wait are handed in, so a test runs without waiting.

Author: Emre Tezel
"""

import time
from collections.abc import Callable

from pyvalue.sources.errors import NotAtSourceError, SourceError


class Pace:
    """The pace of the requests to one source.

    Requests made through ``run`` start at least ``interval`` seconds apart.
    A request that fails is made again after each of ``waits``; when the last
    try fails too, its error is the caller's.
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
            interval: The least number of seconds between the starts of two
                requests.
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
        # When the last request started; none has yet.
        self._last_start: float | None = None

    def _wait_for_the_next_turn(self) -> None:
        """Wait until a request may start, and note that one does."""
        if self._last_start is not None:
            remaining = self._last_start + self._interval - self._clock()
            if remaining > 0:
                self._sleep(remaining)
        self._last_start = self._clock()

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
