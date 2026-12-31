"""Tests for interest expense, what a company is charged on what it borrowed (ADR 0161).

Its description (``pyvalue.poc2.interest_expense``), its opening, its doubts
(``pyvalue.poc2.interest_expense_doubts``), and a conversation on it with a
scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.interest_expense import (
    INTEREST_EXPENSE,
    joins_something_else,
    named_as_the_figure,
    states_an_expense,
    states_income_less_expense,
)
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer, DayRead, NotStated
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure
from pyvalue.sources.sec import StatementKind

EXPENSE: str = "us-gaap:InterestExpense"
# A tag that means interest income less interest expense: an expense stands
# below zero under it.
NET: str = "us-gaap:InterestIncomeExpenseNet"
INCOME: str = "us-gaap:InvestmentIncomeInterest"
# Caterpillar's form: the interest of the lending arm, among the costs.
ARM: str = "own:InterestExpenseOfTheLendingArm"
# HP's form: one line for interest and everything else below the operating
# profit.
JOINED: str = "us-gaap:NonoperatingIncomeExpense"
# CoStar Group's early form: interest with other expenses, called an expense.
WITH_OTHER: str = "own:InterestAndOtherExpense"
# What a note states.
IN_A_NOTE: str = "us-gaap:InterestExpenseDebt"
CAPITALIZED: str = "us-gaap:InterestCostsCapitalized"
OPERATING: str = "us-gaap:OperatingIncomeLoss"
PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
PROFIT: str = "us-gaap:ProfitLoss"
DEBT: str = "us-gaap:LongTermDebtNoncurrent"
CASH_HELD: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
# The parts a statement prints its interest by, where it prints no whole.
_BY_BUSINESS: str = "srt:ProductOrServiceAxis=own:"
OF_THE_ARM: str = f"{_BY_BUSINESS}LendingArmMember"
OF_THE_REST: str = f"{_BY_BUSINESS}AllOtherMember"

type MakeEarner = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    EXPENSE: "Interest expense",
    NET: "Interest expense, net",
    INCOME: "Interest income",
    ARM: "Interest expense of the lending arm",
    JOINED: "Interest and other, net",
    WITH_OTHER: "Interest and other expense",
    IN_A_NOTE: "Interest Expense, Debt",
    CAPITALIZED: "Interest Costs Capitalized",
    OPERATING: "Operating income",
    PRETAX: "Income before income taxes",
    TAX: "Provision for income taxes",
    PROFIT: "Net income",
    DEBT: "Long-term debt",
    CASH_HELD: "Cash and cash equivalents",
}
# The statement's own sums: the tax is taken off the income before tax, and
# that income is the operating profit less the interest expense, plus the
# interest income and whatever a net line states. The lending arm's
# interest is a cost above the operating profit.
_SUMS: dict[str, tuple[str, ...]] = {
    PROFIT: (PRETAX, f"-{TAX}"),
    PRETAX: (OPERATING, f"-{EXPENSE}", f"-{WITH_OTHER}", INCOME, NET, JOINED),
    OPERATING: (f"-{ARM}",),
}
# What every made-up statement prints beside its interest.
_PROFITS: dict[str, tuple[int, ...]] = {
    OPERATING: (100,) * 4,
    PRETAX: (90,) * 4,
    TAX: (20,) * 4,
    PROFIT: (70,) * 4,
}
_MILLION: int = 1_000_000
_FIGURE = INTEREST_EXPENSE.figure
# The doubt about the two lines of a lending arm's form added up, and a
# reason that answers it.
_TWO: str = f"two:{ARM}+{EXPENSE}"
_TWO_PARTS: dict[str, str] = {_TWO: "the lending arm's interest and the rest's"}

# What the words sent to the model, and the forms of its tools, hash to.
_SYSTEM_HASH: str = "5cd3c1c457489c605e48112894338c77eb1e18e29cdf3acbdd94c8ca6610b9b8"
_TOOLS_HASH: str = "a183119f34fc056bd79ff77a15a7c00a61fc4714540428789cc23d5cb41edb5a"


def _row(
    *tags: str,
    weight: int = 1,
    part: str | None = None,
    kind: RowKind = RowKind.READ_ANY,
    since: date | None = None,
    until: date | None = None,
) -> AgentRow:
    terms = tuple(Term(tag, weight, part) for tag in tags)
    return AgentRow(_FIGURE, kind, terms, since=since, until=until)


def _none(since: date | None = None, until: date | None = None) -> AgentRow:
    return AgentRow(_FIGURE, RowKind.NOT_PRINTED, (), since=since, until=until)


def _judge(
    filings: CompanyFilings,
    *rows: AgentRow,
    reasons: Mapping[str, str] | None = None,
    not_stated: Sequence[date] = (),
) -> Judgement:
    desk = desk_of(filings, (INTEREST_EXPENSE,))
    gaps = tuple(NotStated(day, "no report states it") for day in not_stated)
    return desk.judge(Answer(INTEREST_EXPENSE, rows, not_stated=gaps), reasons or {}, Pages())


def _millions(each: DayRead) -> int | None:
    return None if each.value is None else each.value // _MILLION


def _quarters(judgement: Judgement) -> list[int | None]:
    """The quarters' amounts, in millions."""
    assert judgement.periods is not None
    return [_millions(each) for each in judgement.periods.quarters]


