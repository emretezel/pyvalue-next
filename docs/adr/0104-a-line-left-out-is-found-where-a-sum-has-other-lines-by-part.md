# ADR 0104: A line left out is found where a sum has other lines by part, and where the company's amount is one part

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Widens the check `line_left_out` of [ADR 0072](0072-a-check-raises-a-line-the-plain-load-left-out.md) and its guard of [ADR 0073](0073-a-line-left-out-is-raised-only-where-the-reports-own-sum-proves-it.md). The guard itself stays: a line is left out only where the report's own sum holds with it and not without.
- Answers finding 33 and finding 17 of `docs/poc-agent.md`.
- One of four records, ADR 0104 to ADR 0107, for the figures that were wrong with nothing raising them: `docs/poc-agent.md`, "The figures that were wrong and not raised".

## Context

The author's goal of 2026-12-23, fourth session: the project is to calculate the figures the samples found wrong, by trying in turn a check that raises the figure, the prompt, the tools and the mapping, "until all figures are correct or very close correct +/- 5%".

Two of the figures were sums with a line missing that the check of ADR 0072 did not raise:

| Company and figure | Loaded | The page | Why nothing was raised |
|---|---|---|---|
| Insulet, working capital added of 2022 | 88.3 million | 2.5 | Two lines of one sum, receivables and accrued liabilities, are each stated only for related and for other parties. ADR 0073 worked a sum out only where every other line had an amount for the company |
| Duke Energy, cost of revenue of 2016 to 2020 | 6,051 million in 2020 | 6,511 | One tag holds the fuel for the company and the cost of natural gas for a part. A line with an amount for the company was never looked at |

A small made-up example of each. A balance sheet's current liabilities are 250:

| Line | For the company | By business | What the check said before | Now |
|---|---|---|---|---|
| Short-term borrowings | 50 | | Read | Read |
| Commercial paper | | 10 and 90 | Nothing: the payable has no amount for the company | Left out |
| Accounts payable | | 30 and 70 | | Counted with its parts, 100 |

And a statement whose expenses are 320:

| Line | For the company | For a part | Before | Now |
|---|---|---|---|---|
| Fuel and gas, one tag | 240 | 30 | Read as 240 | Left out in part: 320 holds only with the 30 |
| Operation and maintenance | 50 | | | |

## Decision

| # | Decision |
|---|---|
| 1 | **Another line of the sum that the report states only by a breakdown counts with its parts**, where it is split one way only. Split two ways, the sum says nothing |
| 2 | **A line of the sum the report gives no amount at all for the period counts as nothing.** A report's list of sums names every line of every year it shows. A line given only for a subsidiary of a combined report (`dei:LegalEntityAxis`) counts as nothing too: the parent's total holds without it |
| 3 | **A line that was read for the company is left out in part** where the report states it for parts as well, the sum does not hold with the amount for the company, and holds with the parts on one breakdown, alone or added to that amount. A subsidiary's line is never such a part |
| 4 | **For working capital added, the lines are those the report's own sum of operating cash flow adds as a change in an operating asset or liability** (ADR 0086), a company's own tag included, beside the plain mapping's. The sum may add them with either sign |
| 5 | **A fiscal year is judged by the yearly report's amount for the whole year**, where the year rests on one. A year made of quarters cut out of years to date is that amount: what a quarterly report left out of nine months is taken away again |

## Why

- **The guard is unchanged where it was tight, and stays tight where it is new.** A first form tried every combination of the other lines' breakdowns. On Duke Energy's combined report it raised two lines by coincidence: with seven subsidiaries, each line split several ways, some combination comes within the rounding of twenty amounts. One way per line leaves nothing to choose.
- **Breakdowns stay with the agent.** The author's words of 2026-12-20: "only let agent read the breakdown tags to repair a figure". The load could add the parts itself where the sum proves them. It does not: the check raises the figure, and the agent names the parts in a row.
- **Rule 5 follows from how a year is made.** The first form raised Insulet's 2023 and 2024, which rows of the agent had already put right: the nine months of the quarterly reports were still read without the two lines, and cancel out of the year.

## What it costs

- **Decision 2 changes a rule of ADR 0073**, which said a sum with a line that has no amount says nothing. A line that is truly missing from the tagged data, with a gap that happens to equal another line's parts, would now be raised wrongly. The agent then answers "right as loaded".
- **Combined reports of utilities are raised more often.** Seven of the companies newly raised for working capital file with their subsidiaries.

## Consequences

- **Raised on the 407 US companies**, with the rows of the run `issue-3-b`: working capital added at seven (Insulet, Marriott, Southern, CenterPoint, PPL, Textron, and Valero's capital expenditure beside them), and a line read short at eleven: Duke Energy's cost of revenue of 2017 to 2020, capital expenditure at McDonald's and Southern, and one figure each at Cisco, Dominion, General Motors, PACCAR, Edison International, PG&E and Sempra. No amount moved by the change itself.
- **Insulet's 2022 is 2.5 million** by a row of the agent, as the page prints it. **Duke Energy's cost of revenue of 2020 is 6,511 million**, and 2016 to 2019 are mended the same way. Marriott's working capital now holds the change in its loyalty programme's liability, and Textron's its lines for income taxes, pensions and captive finance receivables.
- **Most of the lines read short were right as loaded**: a utility's net income beside that of its subsidiary, McDonald's purchases of restaurant businesses beside its capital expenditure.
- **Tests**: `tests/unit/poc/test_poc_checks.py`, `tests/regression/test_poc_figures_nothing_raised.py`.
