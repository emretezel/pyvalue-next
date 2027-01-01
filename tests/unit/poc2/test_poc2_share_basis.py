"""Tests for the basis rule of share counts (ADR 0169).

``pyvalue.poc2.share_basis`` is handed what each report states and gives
what each report's counts are multiplied by. No report, tag or answer is
made here: a report is a number, the oldest the smallest.

Author: Emre Tezel
"""

from datetime import date
from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.poc2.share_basis import Basis, Counted, Split, basis_of

_MILLION: int = 1_000_000


def _year(number: int) -> tuple[date, date]:
    """Return the first and last day of a made-up fiscal year."""
    return date(2000 + number, 1, 1), date(2000 + number, 12, 31)


def _counted(report: int, year: int, shares: int) -> Counted:
    return Counted(report, *_year(year), shares)


def _newest(counts: list[Counted], basis: Basis) -> dict[int, int]:
    """Return each year's count on the one basis, as the newest report that states it has it."""
    found: dict[int, tuple[int, int]] = {}
    for each in counts:
        year = each.first_day.year - 2000
        if year not in found or each.report >= found[year][0]:
            found[year] = (each.report, basis.on_it(each.report, each.shares))
    return {year: shares for year, (_, shares) in found.items()}


def test_the_record_s_example_a_split_and_a_fault_of_scale() -> None:
    """Year 0 is 98 before a split of two for one; the newest report forgets its millions."""
    counts = [
        _counted(1, 0, 98 * _MILLION),
        _counted(1, 1, 100 * _MILLION),
        _counted(2, 1, 200 * _MILLION),
        _counted(2, 2, 202 * _MILLION),
        _counted(3, 2, 202),
        _counted(3, 3, 205),
    ]

    basis = basis_of(counts)

    assert basis.splits == (Split(2, Fraction(2)),)
    assert basis.off_scale == {3: 2}
    assert basis.unclear == ()
    assert _newest(counts, basis) == {
        0: 196 * _MILLION,
        1: 200 * _MILLION,
        2: 202 * _MILLION,
        3: 205 * _MILLION,
    }


def test_reports_that_state_a_period_again_a_little_off_stand_on_one_basis() -> None:
    """A count stated again within 2% is no split: nothing is multiplied."""
    counts = [_counted(1, 1, 100 * _MILLION), _counted(2, 1, 101 * _MILLION)]

    basis = basis_of(counts)

    assert basis.factors == {1: Fraction(1), 2: Fraction(1)}
    assert not basis.splits and not basis.off_scale and not basis.unclear


def test_a_ratio_of_two_printed_counts_is_taken_as_the_plain_ratio_it_is_near() -> None:
    """Counts are printed in millions with one decimal: 527.2 and 351.5 are three for two."""
    counts = [
        _counted(1, 1, 351_500_000),
        _counted(1, 2, 350_100_000),
        _counted(2, 1, 527_200_000),
        _counted(2, 2, 525_200_000),
    ]

    basis = basis_of(counts)

    assert basis.splits == (Split(2, Fraction(3, 2)),)
    assert basis.factor(1) == Fraction(3, 2)


def test_two_splits_follow_each_other() -> None:
    """A count from before two splits is multiplied by both."""
    counts = [
        _counted(1, 1, 10 * _MILLION),
        _counted(2, 1, 30 * _MILLION),
        _counted(2, 2, 31 * _MILLION),
        _counted(3, 2, 62 * _MILLION),
        _counted(3, 3, 63 * _MILLION),
    ]

    basis = basis_of(counts)

    assert [each.ratio for each in basis.splits] == [Fraction(3), Fraction(2)]
    assert basis.factors == {1: Fraction(6), 2: Fraction(2), 3: Fraction(1)}


def test_ratios_that_are_not_one_number_give_no_factor_and_are_told() -> None:
    """One year stated again as it was and another a third higher: not a split."""
    counts = [
        _counted(1, 1, 100 * _MILLION),
        _counted(1, 2, 100 * _MILLION),
        _counted(2, 1, 100 * _MILLION),
        _counted(2, 2, 130 * _MILLION),
    ]

    basis = basis_of(counts)

    assert basis.factors == {1: Fraction(1), 2: Fraction(1)}
    (unclear,) = basis.unclear
    assert (unclear.report, unclear.lowest, unclear.highest) == (2, Fraction(1), Fraction(13, 10))


@pytest.mark.parametrize(
    ("again", "split"),
    [
        # Two for one, and three for two: plain ratios.
        (200 * _MILLION, Fraction(2)),
        (150 * _MILLION, Fraction(3, 2)),
        # 4% more in the one period both reports state is no ratio of a split.
        (104 * _MILLION, None),
    ],
)
def test_one_period_stated_again_is_a_split_only_at_a_plain_ratio(
    again: int, split: Fraction | None
) -> None:
    """A single period stated again a few percent off is a correction, not a split."""
    counts = [_counted(1, 1, 100 * _MILLION), _counted(2, 1, again)]

    basis = basis_of(counts)

    assert [each.ratio for each in basis.splits] == ([] if split is None else [split])
    assert [each.report for each in basis.unclear] == ([2] if split is None else [])


def test_a_ratio_that_is_one_number_and_no_plain_one_is_a_split_where_two_periods_show_it() -> None:
    """A dividend of 3% in shares moves every period by the same 1.03."""
    counts = [
        _counted(1, 1, 100_000_000),
        _counted(1, 2, 200_000_000),
        _counted(2, 1, 103_000_000),
        _counted(2, 2, 206_000_000),
    ]

    assert basis_of(counts).splits == (Split(2, Fraction(103, 100)),)


