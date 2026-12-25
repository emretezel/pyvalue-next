# ADR 0134: Income taxes under a name without the word are left out too

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. It carries the author's rule of ADR 0123 to names the rule's words did not reach.
- Refines decisions 2 and 3 of ADR 0123.

## Context

A second random sample of 60 company-years of working capital added, two at each of 30 more companies no reader had read, found no figure wrong by the rules as they stood: 57 agreed outright (`docs/readings/poc-working-capital-random-second-60.csv`). One reader's doubt showed a kind the rules' words missed. Moody's prints "Unrecognized tax positions and other non-current tax liabilities" in its section of changes, and the figure counted it: 184 million of 413 in 2021.

The author's rule leaves income taxes out of working capital, and the example it was chosen on is RTX's line of 2017, the tax act's one-time tax on earnings held abroad, owed over eight years (ADR 0123). The load and the page reader told an income-tax line by the words "income tax" and "deferred tax". Three kinds of income tax are printed without them:

| Company | The line | Example | Was | Is |
|---|---|---|---|---|
| Amgen | "Long-term tax liabilities": the one-time tax | 2017 | -7,387 | -706 |
| Booking | "Long-term U.S. transition tax liability" | 2017 | -1,578 | -328 |
| Mastercard | "Long-term taxes payable", under a standard tag for accrued taxes | 2017 | 169 | 746 |
| Moody's | "Unrecognized tax positions and other non-current tax liabilities" | 2021 | 413 | 229 |

## Decision

| # | Decision |
|---|---|
| 1 | **The one-time transition tax, unrecognized or uncertain tax positions, and long-term or non-current tax liabilities are income taxes**, and a line that names one of them and no other balance is never working capital added |
| 2 | **The load leaves such a line out by its tag's words** (`TransitionTax`, `UnrecognizedTax`, `UncertainTax`, `NoncurrentTaxLiabilit`), and the page reader by the page's name, so that a line under a standard tag of another kind is raised for the agent, as ADR 0123 has it |
| 3 | **"Accrued taxes" and "Taxes payable" stay as they are**: counted, unless the company's own tag says income taxes. At a utility they are mostly property and other taxes |

## Alternatives considered

- **Leave every line that names a tax out.** Rejected: the author chose income taxes, and a utility's accrued property taxes are working capital.
- **Put the question to the author.** Not done: the lines are the kind the author's choice was made on.

## Consequences

- **36 amounts of working capital added moved at five companies**, 33 yearly and three of the newest twelve months (`data/poc/all-us-adr-0134/` against `all-us-adr-0133/`): Amgen 11 years, Moody's 11, Mastercard 9, Booking's 2017 and PPL's 2013. 30 of the years are among the ten a gate reads. No gate's readiness changed: 4,942 of 5,278, and 18 doubts asked.
- **Mastercard's line stood under a standard tag**, so the check raised six years and the agent took the line out (run `issue-4-ah`: one case, kept, two rows, USD 0.05; the ledger stands at USD 47.33 of 60).
- **Five of the moved years were read by blind readers** (`docs/readings/poc-working-capital-tax-names-5.csv`): Amgen's 2017 and 2024, Booking's 2017 and Mastercard's 2017 and 2024 agree outright.
- **Held against the new state, the second 60 are 55 that agree outright, four by the second reading and one that differs.** Moody's two are the line of this record, which their reader counted. Bloom Energy's is a customer financing receivable its reader counted, which is lending. Expedia's 2016 and Public Service Enterprise Group's 2025 are tax lines the company files as income taxes and the page names more widely, which stay out by the tag (ADR 0123, decision 2).
- **eBay's "Income taxes payable and other tax liabilities" stays counted**: it names other taxes too, as Chevron's "Income and other taxes payable" does.
