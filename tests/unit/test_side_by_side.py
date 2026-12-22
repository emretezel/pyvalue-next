"""Tests for ``pyvalue.side_by_side``: several things worked at once, one started as another ends.

Author: Emre Tezel
"""

import threading
from concurrent.futures import Future

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from pyvalue.side_by_side import work_side_by_side


class _Counted:
    """Work that counts how many of it are under way at the same time."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._inside = 0
        self.most = 0
        self.started: list[int] = []

    def __call__(self, item: int) -> int:
        with self._lock:
            self._inside += 1
            self.most = max(self.most, self._inside)
            self.started.append(item)
        # Long enough for the others to be started beside it.
        threading.Event().wait(0.01)
        with self._lock:
            self._inside -= 1
        return item * item


def test_every_item_is_worked_and_handed_over_once_with_its_result() -> None:
    """Whatever ends first, each item comes back with what its own work gave."""
    handed: dict[int, int] = {}

    def ended(item: int, future: Future[int]) -> bool:
        handed[item] = future.result()
        return True

    work_side_by_side(range(20), _Counted(), 4, ended, threads="test")

    assert handed == {item: item * item for item in range(20)}


def test_never_more_than_the_workers_are_under_way() -> None:
    """Four at a time means four, and all four are used."""
    work = _Counted()

    work_side_by_side(range(24), work, 4, lambda item, future: True, threads="test")

    assert work.most == 4


def test_with_one_worker_the_items_are_worked_in_order() -> None:
    """One at a time is the order they were given in."""
    work = _Counted()
    handed: list[int] = []

    def ended(item: int, future: Future[int]) -> bool:
        handed.append(item)
        return True

    work_side_by_side([5, 3, 8, 1], work, 1, ended, threads="test")

    assert work.started == handed == [5, 3, 8, 1]
    assert work.most == 1


def test_once_the_caller_says_stop_no_further_item_is_started() -> None:
    """What is under way then still ends and is handed over."""
    work = _Counted()
    handed: list[int] = []

    def ended(item: int, future: Future[int]) -> bool:
        handed.append(item)
        # Stop at the first that ends, and say yes again afterwards: a stop
        # is not taken back.
        return len(handed) > 1

    work_side_by_side(range(50), work, 4, ended, threads="test")

    # The four that were started with the first, and not one more.
    assert sorted(work.started) == [0, 1, 2, 3]
    assert sorted(handed) == [0, 1, 2, 3]


def test_an_error_of_the_work_reaches_the_caller_in_the_future() -> None:
    """The loop judges nothing: the caller decides what a failure means."""

    def work(item: int) -> int:
        if item == 2:
            raise ValueError("two cannot be worked")
        return item

    failures: list[tuple[int, str]] = []

    def ended(item: int, future: Future[int]) -> bool:
        failure = future.exception()
        if failure is not None:
            failures.append((item, str(failure)))
        return True

    work_side_by_side(range(5), work, 2, ended, threads="test")

    assert failures == [(2, "two cannot be worked")]


def test_an_error_of_the_caller_ends_the_loop_and_says_so_to_the_work_under_way() -> None:
    """Nothing further is started, and work that looks at the sign can end early."""
    leaving = threading.Event()
    started: list[int] = []
    saw_the_sign: list[int] = []

    def work(item: int) -> int:
        started.append(item)
        if item > 0 and leaving.wait(5):
            saw_the_sign.append(item)
        return item

    def ended(item: int, future: Future[int]) -> bool:
        raise RuntimeError("the caller cannot go on")

    with pytest.raises(RuntimeError, match="the caller cannot go on"):
        work_side_by_side(range(10), work, 3, ended, threads="test", leaving=leaving)

    assert sorted(started) == [0, 1, 2]
    assert sorted(saw_the_sign) == [1, 2]


def test_the_sign_is_not_set_when_the_loop_ends_in_the_ordinary_way() -> None:
    """Also when the caller said to start no more."""
    leaving = threading.Event()

    work_side_by_side(
        range(6), _Counted(), 2, lambda item, future: False, threads="test", leaving=leaving
    )

    assert not leaving.is_set()


@settings(max_examples=25, deadline=None)
@given(items=st.lists(st.integers(), max_size=30), workers=st.integers(min_value=1, max_value=8))
def test_any_number_of_workers_hands_over_the_same_items(items: list[int], workers: int) -> None:
    """Side by side changes when an item is worked, never whether."""
    handed: list[int] = []

    def ended(item: int, future: Future[int]) -> bool:
        handed.append(future.result())
        return True

    work_side_by_side(items, lambda item: item, workers, ended, threads="test")

    assert sorted(handed) == sorted(items)
