"""Tests for ``pyvalue.statements.load.signs``: a reversed sign is turned on two pieces of evidence.

The cases are made-up reports in the shape of the real ones. Of ADR 0059:
Hilton's reports that type income tax reversed in every column, Carnival's
one wrong amount, Dover's report with one column that can be judged, and the
coincidences that must be left alone. Of ADR 0061, for net interest: Emera's
reports whose own sums say "turned" in two columns, Burlington's that only
another report proves wrong, and TFI International's, proven wrong by a
report that was itself turned.

Author: Emre Tezel
"""

from collections.abc import Collection, Sequence
from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from pyvalue.db import FoundAs
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.net_interest import InterestColumns
from pyvalue.statements.load.signs import settle_signs
from pyvalue.statements.load.tags import Figured

_M: int = 1_000_000

_PRETAX: Figure = Figure.PRETAX_INCOME
_TAX: Figure = Figure.INCOME_TAX
_NET: Figure = Figure.NET_INCOME
_PARENT: Figure = Figure.NET_INCOME_TO_PARENT
_INTEREST: Figure = Figure.NET_INTEREST_EXPENSE

# A report whose own sums say nothing of its net-interest line.
_NOTHING: InterestColumns = InterestColumns(frozenset(), frozenset())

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


def _says(as_typed: Collection[int] = (), turned: Collection[int] = ()) -> InterestColumns:
    """What a report's own sums say of its net-interest line: the years of each word."""
    return InterestColumns(
        frozenset((date(year, 1, 1), date(year, 12, 31)) for year in as_typed),
        frozenset((date(year, 1, 1), date(year, 12, 31)) for year in turned),
    )


def _settled(
    *reports: _Report, says: Sequence[InterestColumns] = ()
) -> list[dict[int, dict[Figure, tuple[int, FoundAs]]]]:
    """Settle the signs of a company's reports; each amount in millions with how it was found.

    Args:
        reports: The reports, oldest first.
        says: What each report's own sums say of its net-interest line;
            nothing when not given.
    """
    settled = settle_signs(
        [_figures(report) for report in reports], says or [_NOTHING] * len(reports)
    )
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

    assert settle_signs([figures], [_NOTHING]) == [figures]


# One report's net interest expense by year, in millions, with what its own
# sums say of the line.
type _Interest = tuple[dict[int, int], InterestColumns]


def _net_interest(*reports: _Interest) -> list[dict[int, tuple[int, FoundAs]]]:
    """Settle the reports' net interest; each year's amount in millions with how it was found."""
    settled = _settled(
        *({year: {_INTEREST: amount} for year, amount in stated.items()} for stated, _ in reports),
        says=[says for _, says in reports],
    )
    return [{year: column[_INTEREST] for year, column in report.items()} for report in settled]


def _stated(report: dict[int, int]) -> dict[int, tuple[int, FoundAs]]:
    """A report's net interest as it typed it: nothing turned."""
    return {year: (amount, FoundAs.STATED) for year, amount in report.items()}


def _turned(report: dict[int, int]) -> dict[int, tuple[int, FoundAs]]:
    """A report's net interest with every amount turned."""
    return {year: (-amount, FoundAs.SIGN_CORRECTED) for year, amount in report.items()}


def test_two_columns_that_say_turned_turn_the_whole_reports_net_interest() -> None:
    """Emera's report for 2020: its sum holds only with the line turned, in both columns.

    A third column that no sum judges is turned too: the report types the
    line reversed throughout.
    """
    report = {2021: -100, 2020: -90, 2019: -80}

    (settled,) = _net_interest((report, _says(turned=[2021, 2020])))

    assert settled == _turned(report)


def test_one_column_that_says_turned_turns_nothing() -> None:
    """One column can be a coincidence, as for the profit sum."""
    report = {2021: -100, 2020: -90}

    assert _net_interest((report, _says(turned=[2021]))) == [_stated(report)]


def test_a_column_that_says_as_typed_stops_the_whole_report() -> None:
    """Two columns say "turned" and a third holds as typed: no clear word on the report."""
    report = {2021: -100, 2020: -90, 2019: 80}

    assert _net_interest((report, _says(as_typed=[2019], turned=[2021, 2020]))) == [_stated(report)]


def test_a_proven_report_turns_the_one_amount_of_a_report_with_a_proven_column() -> None:
    """Burlington's report of March 2022 types fiscal 2021 reversed and fiscal 2020 right."""
    wrong_in_one = {2021: -67, 2020: 98}
    a_year_later = {2022: 62, 2021: 67}

    first, second = _net_interest(
        (wrong_in_one, _says(as_typed=[2020])), (a_year_later, _says(as_typed=[2022, 2021]))
    )

    assert first == {2021: (67, FoundAs.SIGN_CORRECTED), 2020: (98, FoundAs.STATED)}
    assert second == _stated(a_year_later)


def test_a_proven_report_turns_a_whole_report_that_nothing_speaks_for() -> None:
    """Burlington's report for fiscal 2015: the report after it states two of its years right.

    Its column for fiscal 2013 is stated by no other report, and is turned
    with the others: the report types the line reversed.
    """
    reversed_report = {2015: -59, 2014: -84, 2013: -128}
    a_year_later = {2016: 56, 2015: 59, 2014: 84}

    first, second = _net_interest(
        (reversed_report, _NOTHING), (a_year_later, _says(as_typed=[2016, 2015, 2014]))
    )

    assert first == _turned(reversed_report)
    assert second == _stated(a_year_later)


