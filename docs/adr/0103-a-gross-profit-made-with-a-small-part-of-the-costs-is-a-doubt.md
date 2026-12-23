# ADR 0103: A gross profit made with a small part of the costs is a doubt

- Status: Accepted. Agreed with the author on 2026-12-23: the author asked whether the load needs more mappings for costs it leaves out, was shown this check beside the row of [ADR 0102](0102-a-benefit-expense-is-a-cost-of-revenue.md), and answered yes to both. What was agreed is the rule in one sentence, "raise a cost of revenue where the report prints no gross profit and the cost covers under 30% of operating costs". The kind's name, the periods, how a printed gross profit is told, decision 5 and the prompt's words are Claude's, and the author has not read this record.
- Date: 2026-12-23
- Changes the check of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md): a tenth kind of problem, `small_cost`, the sixth doubt.
- Rests on [ADR 0078](0078-a-company-that-prints-its-costs-one-by-one-has-a-cost-of-revenue.md), which says what a cost of revenue is, and on [ADR 0083](0083-a-company-that-sells-nothing-at-a-cost-is-read-by-its-operating-margin.md) and [ADR 0100](0100-the-gross-margin-gates-read-the-operating-margin-where-some-years-print-no-gross-profit.md), which say what the gross-margin gates read where a company prints no gross profit.
- Answers finding 35 of `docs/poc-agent.md`.

## Context

Gate 3 passed four companies it should not have. Each lists its costs one by one, and the gross profit that was loaded counts one or two of those lines:

| Company, newest fiscal year | Cost that was counted | Gross margin loaded | Operating margin |
|---|---|---|---|
| UnitedHealth | Cost of products sold, 51 of 429 billion of operating costs | 89% | 4% |
| Elevance | Cost of products sold, 21 of 192 | 89% | 4% |
| FedEx | Purchased transportation, 24 of 89 | 75% | 6% |
| XPO | Purchased transportation, insurance, taxes: 1.9 of 7.5 | 77% | 8% |

Nothing raised them. The figure was there, on its statement, steady from year to year, and no sum of the report contradicted it. Two came from the plain mapping, which found a tagged cost line and stopped; two from rows of the agent that an earlier prompt allowed. They were found by a look at every company's two margins, not by a check.

A mapping row mends the two insurers (ADR 0102). It mends only a shape somebody has already seen. The author's rule of 2026-12-19 is that the mapping leaves out as little as it can, and that a check after the load catches what is then wrong.

A small made-up example of what the check looks at:

| | Revenue | Cost counted | All operating costs | Share |
|---|---|---|---|---|
| A carrier | 100 | 25 | 94 | 27%: raised |
| A software company | 100 | 20 | 70 | 29%: raised, and right as loaded |
| A retailer | 100 | 70 | 95 | 74%: not raised |

The share does not tell the carrier from the software company. Reading the statement does: one prints "Purchased transportation" among salaries, fuel and rent, the other prints "Cost of revenue" above research and selling costs. That reading is the agent's.

## Decision

| # | Decision |
|---|---|
| 1 | **A gross profit is a doubt of its own kind, `small_cost`, where the cost it is made with is under 30% of the company's operating costs**, and no report line states the gross profit. The cost is revenue less gross profit. The operating costs are revenue less operating profit, which is the operating line or EBIT, as the gates read it |
| 2 | **It is judged for every period the gross-margin gates read**: each of the ten newest closed fiscal years, and the trailing twelve months. A period is judged where revenue, gross profit and operating profit all have an amount, revenue and the operating costs are above zero, and the cost is not negative |
| 3 | **A gross profit a company prints is not doubted.** It is printed where its amount rests on one line: the gross-profit tag, a company's own tag that a row names, or a number of a page. It is made where it rests on several: revenue less a cost, by the rule of the second pass or by a row of the agent |
| 4 | **"Right as loaded" settles it**, for the periods the row holds for. "Not printed" for gross profit takes the amount away, and the doubt with it; the gates then read the operating margin (ADR 0083). A row that reads more of the cost settles it by the amount |
| 5 | **Nothing is raised where the agent has answered "not printed" for gross profit in any period the gates read.** The gates then read the operating margin for every period (ADR 0100), and a gross profit of the other years is read by nothing |
| 6 | **The prompt says what the doubt is and which answer is right for which statement**: a line the company calls its cost of revenue, above costs by function, is right as loaded; the cost of a part of what is sold is mended with the line that holds the rest; in a list of costs by their nature the lines that are wholly a cost of what is sold are the figure where they are the larger part, and "not printed" is the answer where the lines left out are. Prompt version 14 said "not printed" for any such list; version 15, after the sample, says this |

