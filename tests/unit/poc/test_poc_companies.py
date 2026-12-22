"""Tests for ``pyvalue.poc.companies``: the trial's companies.

Author: Emre Tezel
"""

from pyvalue.poc.companies import COMPANIES, DRAWN, FIRST_SEVEN, Company


def test_the_trial_is_the_seven_it_was_built_on_and_those_drawn() -> None:
    """ADR 0077, ADR 0082, ADR 0084: the seven first and unchanged, then 29 of the 30 drawn.

    Each company is named once and each number has ten digits.
    """
    assert [company.name for company in FIRST_SEVEN] == [
        "Nvidia",
        "Adobe",
        "Microsoft",
        "Apple",
        "AT&T",
        "Caterpillar",
        "Broadridge",
    ]
    assert len(DRAWN) == 29
    assert COMPANIES == FIRST_SEVEN + DRAWN
    assert len({company.name for company in COMPANIES}) == len(COMPANIES)
    assert len({company.number for company in COMPANIES}) == len(COMPANIES)
    assert all(len(each.number) == 10 and each.number.isdigit() for each in COMPANIES)
    # They were drawn in the order of the SEC's numbers, and stand so.
    drawn = [company.number for company in DRAWN]
    assert drawn == sorted(drawn)
    # None of them changed its number: each is read under one (ADR 0090).
    assert all(each.numbers == (each.number,) for each in COMPANIES)


def test_a_company_is_saved_under_the_number_that_names_it_and_its_former_ones() -> None:
    """ADR 0090: the number that names it first."""
    moved = Company("Moved Inc", "0000002002", ("0000001001", "0000001500"))

    assert moved.numbers == ("0000002002", "0000001001", "0000001500")
