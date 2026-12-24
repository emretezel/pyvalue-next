# ADR 0105: A gross profit read from lines that are not the company's cost of sales is a doubt, and a utility is read by its operating margin

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record. Decision 4, one reading for utilities, answers a question that `docs/poc-agent.md` had left to the author (finding 38); the author can reverse it.
- Date: 2026-12-23
- Widens the doubt `small_cost` of [ADR 0103](0103-a-gross-profit-made-with-a-small-part-of-the-costs-is-a-doubt.md): two more things raise it.
- Rests on [ADR 0078](0078-a-company-that-prints-its-costs-one-by-one-has-a-cost-of-revenue.md), which says what a cost of revenue is, and on [ADR 0083](0083-a-company-that-sells-nothing-at-a-cost-is-read-by-its-operating-margin.md) and [ADR 0100](0100-the-gross-margin-gates-read-the-operating-margin-where-some-years-print-no-gross-profit.md), which say what the gross-margin gates read where there is no gross profit.
- Answers findings 38 and 39 of `docs/poc-agent.md`.
- One of four records, ADR 0104 to ADR 0107, for the figures that were wrong with nothing raising them.

## Context

ADR 0103 asks about a gross profit made with a cost under 30% of what a company spends to operate. Above that limit three kinds of wrong figure passed, each with a gross margin above gate 3's 35%:

| Company, newest fiscal year | Cost that was counted | Share of operating costs | Gross margin loaded | Operating margin |
|---|---|---|---|---|
| Berkshire Hathaway | Cost of sales of one of its two groups of businesses, without its insurance losses | 52% | 57% | 17% |
| Starbucks | Product and distribution costs, without the running costs of its stores | 36% | 68% | 10% |
| WEC Energy, and about twenty other utilities | Fuel and purchased power, called "Cost of sales" | 43% | 67% | 23% |

The utilities were read two ways. Where fuel and purchases were the smaller of a utility's two large lines the agent answered "not printed", and the gates read an operating margin of 20% to 30%; where they were the larger it kept a gross margin of 54% to 85%. CenterPoint, NextEra and Sempra fell on one side, Entergy, NiSource, PG&E, Ameren and at least fifteen that were never raised on the other. A blind reader split them as well. The business is the same.

No limit on the cost's size tells these from a company that prints its cost of sales: a retailer's is 74% of its costs, a utility's fuel in a dear year as much. What tells them is what the statement calls its lines. A small made-up example, each with revenue of 400 and operating costs of 320:

| Statement | Cost counted | Share | Before | Now |
|---|---|---|---|---|
| "Cost of sales" 150, then research, selling, administration | 150 | 46% | Not raised | Not raised: the company's own cost of sales |
| "Product and distribution costs" 150, then "Store operating expenses" | 150 | 46% | Not raised | Raised: not called a cost of sales |
| "Cost of sales" of one business 150, read for that part | 150 | 46% | Not raised | Raised: not for the whole company |
| "Cost of sales" 240, then "Other operation and maintenance" 60 | 240 | 75% | Not raised | Raised: a line of costs by their nature is left out |

## Decision

| # | Decision |
|---|---|
| 1 | **A gross profit no line states is doubted where its statement prints a line of costs by their nature that the cost leaves out**, whatever the cost's size: a line of the company's staff, or of operation and maintenance. The line is told by the words the income statement prints for it. A line of pay in shares is not one |
| 2 | **It is doubted where the cost is under 60% of the operating costs and is not read from lines the company prints as its cost of sales for the whole company.** Such a line stands on the income statement, has an amount for the company, and is called a cost of sales, of revenue, of goods, of products, of services or of merchandise |
| 3 | **The check reads a label**, for these two tests only: the words a report's income statement prints for a line, in the label the statement asks for at that place. It still never reads a label to decide what a figure is |
| 4 | **A utility has no gross profit by the figure's meaning, whichever of its lines is the larger.** An electric, gas or water utility, a pipeline and a power producer list the fuel, the purchased power or the gas they bought, and beside them a line of operation and maintenance that holds the running of the plants and the network together with the administration. The agent answers "not printed" for every year and the newest period, and the gates read the operating margin (ADR 0083) |
| 5 | **The prompt says what each of the three reasons asks for** (version 16, then 17): an insurer's losses and benefits are the cost of its premiums, also in a group that sells goods; the running costs of the stores where goods are sold are a cost where they stand on a line of their own; a line with all the costs of one business mixes its cost with its administration and is left out; and where rows mend the figure and the doubt is still raised with them, "right as loaded" is added beside the rows |
| 6 | **The earlier answers "right as loaded" of seven companies were asked again**, those that the test of decision 1 raises once the answer is set aside: Cheniere, Dominion, Entergy, EQT, Kinder Morgan, NiSource, PG&E. Their answers were given before the prompt named a utility |