def test_a_report_turned_by_its_own_columns_proves_another_wrong() -> None:
    """TFI International: the report for 2021 is turned by its columns, and settles the next.

    The report for 2022 types every finance line reversed, so its own sums
    say nothing; its 2021 disagrees with the proven one.
    """
    for_2021 = {2021: -73, 2020: -54}
    for_2022 = {2022: -80, 2021: -73}

    first, second = _net_interest((for_2021, _says(turned=[2021, 2020])), (for_2022, _NOTHING))

    assert first == _turned(for_2021)
    assert second == _turned(for_2022)


def test_two_reports_of_which_neither_is_proven_settle_nothing() -> None:
    """Burlington's fiscal 2019: no sum judges the column in either report."""
    one, other = {2019: 51}, {2019: -51}

    assert _net_interest((one, _NOTHING), (other, _NOTHING)) == [_stated(one), _stated(other)]


def test_two_proven_reports_that_disagree_settle_nothing() -> None:
    """Each report's own sum holds as typed: neither is the one to turn."""
    one, other = {2019: 51}, {2019: -51}

    assert _net_interest((one, _says(as_typed=[2019])), (other, _says(as_typed=[2019]))) == [
        _stated(one),
        _stated(other),
    ]


def test_a_proven_report_with_the_same_sign_turns_nothing() -> None:
    """Two reports that agree are no finding, whatever their sign."""
    one, other = {2019: -51}, {2019: -51}

    assert _net_interest((one, _says(as_typed=[2019])), (other, _NOTHING)) == [
        _stated(one),
        _stated(other),
    ]


def test_an_amount_a_proven_report_states_alike_speaks_for_its_report() -> None:
    """A report with no sum types one amount wrong: its right amount is not turned with it."""
    wrong_in_one = {2021: -100, 2020: 90}
    proven = {2021: 100, 2020: 90}

    first, second = _net_interest((wrong_in_one, _NOTHING), (proven, _says(as_typed=[2021, 2020])))

    assert first == {2021: (100, FoundAs.SIGN_CORRECTED), 2020: (90, FoundAs.STATED)}
    assert second == _stated(proven)


def test_an_amount_one_proven_report_states_alike_is_not_turned_on_anothers_word() -> None:
    """Two proven reports disagree on a year: a third that sides with one is left alone."""
    one, other, third = {2021: 100}, {2021: -100}, {2021: -100, 2020: -90}

    assert _net_interest(
        (one, _says(as_typed=[2021])), (other, _says(as_typed=[2021])), (third, _NOTHING)
    ) == [_stated(one), _stated(other), _stated(third)]


def test_a_report_turned_by_its_own_columns_is_not_turned_again() -> None:
    """Its third column then disagrees with a proven report: neither is touched again.

    Turned back, the amount would be as the report typed it and still marked
    as corrected. The two are left for a person, as `sign_differs`.
    """
    turned_whole = {2021: -100, 2020: -90, 2019: -80}
    proven = {2019: -80}

    first, second = _net_interest(
        (turned_whole, _says(turned=[2021, 2020])), (proven, _says(as_typed=[2019]))
    )

    assert first == _turned(turned_whole)
    assert second == _stated(proven)


_YEARS: list[int] = [2017, 2018, 2019]
_COLUMN = st.fixed_dictionaries(
    {
        _PRETAX: st.sampled_from([-100, 100]),
        _TAX: st.sampled_from([-30, 0, 30]),
        _NET: st.sampled_from([-130, -70, 70, 130]),
        _INTEREST: st.sampled_from([-20, 20]),
        Figure.REVENUE: st.just(1000),
    }
)
_REPORT = st.dictionaries(st.sampled_from(_YEARS), _COLUMN, min_size=1)
# What a report's own sums say: each year "as typed", "turned" or nothing.
_SAYS = st.builds(
    lambda words: _says(
        as_typed=[year for year, word in words.items() if word == "as typed"],
        turned=[year for year, word in words.items() if word == "turned"],
    ),
    st.dictionaries(st.sampled_from(_YEARS), st.sampled_from(["as typed", "turned"])),
)


@given(st.lists(st.tuples(_REPORT, _SAYS), min_size=1, max_size=3))
def test_settling_changes_nothing_but_a_sign_of_the_figures_it_judges(
    reports: list[tuple[_Report, InterestColumns]],
) -> None:
    """Whatever the reports type, an amount keeps its size, its place and its facts.

    An amount is turned once or not at all: one turned back would be as
    typed, and marked as corrected.
    """
    before = [_figures(report) for report, _ in reports]

    after = settle_signs(before, [says for _, says in reports])

    assert len(after) == len(before)
    for figures, settled in zip(before, after, strict=True):
        assert len(settled) == len(figures)
        for old, new in zip(figures, settled, strict=True):
            if new == old:
                continue
            assert old.figure in (_PRETAX, _TAX, _NET, _INTEREST)
            assert old.value is not None
            assert new.value == -old.value
            assert new.found_as is FoundAs.SIGN_CORRECTED
            assert (new.figure, new.first_day, new.last_day, new.facts) == (
                old.figure,
                old.first_day,
                old.last_day,
                old.facts,
            )


@given(st.lists(_REPORT, min_size=1, max_size=3))
def test_net_interest_is_never_turned_without_a_word_from_a_reports_own_sums(
    reports: list[_Report],
) -> None:
    """Two reports that disagree settle nothing by themselves (ADR 0061)."""
    before = [_figures(report) for report in reports]

    after = settle_signs(before, [_NOTHING] * len(reports))

    for figures, settled in zip(before, after, strict=True):
        for old, new in zip(figures, settled, strict=True):
            assert old.figure is not _INTEREST or new == old
