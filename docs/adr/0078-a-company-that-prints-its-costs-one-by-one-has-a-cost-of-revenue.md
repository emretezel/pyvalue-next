# ADR 0078: A company that prints its costs one by one has a cost of revenue: the lines that are wholly a cost of what it sells

- Status: Accepted. Decided by the author on 2026-12-21, in the plan of that day.
- Date: 2026-12-21
- Changes ADR 0048 in one point, for the trial of ADR 0068: a company that prints no cost of sales is no longer left without one. In ADR 0048's words, "A company that prints no cost of sales, such as Visa, Mastercard, Union Pacific or a utility, has neither"; that sentence now holds only for a business with no cost of what it sells. The same sentence of choice 9 in `docs/metric-inputs.md` is replaced likewise.
- Everything else of ADR 0068 to ADR 0077 stands: the plain load, the plain mapping, the checks, the agent's tools, the setting of ADR 0075, the answer key. The statements load and its reviewed mapping (ADR 0056) do not change.

## Context

The sample of ADR 0077 read Darden's gross profit in the pages for three periods, and the run `wider-37` had all three wrong by about 150%. For fiscal 2026 it had 7,044.9 million, while the page gives 2,862.5 as sales less the three restaurant costs.

Darden prints no cost-of-sales line. Its statement of earnings lists its costs one by one under "Costs and expenses":

| Line | Fiscal 2026, millions | Tag |
|---|---|---|
| Sales | 13,210.9 | `RevenueFromContractWithCustomerExcludingAssessedTax` |
| Food and beverage | 4,038.8 | `CostOfGoodsAndServicesSold`, for the part `FoodAndBeverageMember` |
| Restaurant labor | 4,182.4 | `CostDirectLabor` |
| Restaurant expenses | 2,127.2 | `CostOfGoodsAndServicesSold`, for the part `ServiceOtherMember` |
| Marketing expenses | 180.4 | `MarketingExpense` |
| General and administrative expenses | 514.4 | `GeneralAndAdministrativeExpense` |
| Depreciation and amortization | 561.1 | `DepreciationDepletionAndAmortization` |

The plain load read `GrossProfit`, a tag Darden puts only on "Segment profit" in a note, and the check raised it as `off_statement`. The agent read Darden's tag for cost of goods sold as Darden's cost of sales. It took sales less the two lines under that tag, and left labor out because labor has a tag of its own. Its reason quotes "Food and beverage costs and restaurant expenses" as a line the income statement prints. That label is in the tagged data only; the page prints three lines.

Under the meaning of ADR 0048 the right answer would have been "not printed", and gates 3 and 4 could not be worked out for Darden. The author asked:

> "Now think about it from a principal perspetive, does it make any sense for a company not to have gross margin?"

Economically, no. Any company that sells goods or services has costs of making and delivering them. What a company can lack is a printed line that separates those costs from the rest. The inventory standards (ASC 330, IAS 2) count purchase cost, direct labor and production overhead as the cost of goods; no standard defines gross profit, and IFRS lets a company present its costs by nature, with no cost of sales at all. A business that sells nothing with a cost of its own, such as a bank or an asset manager, really has no gross margin. Where the company draws no line, the line decides the gate. For Darden's fiscal 2026:

