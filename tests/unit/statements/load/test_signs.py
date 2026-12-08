"""Tests for ``pyvalue.statements.load.signs``: a reversed sign is turned on two pieces of evidence.

The cases are made-up reports in the shape of the real ones of ADR 0059:
Hilton's reports that type income tax reversed in every column, Carnival's
one wrong amount, Dover's report with one column that can be judged, and the
coincidences that must be left alone.

Author: Emre Tezel
"""

from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from pyvalue.db import FoundAs
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.signs import settle_signs
from pyvalue.statements.load.tags import Figured

_M: int = 1_000_000

_PRETAX: Figure = Figure.PRETAX_INCOME
_TAX: Figure = Figure.INCOME_TAX
_NET: Figure = Figure.NET_INCOME
_PARENT: Figure = Figure.NET_INCOME_TO_PARENT

# One report: its columns by year, each with the amounts it types, in millions.
type _Report = dict[int, dict[Figure, int]]


def _figures(report: _Report) -> tuple[Figured, ...]:
    """A report's figures as the first pass gives them, each resting on one fact."""
    return tuple(
        Figured(
            figure,
            date(year, 1, 1),
            date(year, 12, 31),
            amount * _M,
            "USD",
            _M,
            FoundAs.STATED,
            (position,),
        )
        for position, (year, figure, amount) in enumerate(
            (year, figure, amount)
            for year, column in report.items()
            for figure, amount in column.items()
        )
    )


def _settled(*reports: _Report) -> list[dict[int, dict[Figure, tuple[int, FoundAs]]]]:
    """Settle the signs of a company's reports; each amount in millions with how it was found."""
    settled = settle_signs([_figures(report) for report in reports])
    result: list[dict[int, dict[Figure, tuple[int, FoundAs]]]] = []
    for figures in settled:
        columns: dict[int, dict[Figure, tuple[int, FoundAs]]] = {}
        for each in figures:
            assert each.value is not None
            columns.setdefault(each.last_day.year, {})[each.figure] = (
                each.value // _M,
                each.found_as,
            )
        result.append(columns)
    return result


def _amounts(*reports: _Report) -> list[dict[int, dict[Figure, int]]]:
    """The settled amounts alone, in millions."""
    return [
        {
            year: {figure: amount for figure, (amount, _) in column.items()}
            for year, column in report.items()
        }
        for report in _settled(*reports)
    ]


def test_two_columns_that_speak_for_one_sign_turn_the_whole_report() -> None:
    """The made-up report of ADR 0059: 100 less -30 is not 70, and 100 less 30 is."""
    report: _Report = {
        2019: {_PRETAX: 100, _TAX: -30, _NET: 70},
        2018: {_PRETAX: 90, _TAX: -25, _NET: 65},
        # A column that cannot be judged, a business sold in it: turned too,
        # because the report types the line reversed throughout.
        2017: {_PRETAX: 80, _TAX: -20, _NET: 75},
    }

    (settled,) = _settled(report)

    assert settled == {
        2019: {
            _PRETAX: (100, FoundAs.STATED),
            _TAX: (30, FoundAs.SIGN_CORRECTED),
            _NET: (70, FoundAs.STATED),
        },
        2018: {
            _PRETAX: (90, FoundAs.STATED),
            _TAX: (25, FoundAs.SIGN_CORRECTED),
            _NET: (65, FoundAs.STATED),
        },
        2017: {
            _PRETAX: (80, FoundAs.STATED),
            _TAX: (20, FoundAs.SIGN_CORRECTED),
            _NET: (75, FoundAs.STATED),
        },
    }


def test_a_tax_benefit_typed_as_an_expense_is_turned_the_other_way() -> None:
    """Hilton's report for 2018 types the tax benefit of 2017, -336, as +336."""
    report: _Report = {
        2018: {_PRETAX: 1078, _TAX: -309, _NET: 769},
        2017: {_PRETAX: 748, _TAX: 336, _NET: 1084},
    }

    assert _amounts(report) == [
        {
            2018: {_PRETAX: 1078, _TAX: 309, _NET: 769},
            2017: {_PRETAX: 748, _TAX: -336, _NET: 1084},
        }
    ]


def test_one_column_alone_turns_nothing() -> None:
    """Sempra: equity earnings of twice the tax make one column speak, by coincidence."""
    report: _Report = {
        2019: {_PRETAX: 100, _TAX: 5, _NET: 105},
        2018: {_PRETAX: 90, _TAX: 4, _NET: 80},
    }

    assert _amounts(report) == [report]