def _years(judgement: Judgement) -> list[int | None]:
    """The fiscal years' amounts, in millions."""
    assert judgement.periods is not None
    return [_millions(each) for each in judgement.periods.years]


def _asked(judgement: Judgement) -> dict[str, str]:
    """The doubts that ask for a reason, by their key."""
    return {doubt.key: doubt.words for doubt in judgement.doubts}


def _days_of(year: int) -> list[date]:
    """The four quarter ends of a calendar year."""
    return [date(year, 3, 31), date(year, 6, 30), date(year, 9, 30), date(year, 12, 31)]


def _opening(filings: CompanyFilings) -> str:
    """The tables of the opening words, without the list of every tag."""
    desk = desk_of(filings, (INTEREST_EXPENSE,))
    flows = desk.flows_of(INTEREST_EXPENSE)
    opening = period_opening(
        INTEREST_EXPENSE, desk.filings, flows.lines, flows.calendar, desk.tags, 12
    )
    return opening.partition(TAGS_HEAD)[0]


def _company(
    poc2_earner: MakeEarner,
    lines: Mapping[str, Sequence[int | None]],
    *,
    notes: Mapping[str, Sequence[int | None]] | None = None,
    parts: Mapping[str, Mapping[str, Sequence[int | None]]] | None = None,
    owed: int | None = 400,
) -> CompanyFilings:
    """A company whose income statement of 2025 prints some lines of interest, each by quarter.

    Its operating profit is 100 a quarter. Its balance sheets show a
    long-term debt of ``owed`` on every quarter end; with None they show
    cash alone.
    """
    sheet = {CASH_HELD: (50,) * 4} if owed is None else {DEBT: (owed,) * 4}
    return poc2_earner(
        {2025: {**_PROFITS, **lines}},
        notes={2025: notes or {}},
        parts={2025: parts or {}},
        labels=_LABELS,
        sums=_SUMS,
        sheets={2025: sheet},
    )


@pytest.fixture
def one_line(poc2_earner: MakeEarner) -> CompanyFilings:
    """10 a quarter of interest expense on one line, and 3 of interest income on another."""
    return _company(poc2_earner, {EXPENSE: (10,) * 4, INCOME: (3,) * 4})


@pytest.fixture
def a_net_line(poc2_earner: MakeEarner) -> CompanyFilings:
    """Kroger's form: "Interest expense, net", stated as 10 below zero a quarter."""
    return _company(poc2_earner, {NET: (-10,) * 4})


@pytest.fixture
def a_lending_arm(poc2_earner: MakeEarner) -> CompanyFilings:
    """Caterpillar's form: 8 a quarter of the arm's interest among the costs, 7 of the rest."""
    return _company(poc2_earner, {ARM: (8,) * 4, EXPENSE: (7,) * 4})


@pytest.fixture
def in_a_note(poc2_earner: MakeEarner) -> CompanyFilings:
    """HP's form: "Interest and other, net" on the statement, and 15 a quarter in a note."""
    return _company(poc2_earner, {JOINED: (-12,) * 4}, notes={IN_A_NOTE: (15,) * 4})


@pytest.fixture
def no_debt(poc2_earner: MakeEarner) -> CompanyFilings:
    """Monster Beverage's form: no interest line, and no borrowing on the balance sheet."""
    return _company(poc2_earner, {JOINED: (4,) * 4}, owed=None)


@pytest.fixture
def owes_and_prints_none(poc2_earner: MakeEarner) -> CompanyFilings:
    """Apple's form: a debt of 400, and no interest expense on a statement or in a note."""
    return _company(poc2_earner, {JOINED: (4,) * 4})


def test_the_words_on_interest_expense_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(INTEREST_EXPENSE)
        ],
        sort_keys=True,
    )

    assert INTEREST_EXPENSE.version == "1"
    assert hashlib.sha256(INTEREST_EXPENSE.system.encode()).hexdigest() == _SYSTEM_HASH
    assert hashlib.sha256(told.encode()).hexdigest() == _TOOLS_HASH


