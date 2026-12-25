# ADR 0133: A section line the sum lacks is asked for, and a retirement plan's line under another word is left out

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. Decision 2 carries the author's rule of ADR 0119 to two more wordings.
- Refines ADR 0119 and decision 3 of ADR 0132.

## Context

ADR 0132's faults stood in years the check holds against a page, which no reader had read. So 60 company-years of working capital added were drawn at random, two at each of 30 companies no reader had read, and each was given to a blind reader (`docs/readings/poc-working-capital-random-60.csv`). 53 agreed outright. Two were wrong by the rules:

| Company and year | Loaded | By the page | Why |
|---|---|---|---|
| Exelon, 2020 | 3,689 | 4,338 | "Regulatory assets and liabilities, net" of 649 million stands in the section of changes on the page. The report's own sum of operating cash flow does not add it, and the check asked only for a line the sum adds |
| IBM, 2020 | -8,249 | -7,313 | "Retirement related" of 936 million is counted, in each of ten years. A pension or benefit plan's lines are never working capital (ADR 0119), and neither the tag's words nor the page's named this one |

The check passes over a section line the sum does not add because such a line is most often a part of the line above it: Super Micro prints its balances with related parties so, ten lines in two years, and its sum adds up without them. Exelon's sum does not: it lacks exactly 649 million of its total.

## Decision

| # | Decision |
|---|---|
| 1 | **A section line the report's own sum does not add is asked for where the sum does not add up without it**: where such lines, each added or taken away, make up what the sum lacks of its stated total. Where the sum adds up, they are parts and are passed over, as before |
| 2 | **"Retirement related" and "Retirement benefits" are a pension or benefit plan's lines**, by the tag's words (`RetirementRelated`, `RetirementBenefit`) and by the page's. An obligation to retire an asset is not |

## Alternatives considered

- **Ask for every section line beside the sum.** Rejected: Super Micro's ten would be asked for, each a part of a line the figure reads.
- **Leave "Retirement related" counted.** Rejected: it is IBM's pension and other retirement plans, which the author's rule leaves out.

## Consequences

- **21 amounts of working capital added moved at four companies**, 20 yearly and one of the newest twelve months (`data/poc/all-us-adr-0133/` against `all-us-adr-0132/`): IBM 13 years, of which the ten a gate reads, and its twelve months; Deere 3, all older than the ten years; Avery Dennison 3, of which 2016 is read, 53.7 million where 125.5 was; Exelon's 2020, 4,338 million, by the agent's row (run `issue-4-ag`: one case, kept, USD 0.02; the ledger stands at USD 47.27 of 60). No gate's readiness changed: 4,942 of 5,278, and 18 doubts asked.
- **A survey of the 406 found no other line of the first kind**: Exelon's is the one section line a sum lacks.
- **Four of the moved years were read by blind readers** (`docs/readings/poc-working-capital-plan-lines-4.csv`): IBM's 2018, 2022 and 2024 and Avery Dennison's 2016 agree outright.
- **Held against the new state, the random 60 are 53 that agree outright, four by the second reading and three that differ.** Each of the seven is a plan's line the reader counted: FedEx, NiSource and Dominion Energy twice each, and IBM's 2020. The readers' brief said "a contribution to a pension or benefit plan" and now says any line of such a plan.
- **IBM's "Receivables (including financing receivables)" is counted whole.** Its reader took the lending inside it for a doubt, 4.3 billion of the line in 2020 by the report's discussion, which rounds it to a tenth of a billion. No tagged line states it, so no row can take it out as ADR 0128 does at General Motors.