## Why

- **It is the place a wrong gross profit passes a gate.** A cost that is too small makes a margin that is too high, and gate 3 asks for a high margin. A cost that is too large fails a company, and shows in a margin below the operating margin's neighbours; that is not this check.
- **Operating costs are the right measure.** A gross margin of 88% is ordinary for a software company. A cost of revenue that is a ninth of all the company spends to operate is not ordinary for anyone but a business with large research or selling costs, and the statement shows which it is.
- **30% catches the four.** FedEx is at 27% and XPO at 25%. A limit of 25% would miss both.
- **A printed gross profit is the company's own.** Where a report tags a gross profit, the cost is the company's choice and no reading of ours.
- **The agent settles it, as every doubt.** Code cannot read a label. The agent already answers "not printed" for a railroad and builds a health insurer's cost from its benefit expense where it is asked; here it was not asked.
- **A row cannot make such a gross profit without a word.** No problem may be new when a row is tried (ADR 0068), so a row that builds a cost from one line of ten is refused until the answer says "right as loaded", or "not printed".

## What it costs

- **Most of what is raised is right.** Drug makers, software companies and gas producers have a real cost of revenue under 30% of their costs, and so has a company in a year of large write-downs. The agent confirms them, at about USD 0.05 a case. Each is also a chance for the agent to answer "not printed" where a cost of revenue is printed, which would fail a company at gate 3 by its operating margin. So every answer of this kind that changes an amount is read against the statement.
- **The check is blind above the limit.** CVS prints a cost of products sold of 56% of its costs and leaves its health care costs out; ADR 0102 mends it, this check would not have raised it.

## Consequences

- **Raised at 54 companies** of the 407, for 274 periods, with the rows of the run `issue-2-a` and the mapping of ADR 0102: 46 that are not young and 8 that are. The author was told 30. That count was of the newest twelve months alone; the gates read ten fiscal years too.
- **Two runs answered all 54**, for USD 0.79. `issue-3-a` asked them under prompt 14. A sample of 28 readings by two blind readers then showed that prompt 14 answered "not printed" too widely: for six of eleven such answers the reader built a cost, among them all three oil and gas producers. Prompt 15 holds the lines that are wholly a cost against the lines left out, and `issue-3-b` asked twelve cases again.
- **After both**: "right as loaded" at 33 companies, "not printed" at 8, rows at 13. 20 of the 28 readings agree with what is loaded; seven of the other eight are a second reading the reader named.
- **Gate 3 turns from pass to fail at 9 of them**: FedEx, FedEx Freight and XPO; EchoStar, whose cost of equipment was not counted; Hilton, whose reimbursed expenses were not; CenterPoint, NextEra and Sempra; Roblox. Three more turn by the rows of ADR 0102.
- **Older years read from another line are mended at five**: C.H. Robinson's gross margin of 2016 and 2017 was 90% and 92% beside 16% since, CBRE's of 2016 was 100% beside 23%.
- **No gate is open** at a company that is not young after the runs, and none that was ready is lost.
- **What it leaves**: a utility is read by its operating margin where its operations line is larger than its fuel and purchases, and by a gross margin where it is not. Three of those raised fall on one side, four on the other, with at least fifteen that were not raised. It is finding 38 of `docs/poc-agent.md`.
- **Tests**: `tests/unit/poc/test_poc_checks.py`, `tests/regression/test_poc_gross_profit_from_few_costs.py`.
