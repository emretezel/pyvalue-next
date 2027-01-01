"""The second proof of concept: the agent works out a figure, code reads it (ADR 0138, 0139, 0141).

A second trial beside the first (``pyvalue.poc``), which stays as it is and
is the yardstick. Here no plain mapping makes a first reading: the agent is
shown every saved report of a company and names the lines a figure is read
from, and code reads the amounts, raises its doubts and keeps the answer.

The first phase was one figure, short-term debt, and a second conversation
that decides what kind of company it is: one whose invested capital says
nothing is left out whole (ADR 0139). A figure is a description the code is
handed (``figures``), so that a second figure is no second copy of the code.
The second is total debt, which the gates of the screen read, asked directly
(ADR 0141); short-term debt, which no gate reads, was then taken out (ADR
0164). Cash, equity and operating profit follow, the last the first figure
of a period (ADR 0143, 0144, 0145), pretax income (ADR 0146) and income tax
(ADR 0148), the last of the six figures the first gate reads. Revenue, the
total the costs are taken off, is the eighth figure (ADR 0153), and net
income, the group's as printed, the ninth (ADR 0155). Operating cash flow,
as printed, is the tenth and the first on the cash-flow statement (ADR
0157). The tax rate
that gate takes off the operating profit is worked out by code from the last
two, and a year may have none (ADR 0149, ``tax_rate``). The three gates that
read the return on capital, 1, 2 and 13, are worked out by code from six
saved runs (ADR 0150, ``returns`` and ``gates``), and gate 5, the lowest
operating margin of seven years, from the runs of operating profit and of
revenue (ADR 0154, ``margins``). Gate 10, no loss in ten years, reads the
run of net income alone (ADR 0156). Gates 6 and 7, whether profits arrive as
cash, divide the operating cash flow by the net income, in the twelve months
and in the middle year of ten (ADR 0158, ``conversion``). Depreciation and
amortisation, of property and of intangible assets, is the eleventh figure
(ADR 0159), and gate 8, the leverage, holds the debt less the cash against
the operating profit of the twelve months with it added (ADR 0160,
``leverage``). Interest expense, what a company is charged for the money it
borrowed, is the twelfth figure (ADR 0161), and gate 9, the debt service,
holds the operating profit of the twelve months against it, unless the
company's leverage spares it (ADR 0163, ``interest_cover``). Cost of revenue,
which the gross profit is worked out from, is the thirteenth figure: where
none can be read, as for a utility, the answer says so and is never a cost
of zero (ADR 0165); a franchisor's franchise and advertising expenses are in
it (ADR 0166). Gates 3 and 4, the gross margin of the twelve months and how
far it spread over ten years, take it off the revenue, and read the
operating margin where the answer is 'none' (ADR 0167, ``gross_margin`` and
``margin_gates``). The share count, the average diluted count a report
states, is the fourteenth figure and the one that is no amount of money
(ADR 0168), and gate 11 holds the count of the newest fiscal year against
that of the fifth before it (ADR 0170). What code works
out reads kept answers only: a figure whose answer was refused has no amount
for any gate (ADR 0162, ``output``). It is still a proof of concept, kept
plain, until the author merges it into the production part of the tree.

Author: Emre Tezel
"""

from pyvalue.poc2.cash import CASH
from pyvalue.poc2.companies import DRAWN, KNOWN, PICKED, SAMPLE, named, picked_for
from pyvalue.poc2.conversion import Conversion, conversions_of_runs, write_conversions
from pyvalue.poc2.cost_of_revenue import COST_OF_REVENUE
from pyvalue.poc2.depreciation import DEPRECIATION
from pyvalue.poc2.equity import EQUITY
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.figures import FIGURES, TOTAL_DEBT
from pyvalue.poc2.gate_parts import GateResult, GateVerdict
from pyvalue.poc2.gates import gates_of, net_income_of_run, share_count_of_run, write_gates
from pyvalue.poc2.gross_margin import GrossMargin, gross_margins_of_runs, write_gross_margins
from pyvalue.poc2.income_tax import INCOME_TAX
from pyvalue.poc2.interest_cover import (
    InterestCover,
    interest_covers_of_runs,
    write_interest_covers,
)
from pyvalue.poc2.interest_expense import INTEREST_EXPENSE
from pyvalue.poc2.leverage import Leverage, leverages_of_runs, write_leverages
from pyvalue.poc2.margins import YearMargin, margins_of_runs, write_margins
from pyvalue.poc2.net_income import NET_INCOME
from pyvalue.poc2.operating_cash_flow import OPERATING_CASH_FLOW
from pyvalue.poc2.operating_profit import OPERATING_PROFIT
from pyvalue.poc2.output import (
    WORKED_FOLDER,
    RunFiles,
    Unread,
    unread_of,
    write_run,
    write_unread,
)
from pyvalue.poc2.pretax_income import PRETAX_INCOME
from pyvalue.poc2.returns import SixRuns, YearReturn, returns_of_runs, write_returns
from pyvalue.poc2.revenue import REVENUE
from pyvalue.poc2.run import (
    AGENTS_SIDE_BY_SIDE,
    DEFAULT_LIMIT,
    DEFAULT_POC2_DIR,
    LEDGER_FILE,
    RUNS_FOLDER,
    CompanyWorked,
    RunOutcome,
    run_companies,
)
from pyvalue.poc2.score import Agreement, score_figure, score_kinds, write_score
from pyvalue.poc2.share_count import SHARE_COUNT
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.tax_rate import (
    NoRate,
    YearRate,
    rates_of_runs,
    tax_rate,
    write_rates,
)

__all__ = [
    "AGENTS_SIDE_BY_SIDE",
    "CASH",
    "COST_OF_REVENUE",
    "SHARE_COUNT",
    "DEFAULT_LIMIT",
    "DEFAULT_POC2_DIR",
    "DEPRECIATION",
    "DRAWN",
    "EQUITY",
    "FIGURES",
    "INCOME_TAX",
    "INTEREST_EXPENSE",
    "KNOWN",
    "NET_INCOME",
    "OPERATING_CASH_FLOW",
    "OPERATING_PROFIT",
    "LEDGER_FILE",
    "PICKED",
    "PRETAX_INCOME",
    "REVENUE",
    "RUNS_FOLDER",
    "SAMPLE",
    "TOTAL_DEBT",
    "WORKED_FOLDER",
    "Agreement",
    "CompanyWorked",
    "Conversion",
    "FigureSpec",
    "GateResult",
    "GateVerdict",
    "GrossMargin",
    "InterestCover",
    "Leverage",
    "NoRate",
    "Poc2Error",
    "RunFiles",
    "RunOutcome",
    "SixRuns",
    "Unread",
    "YearMargin",
    "YearRate",
    "YearReturn",
    "conversions_of_runs",
    "gates_of",
    "gross_margins_of_runs",
    "interest_covers_of_runs",
    "leverages_of_runs",
    "margins_of_runs",
    "named",
    "net_income_of_run",
    "picked_for",
    "rates_of_runs",
    "returns_of_runs",
    "run_companies",
    "score_figure",
    "score_kinds",
    "share_count_of_run",
    "tax_rate",
    "unread_of",
    "write_conversions",
    "write_gates",
    "write_gross_margins",
    "write_interest_covers",
    "write_leverages",
    "write_margins",
    "write_rates",
    "write_returns",
    "write_run",
    "write_score",
    "write_unread",
]
