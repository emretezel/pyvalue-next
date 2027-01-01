"""What the QARP screen's gates read: the table behind ``docs/qarp-screen.md`` (ADR 0068).

The check of the proof of concept starts from the screen, not from what looks
odd in the data: a figure matters where a gate reads it, for the periods the
gate reads. This module says that for each of the 14 gates, in a form code
can use. The words are in ``docs/qarp-screen.md``; a test holds the two
together.

A gate's limit is not here. The metrics are not built yet, and whether a
company passes is not the trial's question: whether a gate can be worked out
at all, on figures nobody doubts, is.

Author: Emre Tezel
"""

from dataclasses import dataclass
from fractions import Fraction

from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, Figure

# How many closed fiscal years the longest gate reads (ADR 0040).
TEN_YEARS: int = 10


@dataclass(frozen=True, slots=True)
class Need:
    """One input of a gate.

    Attributes:
        name: The input in plain words, as ``docs/qarp-screen.md`` names it.
        any_of: The figures that serve as this input, any one of them:
            operating profit is the printed operating line or the worked-out
            one. Most inputs have one.
        last_resort: The figures that serve only where the company prints
            none of ``any_of`` (ADR 0076). They are a wider line than the
            input means, so the check goes on asking for one of ``any_of``,
            and a gate reads a last resort only once that question is
            settled. Most inputs have none.
        zero_without: The figures without which the input is zero for a
            period where nothing serves it. A company is without one where
            the agent has answered that it prints none, or where its amount
            is zero. A company without borrowings prints no debt line, and
            has no debt (ADR 0079) and no interest (ADR 0080); one whose
            debt total is zero pays no interest either (ADR 0094). Only debt
            and interest name one, the debt total.
        in_place_where_not_printed: The input a gate reads in place of this
            one where the agent has answered that the company prints this
            one, and it has no amount, for every period the gate reads.
            Only gross profit names one, operating profit: a company that
            sells nothing at a cost is read by its operating margin, against
            the gates' own limits (ADR 0083). For any other input "not
            printed" leaves the input absent.
    """

    name: str
    any_of: tuple[Figure, ...]
    last_resort: tuple[Figure, ...] = ()
    zero_without: tuple[Figure, ...] = ()
    in_place_where_not_printed: Need | None = None

    @property
    def served_by(self) -> tuple[Figure, ...]:
        """Every figure that can serve as the input: ``any_of``, then the last resort."""
        return self.any_of + self.last_resort

    @property
    def is_balance(self) -> bool:
        """Whether the input is a state on one day, not the flow of a period."""
        return self.any_of[0] in BALANCE_SHEET_FIGURES


@dataclass(frozen=True, slots=True)
class Gate:
    """One gate of the screen, as far as the check needs it.

    Attributes:
        key: Its name in files and in the document.
        needs: The inputs it reads from the statements.
        fiscal_years: How many closed fiscal years it reads, the newest
            first; 0 where it reads none.
        trailing: Whether it reads the trailing twelve months, and the
            newest balance sheet for an input that is a balance.
        checked: Whether the trial checks it. The share count is not read
            (splits and classes are not designed), so its gate is not.
        newest_only: The inputs it reads for the newest period alone,
            whatever its fiscal years: debt and cash in an enterprise value,
            which is a state of today beside five years of earnings
            (ADR 0117).
        spared_by_leverage: The inputs it does not read where the company's
            leverage, gate 8, is at most ``SPARING_LEVERAGE``: the gate then
            passes without them. Only debt service names one, its interest
            (ADR 0117).
    """

    key: str
    needs: tuple[Need, ...]
    fiscal_years: int
    trailing: bool
    checked: bool = True
    newest_only: tuple[Need, ...] = ()
    spared_by_leverage: tuple[Need, ...] = ()


# The leverage at or below which a company passes the debt-service gate
# without it: net debt of at most one and a half times operating profit plus
# depreciation and amortisation (``docs/qarp-screen.md``, gate 9).
SPARING_LEVERAGE: Fraction = Fraction(3, 2)