def test_it_is_a_figure_a_run_can_ask_for_on_twenty_three_companies() -> None:
    """Those gate 8 is worked out on, and one that owes and prints no interest (ADR 0161)."""
    picked = picked_for(["interest_expense"])

    assert FIGURES["interest_expense"] is INTEREST_EXPENSE
    assert picked[:17] == picked_for(["operating_income"])
    assert [company.name for company in picked[17:]] == ["Apple"]
    assert len(set(picked + DRAWN)) == 23


def test_it_is_a_figure_of_a_period_on_the_income_statement_that_cannot_be_below_zero() -> None:
    """A charge is never less than none (ADR 0052, ADR 0152)."""
    assert INTEREST_EXPENSE.of_a_period
    assert INTEREST_EXPENSE.place.statement is StatementKind.INCOME
    assert INTEREST_EXPENSE.never_below_zero


@pytest.mark.parametrize(
    ("name", "tag", "is_one"),
    [
        ("interest expense", EXPENSE, True),
        ("interest and debt expense", "us-gaap:InterestExpenseDebt", True),
        ("interest expense, net of capitalized interest", EXPENSE, True),
        ("interest expense on company debt excluding ford credit", EXPENSE, True),
        ("interest expense of financial products", "us-gaap:FinancingInterestExpense", True),
        ("interest and other borrowing expenses", "pcar:InterestAndOtherBorrowingExpense", True),
        # A net line that is called an expense, under a tag that means income
        # less expense: Kroger's, Airbnb's.
        ("net interest expense", "us-gaap:InterestIncomeExpenseNonoperatingNet", True),
        ("interest expense", "us-gaap:InterestIncomeExpenseNonoperatingNet", True),
        ("interest expense, net", NET, True),
        # What stands in brackets is not what the line is.
        ("interest (income) expense, net", NET, True),
        # A utility's word for it.
        ("interest charges", "own:InterestCharges", True),
        # A plain name the page does not use, under a standard tag of the figure.
        ("financing costs", EXPENSE, True),
        # Joined with something else, and still called an expense.
        ("interest and other expense", EXPENSE, True),
        (
            "ford credit interest, operating, and other expenses",
            "us-gaap:FinancialServicesCosts",
            True,
        ),
        # A line called an income, whatever its tag: CoStar Group's.
        ("interest income (expense), net", "us-gaap:InterestIncomeExpenseNonoperatingNet", False),
        ("interest (expense) income", "csgp:InterestAndOtherIncomeNet", False),
        ("interest income", INCOME, False),
        ("interest and other income, net", "us-gaap:OtherNonoperatingIncomeExpense", False),
        ("interest and other, net", JOINED, False),
        ("other income (expense), net", JOINED, False),
        # Interest that is revenue.
        ("interest on funds held for clients", "adp:InterestOnFundsHeldClients", False),
        # Interest put into the cost of an asset, and what was paid in cash.
        ("interest costs capitalized", CAPITALIZED, False),
        ("interest costs incurred", "us-gaap:InterestCostsIncurred", False),
        ("interest paid", "us-gaap:InterestPaidNet", False),
        (
            "real estate inventory, capitalized interest costs, cost of sales",
            "us-gaap:RealEstateInventoryCapitalizedInterestCostsCostOfSales1",
            False,
        ),
        # Interest that is not on borrowings.
        ("finance lease, interest expense", "us-gaap:FinanceLeaseInterestExpense", False),
        (
            "income tax penalties and interest expense reversal",
            "csgp:IncomeTaxPenaltiesandInterestExpenseReversal",
            False,
        ),
        (
            "interest costs included in interest expense",
            "us-gaap:OtherComprehensiveIncomeLossReclassificationAdjustmentFromAOCIOnDerivatives",
            False,
        ),
        (
            "net income attributable to noncontrolling interests",
            "us-gaap:NetIncomeLossAttributableToNoncontrollingInterest",
            False,
        ),
        ("operating income", OPERATING, False),
    ],
)
def test_a_name_tells_the_interest_expense(name: str, tag: str, is_one: bool) -> None:
    """An interest and an expense, or a standard tag of it; never a line called an income."""
    assert named_as_the_figure(name, tag.lower()) is is_one


@pytest.mark.parametrize(
    ("name", "joined"),
    [
        ("interest expense", False),
        ("interest expense, net", False),
        ("net interest expense", False),
        ("interest and debt expense", False),
        ("interest expense, net of capitalized interest", False),
        # Still a cost of borrowing.
        ("interest and other borrowing expenses", False),
        ("interest expense and other financing costs", False),
        # What a net line is net of.
        ("interest expense, net of interest income", False),
        # A standard label that says where the expense is counted.
        ("interest expense, other", False),
        ("interest expense, operating and nonoperating", False),
        ("interest and other expense", True),
        ("interest expense and other income, net", True),
        ("interest and other (income) expenses, net", True),
        ("ford credit interest, operating, and other expenses", True),
        ("loss on extinguishment of debt and interest expense", True),
    ],
)
def test_a_name_tells_what_a_line_joins_with_the_interest(name: str, joined: bool) -> None:
    """A line named so holds more than the figure, and is read only on purpose."""
    assert joins_something_else(name) is joined