def test_a_column_that_holds_as_typed_stops_the_whole_report() -> None:
    """Two columns speak for a turned tax and a third adds up as typed: no clear word."""
    report: _Report = {
        2019: {_PRETAX: 100, _TAX: -30, _NET: 70},
        2018: {_PRETAX: 90, _TAX: -25, _NET: 65},
        2017: {_PRETAX: 80, _TAX: 20, _NET: 60},
    }

    assert _amounts(report) == [report]


def test_another_reports_opposite_sign_turns_one_amount() -> None:
    """Carnival's report for 2018 types the tax of 2016 as -49; its other columns add up."""
    older: _Report = {2016: {_PRETAX: 2828, _TAX: 49, _NET: 2779}}
    newer: _Report = {
        2018: {_PRETAX: 3206, _TAX: 54, _NET: 3152},
        2017: {_PRETAX: 2666, _TAX: 60, _NET: 2606},
        2016: {_PRETAX: 2828, _TAX: -49, _NET: 2779},
    }

    first, second = _settled(older, newer)

    assert first[2016][_TAX] == (49, FoundAs.STATED)
    assert second[2016][_TAX] == (49, FoundAs.SIGN_CORRECTED)
    assert second[2017][_TAX] == (60, FoundAs.STATED)
    assert second[2018][_TAX] == (54, FoundAs.STATED)


def test_another_reports_opposite_sign_turns_a_whole_report_with_no_column_as_typed() -> None:
    """Dover's report of April 2019: one column speaks, the other holds a business sold.

    The report a year later states the first column right, so the report
    types the line reversed, also in the column that cannot be judged.
    """
    reversed_report: _Report = {
        2019: {_PRETAX: 130, _TAX: -25, _NET: 105},
        2018: {_PRETAX: 134, _TAX: -24, _NET: 131},
    }
    a_year_later: _Report = {
        2020: {_PRETAX: 200, _TAX: 40, _NET: 160},
        2019: {_PRETAX: 130, _TAX: 25, _NET: 105},
    }

    first, second = _amounts(reversed_report, a_year_later)

    assert first == {
        2019: {_PRETAX: 130, _TAX: 25, _NET: 105},
        2018: {_PRETAX: 134, _TAX: 24, _NET: 131},
    }
    assert second == a_year_later


def test_a_report_that_speaks_for_a_turned_sign_is_no_evidence_against_another() -> None:
    """Two reports with opposite signs whose columns both fail as typed settle nothing."""
    one: _Report = {2019: {_PRETAX: 100, _TAX: -30, _NET: 70}}
    other: _Report = {2019: {_PRETAX: 100, _TAX: 30, _NET: 130}}

    assert _amounts(one, other) == [one, other]


def test_the_same_sign_in_another_report_is_no_evidence() -> None:
    """Hilton's quarters of 2019 are typed reversed by two reports: only two columns settle it."""
    one: _Report = {2019: {_PRETAX: 100, _TAX: -30, _NET: 70}}
    other: _Report = {2019: {_PRETAX: 100, _TAX: -30, _NET: 70}}

    assert _amounts(one, other) == [one, other]


def test_a_tax_line_of_zero_is_no_evidence() -> None:
    """With no tax the sum holds as typed and with the tax turned: the column gives no word."""
    report: _Report = {
        2019: {_PRETAX: 100, _TAX: 0, _NET: 100},
        2018: {_PRETAX: 90, _TAX: -25, _NET: 65},
    }

    assert _amounts(report) == [report]


def test_a_pretax_loss_typed_as_a_profit_is_turned() -> None:
    """Grab's reports for 2022 and 2023 type the loss before tax as a positive amount."""
    report: _Report = {
        2021: {_PRETAX: 3552, _TAX: 3, _NET: -3555},
        2020: {_PRETAX: 2743, _TAX: 2, _NET: -2745},
    }

    assert _amounts(report) == [
        {
            2021: {_PRETAX: -3552, _TAX: 3, _NET: -3555},
            2020: {_PRETAX: -2743, _TAX: 2, _NET: -2745},
        }
    ]


