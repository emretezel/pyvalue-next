# ADR 0110: A debt total beside large liabilities held for sale is a doubt

- Status: Accepted. Decided by Claude on 2026-12-24, under the goal the author set on 2026-12-23 and without a question to the author; the author has not read this record.
- Date: 2026-12-24
- Adds a thirteenth kind of problem, `debt_held_for_sale`, to the check of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md), the eighth doubt.
- Follows the first random sample of the run on every US company: `docs/poc-agent.md`, "The figures that were wrong and not raised".

## Context

The debt total is the balance sheet's debt lines: short-term plus long-term debt. A company that is selling a business moves that business's liabilities, its borrowings among them, to one line, liabilities held for sale. The random sample found the one such case among its 60 figures:

| Company, end of 2025 | The debt lines | Inside liabilities held for sale | A blind reader's debt |
|---|---|---|---|
| Sempra | 35,021 million | 8,155 of debt, in a line of 11,704 | 41,883, without 1,293 of finance leases |

A debt that is too low passes the leverage gate and raises a return on capital. Nothing asked about it: the figure was there and was what the debt lines print.

Code cannot see what the line holds. Mostly it is payables, accruals and deferred taxes; only the note on the business says.

## Decision

| # | Decision |
|---|---|
| 1 | **The debt total is a doubt of its own kind, `debt_held_for_sale`, on a day where the balance sheet prints liabilities held for sale of a fifth of it or more.** The line is told by its tag's name: the liabilities of a disposal group, or liabilities held for sale. Judged for the ten newest fiscal years and the newest balance sheet, in the reports the debt total rests on |
| 2 | **"Right as loaded" settles it**, where the line holds no borrowings. So does a row of the agent that reads the debt total on the day: the agent has then named the lines |
| 3 | **Where the note lists borrowings among the liabilities held for sale, the agent's row for the debt total names the balance sheet's own debt lines and the note's** (prompt 21) |
| 4 | **A row for this doubt holds for the day the doubt names and no other.** Code refuses a row for the debt total that covers another day, where the case holds this doubt alone (prompt 23) |

## Why

- **"All borrowings" is the figure's meaning**, and a business that is still the company's on the day still owes them. The assets held for sale are in total assets and the business's equity in equity, so capital without its debt is short.
- **It is the direction that lets a company through wrongly.** The author's rule of 2026-12-21: false passes first.
- **A fifth, not a twentieth.** A business's borrowings are seldom more than a quarter of its liabilities, so under a fifth of the debt total what is inside the line would move the total by less than the trial's 5%. At a twentieth the check raised 72 of the 407 companies, at a fifth 36.

## What it costs

- **About 36 cases once**, most of them "right as loaded".
- **Whether leverage should count such debt is a question for the metric.** Where the business's profit has moved to discontinued operations, its debt sits against no operating profit the gate reads. `docs/metric-design-notes.md` has the note; this record makes the figure "all borrowings" and leaves that to the metric.
- **A note's debt line the page gives no tag cannot be added by a row**: a page amount stands only where the tagged data gives the figure nothing. Such a case ends as "cannot tell", for a person.

## Consequences

- **The run `issue-4-g`** asked the 36 cases, USD 0.50. 13 ended "right as loaded". 23 gave rows, and the debt total moved on 31 days at 22 companies: Sempra's is 43,176 million at the end of 2025, PPL's 24,789 at the end of 2020 where it was 15,857, DuPont's 40,464 at the end of 2018 where it was 12,639.
- **A blind reader read all 35 year-ends that moved** (`docs/readings/poc-debt-lines-37.csv`). 31 agreed. The four that did not were one company: asked about the end of 2017, the agent had given EQT a second row "from 2018" with one more tag, a credit facility that the debt of six later years already held.
- **So a row for this doubt holds for the days the doubt names, and code refuses one that goes on** (decision 4, added after that reading): one row for each day, with that day as its first and its last. EQT's year of 2018, which the second row had mended by chance, became the check of [ADR 0113](0113-a-balance-read-from-a-note-past-the-balance-sheets-lines-is-a-doubt.md).
- **With EQT's row taken out and its case asked again, all 35 agree.** One reading is the reader's second: Liberty Media's, whose first reading was the column of the Formula One tracking group and not the company's.