def test_a_standard_tag_says_which_sign_makes_an_expense() -> None:
    """An expense tag states it above zero; a tag of income less expense, below."""
    assert states_an_expense(EXPENSE) and states_an_expense("us-gaap:InterestExpenseNonoperating")
    assert states_income_less_expense(NET)
    assert states_income_less_expense("us-gaap:InterestIncomeExpenseNonoperatingNet")
    assert not states_an_expense(NET) and not states_income_less_expense(EXPENSE)
    # A company's own tag says nothing by its name.
    assert not states_an_expense(ARM) and not states_income_less_expense(ARM)


def test_the_opening_shows_the_interest_expense_and_what_is_not_it_apart(
    poc2_earner: MakeEarner,
) -> None:
    """The expense in the first table; the income, the joined line and a note's in the second."""
    filings = _company(
        poc2_earner,
        {EXPENSE: (10,) * 4, INCOME: (3,) * 4, JOINED: (-2,) * 4},
        notes={IN_A_NOTE: (9,) * 4, CAPITALIZED: (1,) * 4},
    )

    first, _, more = _opening(filings).partition(
        "MORE LINES THAT CAN BE INTEREST EXPENSE OR A PART OF IT"
    )

    assert "THE LINES OF THE INCOME STATEMENTS THAT CAN BE INTEREST EXPENSE" in first
    assert f"| {EXPENSE} | income statement | 10 | 10 | 10 | 10" in first
    assert INCOME not in first and JOINED not in first and IN_A_NOTE not in first
    assert "which are not the figure and which you never name" in more
    assert f"| {INCOME} | income statement | 3 | 3 | 3 | 3" in more
    assert f"| {JOINED} | income statement | -2 | -2 | -2 | -2" in more
    assert f"| {IN_A_NOTE} | note only | 9 | 9 | 9 | 9" in more
    assert CAPITALIZED not in first and CAPITALIZED not in more
    assert OPERATING not in first and OPERATING not in more


def test_the_one_line_is_kept_and_the_income_is_not_taken_off(one_line: CompanyFilings) -> None:
    """The expense alone: 10 a quarter, and not 7."""
    judgement = _judge(one_line, _row(EXPENSE))

    assert judgement.kept and not judgement.doubts
    assert _quarters(judgement) == [10, 10, 10, 10] and _years(judgement) == [40]


def test_interest_income_named_with_a_minus_is_refused(one_line: CompanyFilings) -> None:
    """A figure net of the income is not the figure (ADR 0161, decision 6)."""
    net = AgentRow(_FIGURE, RowKind.READ_ANY, (Term(EXPENSE, 1, None), Term(INCOME, -1, None)))

    judgement = _judge(one_line, net)

    assert not judgement.kept
    assert any(f"names Interest income ({INCOME})" in refusal for refusal in judgement.refusals)


def test_a_net_line_called_an_expense_is_the_figure_with_a_minus(
    a_net_line: CompanyFilings,
) -> None:
    """The tag states an expense below zero, so the line is taken with a minus."""
    judgement = _judge(a_net_line, _row(NET, weight=-1))

    # Below zero is what such a tag should state: nothing is asked.
    assert judgement.kept and not judgement.doubts
    assert _years(judgement) == [40]


def test_a_net_line_named_with_a_plus_is_refused_by_the_reports_sum(
    a_net_line: CompanyFilings,
) -> None:
    """The report adds the line to its income before tax: an expense is below zero there."""
    judgement = _judge(a_net_line, _row(NET))

    assert not judgement.kept
    assert any(
        f"adds to its income before tax what it states under {NET}" in refusal
        and "has to be '-'" in refusal
        for refusal in judgement.refusals
    )


def test_an_expense_named_with_a_minus_is_refused_by_the_reports_sum(
    one_line: CompanyFilings,
) -> None:
    """The report takes the line away from its income before tax: it is added here."""
    judgement = _judge(one_line, _row(EXPENSE, weight=-1))

    assert not judgement.kept
    assert any(
        f"takes away from its income before tax what it states under {EXPENSE}" in refusal
        for refusal in judgement.refusals
    )


