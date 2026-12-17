"""Tests for ``pyvalue.poc.overrides``: the agent's row.

Author: Emre Tezel
"""

from datetime import date

import pytest

from pyvalue.poc.errors import PocError
from pyvalue.poc.mapping import Reading, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.statements.figures import Figure

_TERM = Term("alph:InterestCost", -1)


def test_a_row_without_days_holds_for_every_period() -> None:
    """The company's reading, for as long as nothing says otherwise."""
    row = AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, (_TERM,))

    assert row.covers(date(2016, 3, 31))
    assert row.covers(date(2026, 12, 31))


def test_a_row_holds_for_the_periods_that_end_inside_its_days() -> None:
    """A company that changed a tag in 2022 has one row to 2021 and one from 2022."""
    row = AgentRow(
        Figure.INTEREST_EXPENSE, RowKind.READ_AS, (_TERM,), date(2022, 1, 1), date(2024, 12, 31)
    )

    assert not row.covers(date(2021, 12, 31))
    assert row.covers(date(2022, 1, 1))
    assert row.covers(date(2024, 12, 31))
    assert not row.covers(date(2025, 3, 31))


def test_a_row_that_reads_a_figure_is_the_sum_of_the_tags_a_report_states() -> None:
    """Any one of its tags is enough: a company prints the parts it has."""
    row = AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, (_TERM,))

    assert row.reading == Reading((_TERM,), 1)
    assert row.changes_reading


def test_only_right_as_loaded_leaves_the_reading_alone() -> None:
    """ "Not printed" takes the figure's amount away; "right as loaded" changes nothing."""
    assert AgentRow(Figure.COST_OF_REVENUE, RowKind.NOT_PRINTED).changes_reading
    assert not AgentRow(Figure.COST_OF_REVENUE, RowKind.AS_LOADED).changes_reading


@pytest.mark.parametrize("kind", [RowKind.NOT_PRINTED, RowKind.AS_LOADED])
def test_only_a_row_that_reads_a_figure_names_tags(kind: RowKind) -> None:
    """A row that names a tag and says the line is not printed contradicts itself."""
    with pytest.raises(PocError, match="only a row that reads the figure from tags"):
        AgentRow(Figure.COST_OF_REVENUE, kind, (_TERM,))


def test_a_row_that_reads_a_figure_names_at_least_one_tag() -> None:
    """A reading from nothing is "not printed", and has to say so."""
    with pytest.raises(PocError, match="names at least one"):
        AgentRow(Figure.COST_OF_REVENUE, RowKind.READ_AS)


def test_a_rows_days_are_in_order() -> None:
    """A row from 2025 to 2022 holds for no period: it is a mistake."""
    with pytest.raises(PocError, match="first day is after its last"):
        AgentRow(
            Figure.COST_OF_REVENUE, RowKind.NOT_PRINTED, (), date(2025, 1, 1), date(2022, 1, 1)
        )
