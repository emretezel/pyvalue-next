# ADR 0080: Interest is zero for the screen where debt is answered "not printed"

- Status: Accepted. Decided by the author on 2026-12-21.
- Date: 2026-12-21
- Widens ADR 0079 by one input: interest. Everything else of ADR 0079 stands. The load is unchanged.
- Goes with ADR 0076: the non-operating line is still read before this rule, where the company prints one the plain mapping reads.

## Context

After ADR 0079, F5 had 12 of 13 gates. The one still open was gate 9, `debt_service`: operating profit divided by interest. F5 has no debt, so it prints no interest line; the agent answered "not printed" for interest expense. The input's last resort, the non-operating line, gives nothing either: F5 prints "Other income, net" (+49.7 million for fiscal 2026) under `OtherNonoperatingIncomeExpense`, which the plain mapping does not read for that figure.

Asked why the debt rule had not fixed F5, the author said:

> "count interest as zero where debt is not printed too"

## Decision

| # | Decision |
|---|---|
| 1 | **Where the agent has answered that a company prints no debt total for a period, the screen reads its interest for that period as zero**, where none of interest expense, net interest expense and the non-operating line has an amount. Gate 9 then passes, as it does for any interest of zero or below |
| 2 | **An interest line the company prints is read as printed**, debt or no debt: the rule fills in only where nothing serves |
| 3 | **It turns on the debt answer, not on the interest answer.** Apple prints no interest line and has debt: its gate reads the non-operating line (ADR 0076) and is not made zero |
| 4 | **An open question about interest still holds the gate**: a problem the agent has not settled keeps it open, whatever the debt |

In code, an input names the figures whose answer "not printed" makes it zero: debt names the debt total, and so does interest.

## Why

- **No debt, no interest.** It is the debt rule's own consequence, not a second judgement.
- **On the debt answer**, so that a company that prints no interest line but borrows is never read as paying none.
- **After the printed lines**, so that a company with no borrowings that still prints an interest cost, such as on its leases, is read as it prints.

## Consequences

- **F5's debt-service gate can be worked out**: 13 of 13. No other gate of the 37 moves with the rows of `wider-37`.
- **`docs/qarp-screen.md` says so** beside the debt rule.