def test_net_income_typed_reversed_is_turned_on_another_reports_word() -> None:
    """Goldman Sachs: a later report types the net income of an earlier period as negative."""
    older: _Report = {2020: {_PRETAX: 6500, _TAX: 1547, _NET: 4953}}
    newer: _Report = {
        2021: {_PRETAX: 22000, _TAX: 4300, _NET: 17700},
        2020: {_PRETAX: 6500, _TAX: 1547, _NET: -4953},
    }

    _, second = _settled(older, newer)

    assert second[2020][_NET] == (4953, FoundAs.SIGN_CORRECTED)
    assert second[2021][_NET] == (17700, FoundAs.STATED)


def test_the_parents_share_stands_in_where_no_group_net_income_is_stated() -> None:
    """A company without minority shareholders states one net income, under the parent's tag."""
    report: _Report = {
        2019: {_PRETAX: 100, _TAX: -30, _PARENT: 70},
        2018: {_PRETAX: 90, _TAX: -25, _PARENT: 65},
    }

    assert _amounts(report) == [
        {
            2019: {_PRETAX: 100, _TAX: 30, _PARENT: 70},
            2018: {_PRETAX: 90, _TAX: 25, _PARENT: 65},
        }
    ]


def test_the_groups_net_income_is_the_one_judged_where_both_are_stated() -> None:
    """With minority shareholders the parent's share is less than pretax income less tax."""
    report: _Report = {
        2019: {_PRETAX: 100, _TAX: -30, _NET: 70, _PARENT: 60},
        2018: {_PRETAX: 90, _TAX: -25, _NET: 65, _PARENT: 55},
    }

    (settled,) = _amounts(report)

    assert settled[2019] == {_PRETAX: 100, _TAX: 30, _NET: 70, _PARENT: 60}
    assert settled[2018] == {_PRETAX: 90, _TAX: 25, _NET: 65, _PARENT: 55}


def test_amounts_rounded_to_millions_add_up_within_their_rounding() -> None:
    """100.4, 30.4 and 70.0 are typed as 100, 30 and 70; 99.6 less 30.4 is typed 100, 30, 69."""
    report: _Report = {
        2019: {_PRETAX: 100, _TAX: 30, _NET: 69},
        2018: {_PRETAX: 90, _TAX: 25, _NET: 65},
    }

    assert _amounts(report) == [report]


def test_a_figure_the_checks_left_out_and_a_balance_are_passed_over() -> None:
    """An amount left out has nothing to judge with, and a balance is of no column."""
    left_out = Figured(
        _TAX, date(2019, 1, 1), date(2019, 12, 31), None, "USD", _M, FoundAs.STATED, (0,)
    )
    pretax = Figured(
        _PRETAX, date(2019, 1, 1), date(2019, 12, 31), 100 * _M, "USD", _M, FoundAs.STATED, (1,)
    )
    net = Figured(
        _NET, date(2019, 1, 1), date(2019, 12, 31), 70 * _M, "USD", _M, FoundAs.STATED, (2,)
    )
    cash = Figured(Figure.CASH, None, date(2019, 12, 31), 5 * _M, "USD", _M, FoundAs.STATED, (3,))
    figures = (left_out, pretax, net, cash)

    assert settle_signs([figures]) == [figures]


_COLUMN = st.fixed_dictionaries(
    {
        _PRETAX: st.sampled_from([-100, 100]),
        _TAX: st.sampled_from([-30, 0, 30]),
        _NET: st.sampled_from([-130, -70, 70, 130]),
        Figure.REVENUE: st.just(1000),
    }
)
_REPORT = st.dictionaries(st.sampled_from([2017, 2018, 2019]), _COLUMN, min_size=1)


@given(st.lists(_REPORT, min_size=1, max_size=3))
def test_settling_changes_nothing_but_a_sign_of_the_three_figures(reports: list[_Report]) -> None:
    """Whatever the reports type, an amount keeps its size, its place and its facts."""
    before = [_figures(report) for report in reports]

    after = settle_signs(before)

    assert len(after) == len(before)
    for figures, settled in zip(before, after, strict=True):
        assert len(settled) == len(figures)
        for old, new in zip(figures, settled, strict=True):
            if new == old:
                continue
            assert old.figure in (_PRETAX, _TAX, _NET)
            assert old.value is not None
            assert new.value == -old.value
            assert new.found_as is FoundAs.SIGN_CORRECTED
            assert (new.figure, new.first_day, new.last_day, new.facts) == (
                old.figure,
                old.first_day,
                old.last_day,
                old.facts,
            )
