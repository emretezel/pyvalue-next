# ADR 0118: A working-capital line outside the statement's own changes is a doubt

- Status: Accepted. Decided by Claude on 2026-12-24, under the goal the author set on 2026-12-23 and without a question to the author; the author has not read this record.
- Date: 2026-12-24
- Adds one case to the doubt `off_statement` of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md), and three words to what [ADR 0085](0085-working-capital-added-is-read-from-the-cash-flow-statement.md) leaves out of working capital.
- Follows the third sample of the run on every US company: `docs/poc-agent.md`, "Every company read once".

## Context

Working capital added is every line of a report's own sum of operating cash flow whose tag begins `IncreaseDecrease` (ADR 0086). A company gives such a tag to lines that are no change in working capital, and prints them among its adjustments:

| Company, 2025, in millions | Line | Loaded | Without the line |
|---|---|---|---|
| Carvana | "Tax receivable agreement expense", 2,200, under a tag of its own | -1,720 | 480, as a blind reader read it |
| PayPal | Loans originated for sale, 36,730, under a tag of its own | 37,794 | 1,064 |
| Howmet | Share-based compensation, 73 | 25 | 98 |

The figure feeds owner earnings, which the price gate and the growth gate read. The third sample found Carvana's; the other two were found by looking for the same shape.

Most cash-flow statements print the changes in operating assets and liabilities under a heading of their own, whose tag begins `IncreaseDecrease` and ends `Abstract`. 47 of the 406 companies take a line from outside it. Code cannot tell which of those are wrong: General Dynamics prints a true change, "other, net", apart from the heading.

## Decision

| # | Decision |
|---|---|
| 1 | **Three words more are left out of working capital**, whatever the tag's vocabulary: `FinancingReceivable`, `TaxReceivableAgreement`, `ShareBasedCompensation` |
| 2 | **Working capital added is a doubt, `off_statement`, in a fiscal year where it takes lines the cash-flow statement prints outside its own heading of changes, and those lines together are a twentieth of the figure or more.** A remainder, under a tag that begins `IncreaseDecreaseInOther`, is not such a line |
| 3 | **The agent leaves out a charge of the period and lending, and keeps a change in an operating asset or liability that is merely printed apart** (prompt 25) |

## Why

- **A check and not a rule of the load.** Reading only the lines under the heading would drop true changes at the companies that print them apart. The author's rule of 2026-12-19: catch the wrong amount after the load, and let the agent decide.
- **The three words are of kinds ADR 0085 already leaves out**: lending, and a charge without cash.
- **A twentieth** is the trial's tolerance.

## What it costs

- **41 cases once**, most of them "right as loaded": pension contributions, regulatory assets, income taxes payable.
- **A statement without such a heading is not looked at.** A wrong line there is found only by a reading of the pages.

## Consequences

- **The three words** moved the working capital of five companies in 28 periods: PayPal's of 2025 is 1,064 million where it was 37,794, Carvana's 480 where it was -1,720, Howmet's 98 where it was 25, and Boeing's and Vertiv's customer financing and tax receivable agreement lines went.
- **The run `issue-4-k`** asked the 41 companies, USD 0.99. 16 ended "right as loaded". 25 gave rows that leave out a charge added back: a pension expense (ADP, AT&T, Altria, TJX), a reserve or a provision (Genuine Parts, HP, PPG, S&P Global, UPS, FirstEnergy, Freeport-McMoRan, Vistra, Sempra), a change in value (Darden, MercadoLibre, Mondelez), the settlement of a hedge (KLA, Cintas), the amortisation of a leased asset (Adobe, AppLovin). 134 yearly amounts moved at 29 companies, and no gate's readiness changed (`data/poc/all-us-adr-0118/`).
- **A blind reader read one moved year at each of the 29** (`docs/readings/poc-working-capital-29.csv`). 18 agree outright and six with the reader's second reading. The other five, and the six, differ on two questions this record does not answer, which are the author's: whether a contribution to a pension plan that the statement prints among its changes is working capital (Howmet 290, AT&T 822, Altria 531), and whether a line "other" counts by where the statement prints it or by its tag (RTX 867 printed after the section and counted; PPG 195 printed inside it and not read).
- **Fourteen of the 29 had to be read twice**: the first readers were given the year's own report, and the amount rests on a newer one that states the year again. ADP's fiscal 2018 is 92.5 million in its own report and 1,041.5 in the report of 2020, after a change of accounting rules, which is what is loaded.