def test_a_notes_line_is_given_its_sign_by_its_tag(poc2_earner: MakeEarner) -> None:
    """No sum of a report holds a line of a note: a standard tag's name says the sign."""
    filings = _company(poc2_earner, {JOINED: (-12,) * 4}, notes={NET: (-15,) * 4})

    turned = _judge(filings, _row(NET))
    right = _judge(filings, _row(NET, weight=-1), reasons={f"outside:{NET}": "the only line"})

    assert any("has to be '-'" in refusal for refusal in turned.refusals)
    assert right.kept and _years(right) == [60]


def test_a_period_whose_net_line_is_an_income_is_refused(poc2_earner: MakeEarner) -> None:
    """Below zero as an expense: such a period has no interest expense on that line."""
    filings = _company(poc2_earner, {NET: (-10, -10, 4, -10)})

    judgement = _judge(filings, _row(NET, weight=-1))

    assert not judgement.kept
    assert any("cannot be below zero" in refusal for refusal in judgement.refusals)


def test_a_lending_arms_interest_left_out_is_asked_about(a_lending_arm: CompanyFilings) -> None:
    """The statement prints a second line of interest expense, among its costs."""
    judgement = _judge(a_lending_arm, _row(EXPENSE))

    assert not judgement.kept
    assert (
        f"prints Interest expense of the lending arm ({ARM})" in _asked(judgement)[f"beside:{ARM}"]
    )
    assert _years(judgement) == [28]


def test_both_lines_of_that_form_are_kept(a_lending_arm: CompanyFilings) -> None:
    """A lending arm's interest is the company's: 8 and 7 a quarter (decision 2).

    Two lines one report states are added only on the agent's word that
    they are two parts of the interest, and not one amount twice.
    """
    asked = _judge(a_lending_arm, _row(ARM, EXPENSE))
    kept = _judge(a_lending_arm, _row(ARM, EXPENSE), reasons=_TWO_PARTS)

    assert set(_asked(asked)) == {_TWO} and not asked.refusals
    assert "8 million" in _asked(asked)[_TWO] and "7 million" in _asked(asked)[_TWO]
    assert kept.kept
    assert _quarters(kept) == [15, 15, 15, 15] and _years(kept) == [60]


def test_a_second_line_is_kept_out_with_a_reason(a_lending_arm: CompanyFilings) -> None:
    """The doubt asks; the agent may say why the line is no part of the figure."""
    judgement = _judge(a_lending_arm, _row(EXPENSE), reasons={f"beside:{ARM}": "not on borrowings"})

    assert judgement.kept


def test_a_part_left_out_of_a_line_printed_by_parts_is_asked_about(
    poc2_earner: MakeEarner,
) -> None:
    """Caterpillar's later form: one tag, stated for the arm and for the rest, and no whole."""
    filings = _company(
        poc2_earner, {}, parts={EXPENSE: {OF_THE_ARM: (8,) * 4, OF_THE_REST: (7,) * 4}}
    )

    one = _judge(filings, _row(EXPENSE, part=OF_THE_REST))
    both = _judge(
        filings,
        AgentRow(
            _FIGURE,
            RowKind.READ_ANY,
            (Term(EXPENSE, 1, OF_THE_ARM), Term(EXPENSE, 1, OF_THE_REST)),
        ),
    )

    assert f"beside:{EXPENSE}[{OF_THE_ARM}]" in _asked(one)
    assert both.kept and _years(both) == [60]


def test_a_total_of_the_lines_read_is_no_second_line(poc2_earner: MakeEarner) -> None:
    """A line the report's own sum adds the read lines into is not asked about."""
    total = "own:TotalInterestExpense"
    filings = poc2_earner(
        {2025: {**_PROFITS, EXPENSE: (7,) * 4, ARM: (8,) * 4, total: (15,) * 4}},
        labels={**_LABELS, total: "Total interest expense"},
        sums={**_SUMS, total: (EXPENSE, ARM)},
        sheets={2025: {DEBT: (400,) * 4}},
    )

    parts = _judge(filings, _row(ARM, EXPENSE), reasons=_TWO_PARTS)
    whole = _judge(filings, _row(total))

    assert parts.kept and whole.kept
    assert _years(parts) == _years(whole) == [60]


def test_a_line_one_report_prints_and_a_later_one_keeps_in_a_note_is_the_statements_line(
    poc2_earner: MakeEarner,
) -> None:
    """Where a line stands is told over all the reports, not by the one a period is read from.

    Insulet's and Ford's form: the reports of one year print the line on
    the income statement, and those of the next state it in a note alone.
    The period is still read from the statement's line.
    """
    filings = poc2_earner(
        {2024: {**_PROFITS, EXPENSE: (10,) * 4}, 2025: {**_PROFITS, JOINED: (-12,) * 4}},
        notes={2025: {EXPENSE: (11,) * 4}},
        labels=_LABELS,
        sums=_SUMS,
        sheets={2024: {DEBT: (400,) * 4}, 2025: {DEBT: (400,) * 4}},
    )

    judgement = _judge(filings, _row(EXPENSE))

    assert judgement.kept and not judgement.doubts
    assert _years(judgement) == [40, 44]


