"""Work on several things at the same time, each in a thread of its own.

Two parts of pyvalue wait far more than they compute: the download waits for
the SEC (ADR 0088), and an agent waits for a model (ADR 0089). Each has a
list of things to work that do not meet, the filings of a run or its
companies, and gains nothing from working them one after another. This module
is the one loop both use.

The rule of the loop is that a thing is started only when another has ended
and been handed to the caller. So the caller always knows what has ended
before anything further begins, and can say "start no more": what is under
way then still ends, and is handed over like the rest. Nothing is ever cut
off half-way by the loop itself.

What the caller is handed, it is handed by the thread that called the loop,
one at a time. So the caller's own counting needs no lock; only what the
work of two things shares does.

Author: Emre Tezel
"""

import threading
from collections.abc import Callable, Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from itertools import islice


def work_side_by_side[Item, Result](
    items: Sequence[Item],
    work: Callable[[Item], Result],
    workers: int,
    ended: Callable[[Item, Future[Result]], bool],
    *,
    threads: str,
    leaving: threading.Event | None = None,
) -> None:
    """Do the work of every item, several at a time, and hand each that ends to the caller.

    An item is started only when another has ended and been handed over. So
    once the caller says to start no more, not one more is started, and what
    is under way then is ended and handed over.

    Args:
        items: What is to be worked, started in this order.
        work: What is done for one item. It runs in a thread of its own, so
            what the work of two items shares has to be safe for that.
        workers: How many at a time. With one, they are done in order.
        ended: Told each item whose work has ended, with its future, by the
            calling thread; where several ended together, in the order they
            were started. It returns whether further items may be started;
            once it has said no, none is. What it raises ends the loop: no
            further item is started, and those under way are waited for.
        threads: What the threads are called, for whoever looks at them.
        leaving: Set when the loop is left by an error or an interruption
            while work is under way, before that work is waited for. Work
            that looks at it can end early; work that does not runs to its
            end. Not set when the loop ends in the ordinary way.
    """
    go_on = True
    left = iter(items)
    under_way: dict[Future[Result], Item] = {}
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix=threads) as pool:
        try:
            while True:
                if go_on:
                    for item in islice(left, workers - len(under_way)):
                        under_way[pool.submit(work, item)] = item
                if not under_way:
                    return
                done, _ = wait(under_way, return_when=FIRST_COMPLETED)
                # In the order they were started, where several ended together.
                for each in [future for future in under_way if future in done]:
                    go_on = ended(under_way.pop(each), each) and go_on
        except BaseException:
            # The pool waits for what is under way as this block is left.
            # Whoever can end early is told first.
            if leaving is not None:
                leaving.set()
            raise