def test_a_report_a_thousand_times_below_the_others_is_put_right() -> None:
    """Two reports in whole shares and one a thousand times below them."""
    counts = [
        _counted(1, 1, 100 * _MILLION),
        _counted(2, 1, 100_000),
        _counted(2, 2, 101_000),
        _counted(3, 2, 101 * _MILLION),
    ]

    basis = basis_of(counts)

    assert basis.off_scale == {2: 1}
    assert basis.factors == {1: Fraction(1), 2: Fraction(1000), 3: Fraction(1)}


def test_the_larger_count_is_right_however_many_reports_state_the_smaller() -> None:
    """A report that types the page's number without its millions states too little.

    Every report of McDonald's since 2024 does: in some years they will be
    most of its reports, and are still the ones off.
    """
    counts = [
        _counted(1, 1, 100 * _MILLION),
        _counted(2, 1, 100),
        _counted(2, 2, 101),
        _counted(3, 2, 101),
        _counted(3, 3, 102),
    ]

    basis = basis_of(counts)

    assert basis.off_scale == {2: 2, 3: 2}
    assert basis.factors == {1: Fraction(1), 2: Fraction(_MILLION), 3: Fraction(_MILLION)}


def test_a_split_and_a_fault_of_scale_in_one_report_are_told_apart() -> None:
    """Twice the shares, a million times off: the ratio holds both."""
    counts = [
        _counted(1, 1, 100 * _MILLION),
        _counted(1, 2, 101 * _MILLION),
        _counted(2, 1, 200),
        _counted(2, 2, 202),
        _counted(3, 2, 202 * _MILLION),
    ]

    basis = basis_of(counts)

    assert basis.splits == (Split(2, Fraction(2)),)
    assert basis.off_scale == {2: 2}
    assert basis.factors == {1: Fraction(2), 2: Fraction(_MILLION), 3: Fraction(1)}


def test_a_count_of_zero_or_below_says_nothing() -> None:
    """Such a count is another check's to refuse; the rule passes it over."""
    basis = basis_of([_counted(1, 1, 0), _counted(2, 1, -5), _counted(3, 1, 100)])

    assert basis.factors == {3: Fraction(1)}
    assert basis.factor(1) == 1 and basis.on_it(1, 7) == 7


def test_no_count_gives_no_factor() -> None:
    """A company whose reports state nothing."""
    assert basis_of([]) == Basis()


# What a made-up company's shares really were in each of some years, and the
# year from whose report on every count is stated in more shares.
_shares = st.lists(st.integers(min_value=5_000_000, max_value=10**10), min_size=3, max_size=8)
_ratio = st.sampled_from(
    [Fraction(2), Fraction(3), Fraction(3, 2), Fraction(4), Fraction(10), Fraction(20)]
)


def _reports(shares: list[int], split_in: int, ratio: Fraction) -> list[Counted]:
    """State each year in its own report and in the two after it, as yearly reports do."""
    counts: list[Counted] = []
    for report in range(len(shares)):
        by = ratio if report >= split_in else Fraction(1)
        for year in range(max(0, report - 2), report + 1):
            counts.append(_counted(report, year, round(shares[year] * by)))
    return counts


@given(shares=_shares, ratio=_ratio, data=st.data())
def test_a_split_leaves_the_growth_of_the_shares_as_it_was(
    shares: list[int], ratio: Fraction, data: st.DataObject
) -> None:
    """Whenever the split is, every year on the one basis is the year's shares times the ratio.

    So the growth between any two years is that of the shares, with or
    without the split.
    """
    split_in = data.draw(st.integers(min_value=1, max_value=len(shares) - 1))
    counts = _reports(shares, split_in, ratio)

    on_one_basis = _newest(counts, basis_of(counts))

    for year, true in enumerate(shares):
        # A count is a whole share: a ratio of three for two rounds one away.
        assert abs(on_one_basis[year] - true * ratio) <= 1


@given(shares=_shares, ratio=_ratio, data=st.data())
def test_counts_on_one_basis_need_no_factor(
    shares: list[int], ratio: Fraction, data: st.DataObject
) -> None:
    """Applying the rule to what it gave changes nothing."""
    split_in = data.draw(st.integers(min_value=1, max_value=len(shares) - 1))
    counts = _reports(shares, split_in, ratio)
    basis = basis_of(counts)
    moved = [
        Counted(each.report, each.first_day, each.last_day, basis.on_it(each.report, each.shares))
        for each in counts
    ]

    again = basis_of(moved)

    assert set(again.factors.values()) == {Fraction(1)}
    assert not again.splits and not again.off_scale and not again.unclear


@given(shares=_shares, data=st.data())
def test_a_fault_of_scale_in_one_report_changes_no_count(
    shares: list[int], data: st.DataObject
) -> None:
    """One report a thousand times off gives the counts it would have given right."""
    faulty = data.draw(st.integers(min_value=1, max_value=len(shares) - 1))
    right = _reports(shares, len(shares), Fraction(1))
    # Whole thousands, so that a count a thousand times below is a whole share.
    right = [
        Counted(each.report, each.first_day, each.last_day, each.shares // 1000 * 1000)
        for each in right
    ]
    off = [
        Counted(each.report, each.first_day, each.last_day, each.shares // 1000)
        if each.report == faulty
        else each
        for each in right
    ]

    assert _newest(off, basis_of(off)) == _newest(right, basis_of(right))