def test_a_line_the_answer_names_is_no_second_line_where_another_is_read(
    poc2_earner: MakeEarner,
) -> None:
    """S&P Global's form: the line changed its tag, and the answer names both spellings."""
    newer = "us-gaap:InterestExpenseNonoperating"
    filings = poc2_earner(
        {2024: {**_PROFITS, EXPENSE: (10,) * 4}, 2025: {**_PROFITS, newer: (12,) * 4}},
        labels={**_LABELS, newer: "Interest expense"},
        sums={**_SUMS, PRETAX: (OPERATING, f"-{EXPENSE}", f"-{newer}")},
        sheets={2024: {DEBT: (400,) * 4}, 2025: {DEBT: (400,) * 4}},
    )

    both = _judge(filings, _row(EXPENSE, newer))
    one = _judge(filings, _row(EXPENSE, until=date(2024, 12, 31)), not_stated=_days_of(2025))

    assert both.kept and not both.doubts and _years(both) == [40, 48]
    # Left out for 2025, the newer spelling is a line of the statement the
    # answer does not read: nothing is read there, so nothing stands beside it.
    assert _years(one) == [40, None]


def test_a_hedge_moved_into_the_interest_expense_is_no_line_of_it(
    poc2_earner: MakeEarner,
) -> None:
    """Caterpillar's and PACCAR's form: stated by part, under the interest expense's own tag."""
    hedge = (
        "us-gaap:DerivativeInstrumentRiskAxis=us-gaap:InterestRateContractMember|"
        "us-gaap:ReclassificationOutOfAccumulatedOtherComprehensiveIncomeAxis="
        "us-gaap:ReclassificationOutOfAccumulatedOtherComprehensiveIncomeMember"
    )
    filings = _company(
        poc2_earner,
        {},
        parts={EXPENSE: {OF_THE_ARM: (8,) * 4, OF_THE_REST: (7,) * 4, hedge: (1,) * 4}},
    )
    both = AgentRow(
        _FIGURE, RowKind.READ_ANY, (Term(EXPENSE, 1, OF_THE_ARM), Term(EXPENSE, 1, OF_THE_REST))
    )

    judgement = _judge(filings, both)

    assert judgement.kept and not judgement.doubts
    assert "ReclassificationOutOf" not in _opening(filings)


def test_a_notes_line_serves_where_the_statement_prints_no_interest_expense(
    in_a_note: CompanyFilings,
) -> None:
    """The joined line is never the figure; the note's line is, asked about as any note's is."""
    asked = _judge(in_a_note, _row(IN_A_NOTE))
    kept = _judge(
        in_a_note, _row(IN_A_NOTE), reasons={f"outside:{IN_A_NOTE}": "no line on the statement"}
    )

    assert set(_asked(asked)) == {f"outside:{IN_A_NOTE}"} and not asked.refusals
    assert kept.kept and _years(kept) == [60]


def test_the_line_of_other_income_and_expenses_is_never_the_figure(
    in_a_note: CompanyFilings,
) -> None:
    """The non-operating line is a figure of its own (ADR 0076), with either sign."""
    for weight in (1, -1):
        judgement = _judge(in_a_note, _row(JOINED, weight=weight))

        assert not judgement.kept
        assert any(
            f"names Interest and other, net ({JOINED})" in each for each in judgement.refusals
        )


def test_a_line_joined_with_other_expenses_is_read_whole_only_with_a_reason(
    poc2_earner: MakeEarner,
) -> None:
    """CoStar Group's early form: "Interest and other expense" is all the statement prints."""
    filings = _company(poc2_earner, {WITH_OTHER: (6,) * 4})

    asked = _judge(filings, _row(WITH_OTHER))
    kept = _judge(filings, _row(WITH_OTHER), reasons={f"other:{WITH_OTHER}": "the one line"})

    assert "joins interest with something else" in _asked(asked)[f"other:{WITH_OTHER}"]
    assert kept.kept and _years(kept) == [24]


def test_a_line_not_named_as_an_interest_expense_is_asked_about(
    poc2_earner: MakeEarner,
) -> None:
    """A name the test does not know may still be the figure: the agent says why."""
    costs = "own:BorrowingCosts"
    filings = poc2_earner(
        {2025: {**_PROFITS, costs: (5,) * 4}},
        labels={**_LABELS, costs: "Borrowing costs"},
        sums={**_SUMS, PRETAX: (OPERATING, f"-{costs}")},
        sheets={2025: {DEBT: (400,) * 4}},
    )

    judgement = _judge(filings, _row(costs))

    assert "is not that of an interest expense" in _asked(judgement)[f"other:{costs}"]
    assert _years(judgement) == [20]


