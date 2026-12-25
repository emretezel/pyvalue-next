"""Tests for ``pyvalue.poc2.companies``: the sample of sixteen.

Author: Emre Tezel
"""

import pytest

from pyvalue.poc.companies import COMPANIES
from pyvalue.poc2.companies import DRAWN, KNOWN, PICKED, SAMPLE, named
from pyvalue.poc2.errors import Poc2Error


def test_the_sample_is_eleven_picked_and_five_drawn_each_once() -> None:
    """The author's sample of 2026-12-25 (ADR 0139)."""
    assert (len(PICKED), len(DRAWN), len(SAMPLE)) == (11, 5, 16)
    assert len({company.number for company in SAMPLE}) == 16
    assert len({company.name for company in SAMPLE}) == 16
    assert all(len(company.number) == 10 and company.number.isdigit() for company in SAMPLE)


def test_the_drawn_are_outside_the_first_trial_which_the_prompt_was_never_tuned_on() -> None:
    """They were drawn from the US companies that are neither in the first trial nor picked."""
    first_trial = {company.number for company in COMPANIES}

    assert not first_trial & {company.number for company in DRAWN}


def test_a_company_is_asked_for_by_its_name() -> None:
    """Of the sample, or of the first trial, in the order they are known in."""
    assert [company.name for company in named(["Apple", "Deere", "Amazon"])] == [
        "Deere",
        "Amazon",
        "Apple",
    ]
    assert len({company.name for company in KNOWN}) == len(KNOWN)
    with pytest.raises(Poc2Error, match="knows no company named Enron, Zzz; it knows: Deere"):
        named(["Zzz", "Enron", "Deere"])