## Why

- **One reading for an industry.** Finding 38 left two: every utility by its operating margin, or fuel and purchased power as its cost of revenue. The first is taken. Fuel and purchased power are passed through to customers by the regulator, so a margin over them measures the price of fuel, not the business; and operation and maintenance is the cost of delivering the energy, mixed with administration on one line, which ADR 0078 leaves out of a cost of revenue. A railroad and a carrier are read the same way since ADR 0101 and ADR 0103.
- **It is the reading that cannot let a company through wrongly.** Operating margin is never above gross margin. The author's rule of 2026-12-21 is that a finding is judged by whether it turns a gate, false passes first.
- **The label is the only thing that tells.** WEC Energy tags its fuel as a cost of goods and services sold and calls it "Cost of sales"; Southern calls it "Fuel" and "Purchased power" under its own tags. A check by tag or by the cost's name alone finds one and not the other. The line beside it is called operation and maintenance at both.
- **60% is where the lines read stop being the smaller part.** Berkshire Hathaway is at 52%, the utilities at 34% to 57%. Above it a list of costs by nature would rarely be answered "not printed".
- **The agent decides, as for every doubt.** The check cannot say that Corpay's "Processing expenses" are its cost of revenue and Starbucks' "Product and distribution costs" are half of one. It asks.

## What it costs

- **About 65 companies are asked once**, at 2 to 5 cents a case. Many answers are "right as loaded": an oil and gas producer's production lines, a telephone company's cost of services and of equipment read by part.
- **A check that reads words can be fooled by words.** A company that calls its fuel "Cost of sales" and prints no line of operation and maintenance, with a cost above 60% of its costs, is not raised. A company whose label is missing from a report is raised and answered "right as loaded".
- **Decision 4 fails every utility at gate 3.** A utility with an operating margin above 35% would pass; none of the 407 has one.

## Consequences

- **Raised at 68 companies** of the 407 with the rows of the run `issue-3-b`: 29 by a line of costs by their nature, 39 by a cost not read from the company's own cost of sales. Seven more by decision 6.
- **The agent answered all of them** in the runs `issue-4-pilot`, `issue-4-a`, `issue-4-b` and `issue-4-d`: "not printed" at 26, rows at 20, "right as loaded" at 21.
- **Every utility is read by its operating margin**: the 26 are 22 utilities and power producers, three pipelines (Kinder Morgan, ONEOK, Williams) and Comcast, a cable company that lists programming beside "Other operating and administrative". Cheniere, which liquefies gas, was first given its operation and maintenance as a cost beside its cost of sales; a blind reader read it as a pipeline, prompt 19 names a company that liquefies, processes or stores gas, and asked again it is "not printed" too: 27 in all.
- **Gate 3 turns from pass to fail at 27 companies** and at none the other way: 21 utilities and power producers, Kinder Morgan and Cheniere, whose operating margins are 13% to 32%, and Comcast (70% to an operating margin of 15%), Starbucks (68% to 22%, with its store operating expenses), Chevron (46% to 32%, with its operating expenses) and Targa (42% to 34%). Atmos Energy and Williams pass on an operating margin of 37%.
- **Berkshire Hathaway's gross margin is 37% where it was 55%, and still passes gate 3.** Its cost now holds its insurance losses, its policy benefits and its cost of leasing beside its cost of sales: 229 billion of 371 in 2025, the amount a blind reader gave. The railroad's and the utilities' lines, which hold all the operating expenses of those businesses, are left out as mixed lines; with them the margin would be about 29%. The pilot's answer had counted the railroad's line and not the utilities'; prompt 18 says that every such line is left out alike. It is an investment holding company, which the author has yet to look at.
- **Two false steps were found by the sample and mended.** International Paper's "Taxes other than payroll and income taxes" counted as a line of staff, and the agent answered by adding its distribution expenses to its cost of products sold: the words "taxes other than" are now no such line, and that answer was set aside. Coeur Mining's cost was read with a part of its cost tag that is its exploration line, 985 million where the statement prints 898: prompt 18 says that parts add up to the printed line, and the case was asked again.
- **Two more readings were settled by prompt 19**, after a blind reader differed: PayPal's cost of revenue holds its customer support and operations beside its transaction expense and losses (19,411 million in 2025, a gross margin of 41% where it was 50%), and Corpay's of 2016 and 2017 holds the merchant commissions it later took off its revenue (543 million in 2017). A second reader, given the same words, read both so.
- **Tests**: `tests/unit/poc/test_poc_checks.py`, `tests/unit/poc/test_poc_filings.py`, `tests/regression/test_poc_figures_nothing_raised.py`.