| Where the line is drawn | Gross margin | Gate 3 (at least 35%) |
|---|---|---|
| Food only | 69.4% | passes |
| Food and restaurant expenses (the agent's row) | 53.3% | passes |
| Food, labor and restaurant expenses | 21.7% | fails |
| Segment profit (also less marketing) | 20.3% | fails |

The author then asked:

> "should we modify agent prompt to include labor in gross margin, generic, but where in this case it would do the right thing?"

and, to the proposal of the wording and a test:

> "yes, and then we should test it whether agent calculates right figure amount."

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Cost of revenue means what it costs to make or buy what is sold and deliver it**: materials and goods, the labor that makes or serves it, and the running costs of the sites where it is made or sold | The author |
| 2 | **A cost of sales the income statement prints, as one line or a total, is read as printed**, with every part of it. Nothing changes for such a company | Proposed in the plan, approved |
| 3 | **Where the statement lists such costs one by one with no total, cost of revenue is the sum of the lines that are wholly such a cost.** A line that mixes them with other costs, or that holds the whole company's staff, is left out. Selling, marketing, general and administrative costs, research, and depreciation and amortization on a line of its own are never in it | Proposed in the plan, approved |
| 4 | **Cost of revenue is absent only where the business has no such cost**, as a bank or an asset manager. This replaces "has neither" of ADR 0048 for a company that prints no cost of sales | The author |
| 5 | **A company's tags do not define it**: the lines the statement prints do | Proposed in the plan, approved |
| 6 | **It is the meaning the trial's agent is given** (prompt version 9). The plain mapping and the statements load are unchanged: they read what a report tags, and building a cost from lines printed one by one is a judgement, which is the agent's | Proposed in the plan, approved |
| 7 | **No check in code of the label an answer names**, for now | Proposed in the plan, approved |

The meaning, as the agent is told it:

> The cost of making or buying what is sold and delivering it: materials and goods, the labor that makes or serves it, and the running costs of the sites where it is made or sold. Where the income statement prints a cost of sales, as one line or a total, it is that line with every part of it. Where the statement lists such costs one by one with no total, it is the sum of the lines that are wholly such a cost; a line that mixes them with other costs, or that holds the whole company's staff, is left out. Never selling, marketing, general and administrative costs, research, or depreciation and amortization printed on a line of its own. Absent where the business has no such cost, as a bank or an asset manager. A company's tags do not define it: read the lines the statement prints.

The meaning of gross profit stays: revenue less cost of revenue.

## Why

- **"Wholly", so that no line is split by judgement.** Duke Energy prints "Operation, maintenance and other", the upkeep of its plants together with the rest of its costs. Splitting such a line would be a guess the next run makes differently. Left out, it makes the cost too low and the margin too high, by an amount a person can see on the statement. For Darden the rule takes all three restaurant lines, and for Duke it keeps the cost as it is today: fuel and purchased power, and the cost of natural gas.
- **No restaurant named in the meaning**, so that Darden is a fair test of a general rule and not a rule written for Darden.
- **No check of the label.** A check that the label an answer names is printed in the report's pages would have refused Darden's row. Measured on `wider-37`, 39 of the 130 kept answers name a label that is not printed word for word. Most of them are composed of several lines ("Revenues; Cost of revenues") or describe what is not printed. Such a check would refuse good answers; whether one is needed waits for the test.
- **The trial's meaning only, because only the agent reads lines one by one.** The plain mapping reads tags. A rule in it that took Darden's cost tags would make the same mistake the agent made.

## Consequences

- **The agent's prompt is at version 9.** Every case is asked again in a new run; the answers saved under version 8 stay with their runs.
- **About 120 of 566 companies print no cost of sales**: 163 gave neither gross profit nor a cost line in their newest reports, and about a quarter of those print the cost split up (choice 9's count). For Visa, Mastercard, Union Pacific, the utilities, restaurants and others, the agent now builds a cost from their lines when the check raises the figure, where today it has none. Gates 3 and 4 can then be worked out for them.
- **A margin built from lines printed one by one is not the same measure as one a company prints.** A single bar of 35% for every industry carries that weakness already; it is for the metrics to decide.
- **The test is part of the plan of 2026-12-21**: the seven as the control, the ten of the 30 with a cost-of-revenue or gross-profit case in `wider-37`, and Darden and Duke Energy twice more. It is recorded in `docs/poc-agent.md`.

## Not decided

- What the statements load does with a company that prints its costs one by one.
- A check in code of the lines a cost row takes away, or of the label an answer names.
- A tool that shows the page's lines beside the tagged statement.
