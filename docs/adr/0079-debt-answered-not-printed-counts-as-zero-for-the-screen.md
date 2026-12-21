# ADR 0079: Debt answered "not printed" counts as zero for the screen

- Status: Accepted. Decided by the author on 2026-12-21.
- Date: 2026-12-21
- Changes, for the screen's debt input only, the rule of `docs/qarp-screen.md` that "an absent figure is not zero". The load is unchanged: a figure answered "not printed" still has no amount in its rows, its fiscal years or the trial's files.
- Settles finding 11 of `docs/poc-agent.md`, "For the author".

## Context

A company with no borrowings prints no debt line. The agent rightly answers "not printed" for its debt total, and the figure has no amount. The scorecard then takes the input as missing, and every gate that reads debt cannot be worked out. In the run `wider-37` that kept 18 gates of the 30 open, at five companies: Williams-Sonoma, Incyte and F5 five gates each, Toast two and Reddit one.

| Company | Gates open for "no debt" |
|---|---|
| Williams-Sonoma, Incyte, F5 | `return_on_capital_years`, `return_on_capital_worst_year`, `leverage`, `reasonable_price`, `return_on_added_capital` |
| Toast | `leverage`, `return_on_added_capital` |
| Reddit | `leverage` |

A company without debt is the best case for the gates that read debt, and it was being left off the shortlist. The author, on the table of the 48 open gates that are not young companies' (2026-12-21):

> "count debt answered not printed as zero"

## Decision

| # | Decision |
|---|---|
| 1 | **Where the agent has answered that a company prints no debt total for a period, the screen reads its debt for that period as zero** |
| 2 | **It holds for the debt input alone.** Every other input answered "not printed" stays absent: a company that prints no cost of sales has no gross margin, and its gate cannot be worked out |
| 3 | **The rule is the screen's, not the load's.** It is a flag on the input in `poc/screen.py`, and the scorecard reads it. The load and the check are unchanged, so the agent's rows are judged exactly as before, and the trial's files keep "not printed" as no amount |
| 4 | **Only the agent's answer makes it zero.** A debt total that is absent with no answer stays a problem for the agent: it may be a line the load did not find |

## Why

- **In the screen, because "not printed" means two things.** For debt it means none. For cost of sales it means the measure does not apply. Only the screen knows which, by what the gate asks.
- **Not in the load**, because a zero row between years with debt would look like a jump to the checks of a figure's history, and new problems would refuse good rows of the agent.
- **On the answer, not on any absence**, because an absent debt with no answer is more often a line the plain mapping does not read than a company without debt.

## Consequences

- **The 18 gates can be worked out** where their other inputs are there. The scorecards of the runs saved before this record were written before it; a check with their rows applies the rule.
- **When the gates are computed**, the debt of such a company is zero: net debt is minus its cash, and the leverage gate passes on it.
- **`docs/qarp-screen.md` says so** beside the rule that an absent figure is not zero.