# The inputs, each once. An input that can be read two ways names both: the
# author keeps such figures apart and lets each metric choose (ADR 0048), and
# the trial does not choose for the metrics.
_OPERATING_PROFIT = Need("operating profit", (Figure.OPERATING_INCOME, Figure.EBIT))
_INCOME_TAX = Need("income tax", (Figure.INCOME_TAX,))
_PRETAX_INCOME = Need("pretax income", (Figure.PRETAX_INCOME,))
# A company that prints no debt line has none: debt answered "not printed" is
# zero for the screen (ADR 0079).
_DEBT = Need("debt", (Figure.TOTAL_DEBT,), zero_without=(Figure.TOTAL_DEBT,))
_EQUITY = Need("equity", (Figure.TOTAL_EQUITY, Figure.EQUITY))
_CASH = Need("cash", (Figure.CASH,))
_REVENUE = Need("revenue", (Figure.REVENUE,))
# A company that sells nothing at a cost, such as a payment network or an
# exchange, prints no gross profit, and the agent answers so. Its gross-margin
# gates then read its operating margin, against the same limits: operating
# margin is never above gross margin, so the gate is not made easier (ADR
# 0083). The check asks for operating profit for every period gates 3 and 4
# read, because other gates read it too; a test holds that.
_GROSS_PROFIT = Need(
    "gross profit", (Figure.GROSS_PROFIT,), in_place_where_not_printed=_OPERATING_PROFIT
)
_OPERATING_CASH_FLOW = Need("operating cash flow", (Figure.OPERATING_CASH_FLOW,))
_NET_INCOME = Need("net income", (Figure.NET_INCOME, Figure.NET_INCOME_TO_PARENT))
_DEPRECIATION = Need("depreciation and amortisation", (Figure.DEPRECIATION_AMORTIZATION,))
# Where a company prints no interest line at all, the debt-service gate reads
# the one net line it prints between its operating line and pretax income,
# with the reverse sign: a wider line, read last (ADR 0076). Where none of
# them serves and the company has no debt, it pays no interest: its debt total
# is answered "not printed" (ADR 0080), or is zero (ADR 0094).
_INTEREST = Need(
    "interest expense",
    (Figure.INTEREST_EXPENSE, Figure.NET_INTEREST_EXPENSE),
    last_resort=(Figure.NONOPERATING_INCOME,),
    zero_without=(Figure.TOTAL_DEBT,),
)
_CAPITAL_EXPENDITURE = Need("capital expenditure", (Figure.CAPITAL_EXPENDITURE,))
# The working capital a business had to add, as the cash-flow statement gives
# its change (ADR 0085). It replaces current assets and current liabilities,
# which a balance sheet without the split does not print, and which counted a
# takeover's receivables as money the business had to add.
_WORKING_CAPITAL = Need("working capital added", (Figure.WORKING_CAPITAL_ADDED,))

# What the return on invested capital reads, in three gates.
_RETURN_ON_CAPITAL: tuple[Need, ...] = (
    _OPERATING_PROFIT,
    _INCOME_TAX,
    _PRETAX_INCOME,
    _DEBT,
    _EQUITY,
    _CASH,
)

# What owner earnings read, in two gates.
_OWNER_EARNINGS: tuple[Need, ...] = (
    _OPERATING_PROFIT,
    _INCOME_TAX,
    _PRETAX_INCOME,
    _DEPRECIATION,
    _CAPITAL_EXPENDITURE,
    _WORKING_CAPITAL,
)

# The 14 gates, in the order of the document.
GATES: tuple[Gate, ...] = (
    Gate("return_on_capital_years", _RETURN_ON_CAPITAL, TEN_YEARS, False),
    Gate("return_on_capital_worst_year", _RETURN_ON_CAPITAL, TEN_YEARS, False),
    Gate("gross_margin", (_REVENUE, _GROSS_PROFIT), 0, True),
    Gate("gross_margin_steadiness", (_REVENUE, _GROSS_PROFIT), TEN_YEARS, False),
    Gate("operating_margin_floor", (_OPERATING_PROFIT, _REVENUE), 7, False),
    Gate("cash_conversion", (_OPERATING_CASH_FLOW, _NET_INCOME), 0, True),
    Gate("cash_conversion_ten_years", (_OPERATING_CASH_FLOW, _NET_INCOME), TEN_YEARS, False),
    Gate("leverage", (_DEBT, _CASH, _OPERATING_PROFIT, _DEPRECIATION), 0, True),
    Gate("debt_service", (_OPERATING_PROFIT, _INTEREST), 0, True, spared_by_leverage=(_INTEREST,)),
    Gate("no_loss_year", (_NET_INCOME,), TEN_YEARS, False),
    # Read from the share counts, which the trial leaves out. A change over
    # five years needs both ends: six years (ADR 0170, for the second trial).
    Gate("share_count_growth", (), 6, False, checked=False),
    # The price is not designed (ADR 0042); the gate's figures from the
    # statements are checked. Five years of owner earnings each subtract the
    # working capital added of three years, so eight years are read; cash is
    # read for enterprise value.
    Gate(
        "reasonable_price",
        (*_OWNER_EARNINGS, _OPERATING_CASH_FLOW, _DEBT, _CASH),
        8,
        True,
        newest_only=(_DEBT, _CASH),
    ),
    # A change over five years needs both ends: six years.
    Gate("return_on_added_capital", _RETURN_ON_CAPITAL, 6, False),
    Gate("owner_earnings_growth", _OWNER_EARNINGS, TEN_YEARS, False),
)


def needs() -> tuple[Need, ...]:
    """Return every input a checked gate reads, each once, in the order of the gates."""
    found: dict[str, Need] = {}
    for gate in GATES:
        if gate.checked:
            for need in gate.needs:
                found.setdefault(need.name, need)
    return tuple(found.values())


def years_read(need: Need) -> int:
    """Return how many closed fiscal years the gates read an input for: the longest of them."""
    return max(
        (gate.fiscal_years for gate in GATES if gate.checked and need in gate.needs), default=0
    )


def read_trailing(need: Need) -> bool:
    """Say whether a gate reads an input for the trailing twelve months."""
    return any(gate.trailing for gate in GATES if gate.checked and need in gate.needs)
