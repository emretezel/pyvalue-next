# ADR 0085: Working capital added is read from the cash-flow statement

- Status: Accepted. The author chose it on 2026-12-21, and approved the plan the same day. Built on 2026-12-22. Unlike decision 4's "two companies or more", the rows read every standard tag a census of the 407 US companies found, less twenty the figure's meaning leaves out. A sample read against the pages showed that a tag found at one company is as often a real line, and that a deferred-tax tag in Costco's adjustments made its figure wrong (`docs/poc-agent.md`).
- Date: 2026-12-21
- Changes how gates 12 and 14 of `docs/qarp-screen.md` read working capital: from the cash-flow statement, no longer from the balance sheet.
- Adds a 45th figure to ADR 0048's, as ADR 0076 added the 44th.
- Settles finding 21 of `docs/poc-agent.md`, and closes a gap in the gates' list of figures: short-term debt was in the definition and never checked.

## Context

Owner earnings, which gates 12 (`reasonable_price`) and 14 (`owner_earnings_growth`) read, subtract "the working capital it has to add". The screen worked that out from the balance sheet: current assets less cash, less current liabilities without short-term debt, one year against the year before. That fails in three ways:

| Problem | Where it shows |
|---|---|
| **No split.** A balance sheet without a split between current and non-current items has no current assets | Asset managers, home builders (Lennar, NVR, PulteGroup), Berkshire Hathaway and Tradeweb. In the trial, gates 12 and 14 of Ares, Blackstone and Carlyle, six gates, can never be worked out |
| **Takeovers.** A company bought brings its receivables and payables onto the balance sheet | They count as working capital the business had to add, although the price paid is under investing |
| **Short-term debt is never checked** | The definition takes it out of current liabilities, but neither the gates' list of figures nor `poc/screen.py` names it, so the check never asks about it |

Owner earnings needs only the change from one year to the next, and the cash-flow statement prints that change: the lines of "changes in operating assets and liabilities". On the newest yearly report of the 567 companies with tagged SEC reports (2026-12-21):

| | Companies |
|---|---|
| Tag the working-capital lines of the cash-flow statement (`IncreaseDecrease…` and the international standards' adjustments) | 560 |
| Tag current assets on the balance sheet | 539 |
| Tag a total for the working-capital lines | 58 |

Offered this or the balance-sheet lines (receivables, inventory, payables and the like) as separate figures, the author answered: "plan your idea".

## Decision

| # | Decision |
|---|---|
| 1 | **A 45th figure, `working_capital_added`**: the money the business tied up in its operating assets and liabilities in the period, as the cash-flow statement's changes in operating assets and liabilities give it. Positive where it tied more up, negative where it released some. A flow, stored by quarter like every flow, and it may be negative |
| 2 | **Gates 12 and 14 read it** in place of current assets, current liabilities and the cash taken out of them. Gate 12 still reads cash, for enterprise value. The periods the gates read do not change |
| 3 | **In the trial first.** The figure gets rows in the trial's mapping and none in the reviewed mapping of the statements load, as the 44th did (ADR 0076) |
| 4 | **The rows read the total where a report states one, and otherwise add up the lines**, each with the sign that makes an asset's increase add and a liability's increase take away. A report states that sign itself: its own sum of operating cash flow takes an asset's increase away and adds a liability's. The tags are the `IncreaseDecrease…` tags that a census of the trial's companies' reports finds at two companies or more |
| 5 | **No gate reads current assets or current liabilities any more**, so the check no longer asks about them. The plain load still loads them |

An example:

| Year 2 | Balance sheet, as before | Cash-flow statement |
|---|---|---|
| Receivables up 8, payables up 3 | 8 − 3 = 5 added | The lines are −8 and +3: 5 added |
| A company bought, with receivables of 10 | 10 more: 15 added | Nothing: its price is under investing |
| Owner earnings lowered by | 15 | 5 |

## Why

- **The author chose it**, on 2026-12-21.
- **One reading for every company.** A balance sheet with or without the split, the cash-flow statement prints the change.
- **What the business paid, not what it bought.** A takeover's working capital is not money the business had to add to keep going.
- **Fewer figures for the gates to read**: one in place of three, and no short-term debt that nobody checks.
- **A report states the signs.** The weights of its own sum of operating cash flow say which lines are assets and which are liabilities.

## Consequences

- **A migration** lets `statement_figure` hold the 45th figure. A local database is brought to the new schema with `pyvalue db migrate`.
- **The trial's check asks about the new figure** as about any flow: absent, read from a note, comes and goes, no trailing twelve months. Gates 12 and 14 of a company without the split can be worked out where the figure is there.
- **The agent is told its meaning.** Lines that are not the company's own operating items stay out: the buying and selling of consolidated funds' investments, and restricted cash.
- **`docs/qarp-screen.md`** names working capital added in the figures of gates 12 and 14.

## Not decided here

- Whether the statements load's reviewed mapping takes the figure.
- How a metric averages the yearly change, as the legacy screen subtracted a three-year average with a floor. That is the metric's choice when the metrics are built.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The balance sheet, as before | It cannot read a balance sheet without the split, counts a takeover's working capital, and leans on a short-term debt nobody checks |
| The balance-sheet lines as separate figures (receivables, inventory, payables, accrued liabilities and the like), the metric adding them | Proposed by the author as a question. About six figures more for the check, and a takeover would still count |
