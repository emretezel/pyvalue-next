"""Tests for ``pyvalue.sources.pace``: no faster than allowed, and again after a failure.

No test waits for time to pass: the clock and the wait are stand-ins.

Author: Emre Tezel
"""

import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import pytest

from pyvalue.sources import NotAtSourceError, SourceError
from pyvalue.sources.pace import Pace


class _Time:
    """A clock that only moves when something waits."""

    def __init__(self) -> None:
        self.now = 100.0
        self.waits: list[float] = []

    def clock(self) -> float:
        """Return the seconds that have passed."""
        return self.now

    def sleep(self, seconds: float) -> None:
        """Note the wait and let the time pass."""
        self.waits.append(seconds)
        self.now += seconds


def _answers(*outcomes: bytes | Exception) -> Callable[[], bytes]:
    """Return a request that gives the outcomes one after the other."""
    left = list(outcomes)

    def request() -> bytes:
        outcome = left.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    return request


def test_the_first_request_starts_at_once() -> None:
    """Nothing came before it."""
    time = _Time()
    pace = Pace(0.2, (), time.clock, time.sleep)

    assert pace.run(_answers(b"one")) == b"one"
    assert time.waits == []


def test_two_requests_start_at_least_the_interval_apart() -> None:
    """The second waits for what is left of the interval."""
    time = _Time()
    pace = Pace(0.2, (), time.clock, time.sleep)

    pace.run(_answers(b"one"))
    time.now += 0.05
    pace.run(_answers(b"two"))

    assert time.waits == [pytest.approx(0.15)]


def test_a_request_that_comes_late_does_not_wait() -> None:
    """The interval is a least distance, not a rhythm."""
    time = _Time()
    pace = Pace(0.2, (), time.clock, time.sleep)

    pace.run(_answers(b"one"))
    time.now += 5
    pace.run(_answers(b"two"))

    assert time.waits == []


def test_a_failed_request_is_made_again_after_each_wait() -> None:
    """Two failures and then an answer: the answer is the result."""
    time = _Time()
    pace = Pace(0.2, (5.0, 60.0), time.clock, time.sleep)

    answer = pace.run(_answers(SourceError("busy"), SourceError("busy"), b"at last"))

    assert answer == b"at last"
    assert time.waits == [5.0, 60.0]


def test_the_last_failure_is_the_callers() -> None:
    """After the last wait there is no further try."""
    time = _Time()
    pace = Pace(0.2, (5.0,), time.clock, time.sleep)

    with pytest.raises(SourceError, match="second"):
        pace.run(_answers(SourceError("first"), SourceError("second")))

    assert time.waits == [5.0]


def test_a_document_the_source_does_not_have_is_not_asked_for_again() -> None:
    """ADR 0045: "not there" is an answer, and asking again gives the same."""
    time = _Time()
    pace = Pace(0.2, (5.0, 60.0), time.clock, time.sleep)
    request = _answers(NotAtSourceError("nothing there"), b"never reached")

    with pytest.raises(NotAtSourceError):
        pace.run(request)

    assert time.waits == []


def test_without_further_tries_a_failure_is_final() -> None:
    """A pace may allow none."""
    time = _Time()
    pace = Pace(1.0, (), time.clock, time.sleep)

    with pytest.raises(SourceError):
        pace.run(_answers(SourceError("failed")))


def test_requests_of_several_threads_are_given_starts_the_interval_apart() -> None:
    """ADR 0088: the limit is the source's, however many ask at once."""
    waits: list[float] = []
    # A clock that stands still: every request asks at the same moment, so
    # the wait of each is the start it was given.
    pace = Pace(0.125, (), lambda: 100.0, waits.append)

    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(pool.map(lambda number: pace.run(_answers(b"%d" % number)), range(40)))

    assert answers == [b"%d" % number for number in range(40)]
    # The first starts at once. Each of the others has a start of its own.
    assert sorted(waits) == pytest.approx([0.125 * turn for turn in range(1, 40)])


def test_a_request_that_waits_before_its_next_try_holds_up_no_other() -> None:
    """ADR 0088: one minute of one download is not a minute of all of them."""
    waiting, may_go_on = threading.Event(), threading.Event()

    def sleep(seconds: float) -> None:
        # Only the wait before the further try is a long one here.
        if seconds == 60.0:
            waiting.set()
            assert may_go_on.wait(timeout=10)

    pace = Pace(0.125, (60.0,), lambda: 100.0, sleep)

    with ThreadPoolExecutor(max_workers=1) as pool:
        slow = pool.submit(pace.run, _answers(SourceError("busy"), b"at last"))
        assert waiting.wait(timeout=10)
        # The other request is in its wait. This one gets its answer now.
        assert pace.run(_answers(b"at once")) == b"at once"
        assert not slow.done()
        may_go_on.set()
        assert slow.result(timeout=10) == b"at last"