def test_a_notes_line_in_place_of_the_statements_is_refused(poc2_earner: MakeEarner) -> None:
    """The statement prints the expense: a note's line is not read in its place (ADR 0107)."""
    filings = _company(poc2_earner, {EXPENSE: (10,) * 4}, notes={IN_A_NOTE: (8,) * 4})

    judgement = _judge(filings, _row(IN_A_NOTE))

    assert not judgement.kept
    assert any(
        f"reads {IN_A_NOTE}, which stands on no income statement" in refusal
        and f"prints Interest expense ({EXPENSE})" in refusal
        for refusal in judgement.refusals
    )


def test_a_notes_line_beside_the_statements_is_asked_about_and_not_refused(
    poc2_earner: MakeEarner,
) -> None:
    """Ford's form: the arm's interest is stated apart in a note alone."""
    arm_in_a_note = "own:InterestExpenseOfTheArmInANote"
    filings = poc2_earner(
        {2025: {**_PROFITS, EXPENSE: (7,) * 4}},
        notes={2025: {arm_in_a_note: (30,) * 4}},
        labels={**_LABELS, arm_in_a_note: "Interest expense of the lending arm"},
        sums=_SUMS,
        sheets={2025: {DEBT: (400,) * 4}},
    )

    judgement = _judge(filings, _row(EXPENSE, arm_in_a_note))

    assert not judgement.refusals
    assert set(_asked(judgement)) == {
        f"outside:{arm_in_a_note}",
        f"two:{arm_in_a_note}+{EXPENSE}",
    }
    assert _years(judgement) == [148]


def test_a_period_whose_statement_line_is_an_income_may_be_read_from_a_note(
    poc2_earner: MakeEarner,
) -> None:
    """CoStar Group's form: the net line is an income, so the statement prints no expense."""
    filings = _company(poc2_earner, {NET: (5,) * 4}, notes={IN_A_NOTE: (2,) * 4})

    judgement = _judge(
        filings, _row(IN_A_NOTE), reasons={f"outside:{IN_A_NOTE}": "the net line is an income"}
    )

    assert judgement.kept and _years(judgement) == [8]


def test_none_is_asked_about_where_nothing_is_owed(no_debt: CompanyFilings) -> None:
    """A company without borrowings has none, which is zero: the agent says where that shows."""
    asked = _judge(no_debt, _none())
    kept = _judge(no_debt, _none(), reasons={"zero": "the balance sheets show no debt"})

    assert set(_asked(asked)) == {"zero"} and not asked.refusals
    assert kept.kept and _years(kept) == [0] and _quarters(kept) == [0, 0, 0, 0]


def test_none_is_refused_where_a_report_states_an_interest_expense(
    one_line: CompanyFilings, in_a_note: CompanyFilings
) -> None:
    """On the income statement or in a note: the line is the answer."""
    for filings, line in ((one_line, EXPENSE), (in_a_note, IN_A_NOTE)):
        judgement = _judge(filings, _none(), reasons={"zero": "no debt"})

        assert not judgement.kept
        assert any(
            "says 'none'" in refusal and f"({line})" in refusal for refusal in judgement.refusals
        )


def test_none_is_refused_where_a_balance_sheet_shows_borrowed_money(
    owes_and_prints_none: CompanyFilings,
) -> None:
    """A zero passes the gate: a company that owes and prints no interest has no amount."""
    judgement = _judge(owes_and_prints_none, _none(), reasons={"zero": "no interest line"})

    assert not judgement.kept
    assert any(
        f"or later: Long-term debt ({DEBT})" in refusal and "'not_stated'" in refusal
        for refusal in judgement.refusals
    )


def test_none_is_refused_for_a_loan_taken_and_paid_back_inside_a_year(
    poc2_earner: MakeEarner,
) -> None:
    """Monster Beverage's form: no debt at either year end, and a loan between them.

    The balance sheet a period opens on counts too: the quarter after the
    loan is still charged interest until it is paid back.
    """
    filings = poc2_earner(
        {2024: {**_PROFITS, JOINED: (4,) * 4}, 2025: {**_PROFITS, JOINED: (4,) * 4}},
        labels=_LABELS,
        sums=_SUMS,
        sheets={
            2024: {CASH_HELD: (50,) * 4},
            2025: {CASH_HELD: (50,) * 4, DEBT: (300, None, None, None)},
        },
    )

    judgement = _judge(filings, _none(), reasons={"zero": "no debt at the year ends"})

    assert not judgement.kept
    owed = next(each for each in judgement.refusals if "shows borrowed money" in each)
    # The year 2025, its first quarter, and the second, which opens on the loan.
    assert "2025-03-31, 2025-06-30, 2025-12-31" in owed
    assert "2024" not in owed and "2025-09-30" not in owed


