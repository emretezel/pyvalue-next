# ADR 0086: Working capital added is read from the report's own sum

- Status: Accepted. The author agreed on 2026-12-22 ("yes"), and approved the plan the same day. Built the same day. The sample read against the pages found two kinds more that a report's sum adds and the meaning leaves out, and they are left out too: a change in cash (Blackstone's cash relinquished with deconsolidated funds) and a consolidated fund's own items (Carlyle's lines held at its consolidated funds). The word for a broker's items became `BrokerDealer`, which also leaves one mapping row out. Ares states every line of its own only for a part of the company, so its case stays the agent's (decision 5).
- Date: 2026-12-22
- Changes ADR 0085's fourth decision: the trial's mapping rows for working capital added become the fallback, and the report's own sum is read first. ADR 0085's other decisions stand.
- Settles findings 22 and 23 of `docs/poc-agent.md`, where the measurement below shows it.

## Context

ADR 0085 reads working capital added from mapping rows: the total of the changes in operating assets and liabilities where a report tags one, otherwise 133 standard tags, each signed. A row holds for every company, so it cannot name a company's own tag. On the sample of 2026-12-22, that left three of six companies short:

| Company | The page | The rows | What the rows miss |
|---|---|---|---|
| Lennox, 2025 | 212.2 million | 224.3 | "Leases, net", tagged `lii:IncreaseDecreaseinOperatingleaseassetandliabilitynet` |
| Carlyle, 2025 | −248.9 | −259.0 | its lease line, `cg:IncreaseDecreaseInRightOfUseAssetAndLeaseLiability` |
| Ares, 2025 | −142.9 | none | every line: all five are Ares's own tags |

Nothing raises Lennox's and Carlyle's figure: it is there, on the statement, and only a few percent off. Ares's case went to the agent, and its reply was cut off at 16,000 tokens after it had opened seven cash-flow statements one by one.

The census of ADR 0085 found the lines another way. A report's own sum of operating cash flow (its calculation) names every line it adds and the sign it adds it with, the company's own tags included: 7.8% of the 101,682 working-capital lines of the 407 US companies are own tags. 98% of reports have such a sum.

Offered this, a tool for the agent, and doubled limits, the author agreed to read the sum in the load and to give the agent better tools: "yes".

## Decision

| # | Decision |
|---|---|
| 1 | **The load reads working capital added from the lines that the report's own sum of operating cash flow adds** (`NetCashProvidedByUsedInOperatingActivities`, or `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations`). It takes every line whose tag's name begins `IncreaseDecrease`, the company's own tags included, each with the opposite of the sign the sum adds it with: an asset's increase adds, a liability's increase takes away |
| 2 | **A line that is itself a sum of such lines is taken whole**, and its parts are not added again. A line that is a sum of other lines is gone through to find them |
| 3 | **What the figure's meaning leaves out stays out**, by the same twenty kinds as ADR 0085's rows: non-cash items (deferred income taxes, equity funds used during construction), restricted cash and investments, investments and trading, lending and borrowing, a broker's receivables and payables |
| 4 | **The rows of ADR 0085 are the fallback**, for a report without such a sum, or whose sum names no such line for the period. An agent's row comes before both, as for every figure |
| 5 | **Only the whole company's amounts count.** A line a report states only for a part of the company, such as Ares's consolidated funds, is not read |

## Why

- **The author agreed**, on 2026-12-22.
- **The report says which lines it adds, and with which sign.** A mapping row can only guess for a company's own tag.
- **No new judgement.** The lines are those the statement shows under its own total; the twenty kinds left out are ADR 0085's.

## Consequences

- **Lennox's, Carlyle's and Ares's lines are read** where the census found them, with no row of the agent.
- **The rows of ADR 0085 stay**, and are read for about 2% of reports.
- **Checks are unchanged.** A figure read this way is on its statement, and the check asks about it as about any figure.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Leave the own tags to the agent | Lennox and Carlyle are raised by nothing, and Ares's case ran past the agent's limits |
| Add a company's own tags to the mapping | A row holds for every company, and the mapping file names only standard tags |
