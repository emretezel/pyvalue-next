"""Regression: a percentage below zero was written a whole point too low.

``pyvalue.poc2.tax_rate.percent`` writes a fraction as a percentage with two
decimals. It was written for tax rates, which are never below zero, and took
the whole part and the hundredths apart by whole division. For a negative
number that rounds down and leaves a positive rest: -1.20% was written
``-2.80``. Nothing reached it until the returns on capital were written with
it (ADR 0150): a year with an operating loss has a return below zero, as
Ford's 2025, -5.63%, which would have been written ``-6.37``.

Author: Emre Tezel
"""

from fractions import Fraction

import pytest

from pyvalue.poc2.tax_rate import percent

pytestmark = pytest.mark.regression


def test_a_percentage_below_zero_keeps_its_digits() -> None:
    """The sign is written apart, so the digits are those of the positive number."""
    assert percent(Fraction(-12, 1_000)) == "-1.20"
    assert percent(Fraction(-563, 10_000)) == "-5.63"
    assert percent(Fraction(-1, 2)) == "-50.00"
    assert percent(Fraction(-1, 200)) == "-0.50"
    # A number that rounds to nothing has no sign.
    assert percent(Fraction(-1, 100_000)) == "0.00"
    # Halfway is to the even hundredth on both sides of zero.
    assert percent(Fraction(-1, 800)) == "-0.12"
    assert percent(Fraction(1, 800)) == "0.12"