def test_a_company_that_owes_and_prints_no_interest_has_no_amount(
    owes_and_prints_none: CompanyFilings,
) -> None:
    """Apple's form: every period is 'not_stated', and none is zero."""
    days = [date(2025, 3, 31), date(2025, 6, 30), date(2025, 9, 30), date(2025, 12, 31)]

    judgement = _judge(owes_and_prints_none, not_stated=days)

    assert judgement.kept
    assert _years(judgement) == [None] and _quarters(judgement) == [None] * 4


def test_the_figure_may_stop_being_printed(poc2_earner: MakeEarner) -> None:
    """Apple's form over two years: a note's line in 2024, and nothing since."""
    filings = poc2_earner(
        {2024: {**_PROFITS, JOINED: (4,) * 4}, 2025: {**_PROFITS, JOINED: (4,) * 4}},
        notes={2024: {IN_A_NOTE: (9,) * 4}},
        labels=_LABELS,
        sums=_SUMS,
        sheets={2024: {DEBT: (400,) * 4}, 2025: {DEBT: (400,) * 4}},
    )
    days = [date(2025, 3, 31), date(2025, 6, 30), date(2025, 9, 30), date(2025, 12, 31)]

    judgement = _judge(
        filings,
        _row(IN_A_NOTE, until=date(2024, 12, 31)),
        reasons={f"outside:{IN_A_NOTE}": "no line on the statement"},
        not_stated=days,
    )

    assert judgement.kept and _years(judgement) == [36, None]


def test_interest_put_into_an_asset_is_not_asked_about(poc2_earner: MakeEarner) -> None:
    """A note's capitalised interest stands beside the expense, and is no part of it."""
    filings = _company(poc2_earner, {EXPENSE: (10,) * 4}, notes={CAPITALIZED: (2,) * 4})

    judgement = _judge(filings, _row(EXPENSE))

    assert judgement.kept and not judgement.doubts


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    expense=st.integers(min_value=1, max_value=500),
    arm=st.integers(min_value=0, max_value=500),
    income=st.integers(min_value=1, max_value=500),
)
def test_the_expense_is_never_net_of_the_income_and_never_below_zero(
    poc2_earner: MakeEarner, expense: int, arm: int, income: int
) -> None:
    """Whatever the amounts: both lines of interest expense, and the income not taken off.

    The first line alone is kept only where the statement prints no second
    one, an answer that takes the income off never, and no answer gives the
    figure below zero.
    """
    # Two lines of one report with one amount are taken for one line under
    # two tags (``same``), whatever the figure: no two real lines are so.
    assume(len({expense, arm, income}) == 3)
    filings = _company(
        poc2_earner, {EXPENSE: (expense,) * 4, ARM: (arm,) * 4, INCOME: (income,) * 4}
    )
    less_income = AgentRow(
        _FIGURE,
        RowKind.READ_ANY,
        (Term(EXPENSE, 1, None), Term(ARM, 1, None), Term(INCOME, -1, None)),
    )

    right = _judge(filings, _row(EXPENSE, ARM), reasons=_TWO_PARTS)
    alone = _judge(filings, _row(EXPENSE))
    net = _judge(filings, less_income, reasons=_TWO_PARTS)
    turned = _judge(filings, _row(EXPENSE, ARM, weight=-1), reasons=_TWO_PARTS)

    assert right.kept and _years(right) == [4 * (expense + arm)]
    assert alone.kept is (arm == 0)
    assert not net.kept
    assert not turned.kept
    for judgement in (right, alone):
        assert all(value is None or value >= 0 for value in _quarters(judgement))


def test_a_conversation_is_mended(
    tmp_path: Path, a_lending_arm: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer names the first line alone, and is told of the lending arm's.

    The second names both, and says with it that they are two parts.
    """
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        tags = [EXPENSE] if turn == 1 else [EXPENSE, ARM]
        reasons = [] if turn == 1 else [{"doubt": _TWO, "reason": _TWO_PARTS[_TWO]}]
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": tag, "sign": "+", "part": ""} for tag in tags],
                    "since": "",
                    "until": "",
                }
            ],
            "page_amounts": [],
            "not_stated": [],
            "reasons": reasons,
            "reason": "the income statement",
        }
        return Reply("", (ToolCall("call", SUBMIT, answer),), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))
    desk = desk_of(a_lending_arm, (INTEREST_EXPENSE,))

    outcome = work_figure(INTEREST_EXPENSE, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert f"beside:{ARM}" in sent[0]
    assert outcome.judgement is not None and _years(outcome.judgement) == [60]
