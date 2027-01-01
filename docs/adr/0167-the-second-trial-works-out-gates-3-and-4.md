# ADR 0167: The second trial works out gates 3 and 4

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2027-01-01
- **Decided by**: The author for decision 2, asked on 2027-01-01, and for the standing rule of decision 11. The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Adds two gates to those of [ADR 0150](0150-the-second-trial-works-out-gates-1-2-and-13.md), [ADR 0154](0154-the-second-trial-works-out-gate-5.md), [ADR 0156](0156-the-second-trial-works-out-gate-10.md), [ADR 0158](0158-the-second-trial-works-out-gates-6-and-7.md), [ADR 0160](0160-the-second-trial-works-out-gate-8.md) and [ADR 0163](0163-the-second-trial-works-out-gate-9.md), and takes their rules for the arithmetic and for a period that is joined by its days.
- Goes with: [ADR 0165](0165-the-second-trial-reads-cost-of-revenue.md), which read the one figure the gates lacked and left open what they read of it; [ADR 0166](0166-a-franchisors-franchise-and-advertising-expenses-are-a-cost-of-revenue.md), by which Yum! Brands is asked again; [ADR 0162](0162-a-gate-reads-no-figure-of-an-answer-that-was-not-kept.md), by which a refused answer gives the gates no amount.
- Carries over, for the second trial: [ADR 0083](0083-a-company-that-sells-nothing-at-a-cost-is-read-by-its-operating-margin.md) and [ADR 0100](0100-the-gross-margin-gates-read-the-operating-margin-where-some-years-print-no-gross-profit.md).

## Context

Gate 3 of the screen, `gross_margin`, asks whether a company can charge well above what its goods cost (`docs/qarp-screen.md`): gross profit over revenue, of the trailing twelve months, at least 35%. Gate 4, `gross_margin_steadiness`, asks whether that margin is steady: the spread of the yearly gross margins of ten fiscal years, at most 7 points. A company that sells nothing at a cost is read by its operating margin against the same limits (ADR 0083). The second trial reads revenue (ADR 0153), operating profit (ADR 0145) and, since ADR 0165, cost of revenue, whose answer is 'none' where no gross profit can be read. The gates were not built.

Measured on 2027-01-01, with no request and nothing written, from the runs `rev-2`, `rev-added-1`, `cor-picked-1`, `cor-drawn-1` and `op-5`:

| What | Found |
|---|---|
| Revenue | 30 companies, each with ten fiscal years or as many as it has, and its newest twelve months |
| Cost of revenue | 25 answers kept, with Coeur Mining's refused when judged again (ADR 0165). 19 have amounts for every period and Yum! Brands' are to be asked again (ADR 0166); four are 'none' in every period: Sempra, HCA Healthcare, Berkshire Hathaway and FedEx; Revolution Medicines is 'none' in its eight fiscal years and prints a cost of sales in its two newest quarters |
| No kept answer | Five: Caterpillar and Coeur Mining refused, Blackstone 'cannot_tell', PulteGroup and Intuit not given |
| A 'none' period in a run's file | Written with the state `none` and the amount 0. Code makes no twelve months of quarters without an amount, so a 'none' company has no row of twelve months |
| Operating profit | 22 companies (`op-5`). Of the 'none' companies, Sempra and HCA Healthcare are among them; Berkshire Hathaway, FedEx and Revolution Medicines are not |
| Gate 3 on the 19, counted by hand | 13 pass. Six fail: Ford 8.38%, HP 19.16%, UnitedHealth 19.84%, PACCAR 20.15%, Kroger 22.46% and Chevron 30.28% |
| Gate 4 on the 19 | 18 pass, the widest spread Altria's 5.66 points. Airbnb has seven fiscal years |
| The two read by their operating margin | Sempra 23.33% and HCA Healthcare 15.48% fail gate 3; their spreads, 4.38 and 1.67 points, pass gate 4 |
| The four companies that pass gates 1, 2, 5, 6, 7, 8, 9, 10 and 13 | Monster Beverage (55.26%, 4.22), ADP (46.60%, 1.79) and PayPal (40.55%, 3.10) pass both. Intuit has no answer |
| The legacy screen's spread (`gm_10y_std`) | The population standard deviation of ten fiscal years that follow one another |
| S&P Global, whose blind reader says 'none' where the run reads a cost (ADR 0165) | Passes both gates either way: 71.12% and 2.17 points by its gross margin, 48.71% and 6.82 points by its operating margin |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The gross margin of a period is its revenue (ADR 0153) less its cost of revenue (ADR 0165), over its revenue. Gate 3 passes where that of the newest twelve months is at least 35%. Gate 4 passes where the spread of the ten newest fiscal years is at most 7 points** | Claude, from `docs/qarp-screen.md` and the legacy screen's `gross_margin_ttm` and `gm_10y_std` |
| 2 | **Intuit is asked for its cost of revenue before the gates are worked out; nobody else is.** PulteGroup, Caterpillar, Coeur Mining and Blackstone stay without a kept answer, and no operating profit is asked of Berkshire Hathaway or FedEx | The author, 2027-01-01, asked between this, all five, the five with the two operating profits, and nobody |
| 3 | **The spread is the population standard deviation**, in points of margin. It is held against the limit exactly, as a variance against the square of 7 points, and written with two decimals | Claude, as the legacy screen |
| 4 | **A period answered 'none' is read by its operating margin** (ADR 0145 over ADR 0153), against the same limit (ADR 0083). The gate reads the state of the answer, never its amount of 0 | ADR 0083, the author's; how the file is read is Claude's |
| 5 | **A gate never mixes the two margins**: where one period a gate reads is 'none', it reads the operating margin for every one of them (ADR 0100). Each gate by itself | Claude: ADR 0100 was Claude's. Only Revolution Medicines has both kinds of period |
| 6 | **The twelve months are 'none' where a quarter of the cost that ends inside them is.** A twelve months with a cost in some quarters and 'none' in others has no gross profit | Claude: code makes no twelve months of such quarters |
| 7 | **Revenue of zero or below: the period has no margin. Gate 3 fails on such twelve months, and gate 4 on such a year**, as gate 5 (ADR 0154) | Claude. No company of the 30 turns on it |
| 8 | **A company with fewer than ten fiscal years that follow one another has no verdict on gate 4** | The author's rule of ADR 0156 |
| 9 | **A missing amount leaves a gate not worked out**, and the reason names it: the cost of a refused answer (ADR 0162) or of a company not asked, the operating profit of a 'none' company outside its 22, twelve months that could not be made. One year without a margin among the ten leaves gate 4 not worked out, as gate 7: a spread cannot be told with a year not known. The newest fiscal year in the twelve months' place (ADR 0092) is not built | Claude, as ADR 0158 and ADR 0163 |
| 10 | **The periods are those of revenue**, joined to the cost and to the operating profit by company and last day; an amount of other days is not the period's and is missing. **The arithmetic is exact**: fractions of whole amounts | As ADR 0154 and ADR 0160. Revenue, not operating profit, gives the periods: a company needs no operating profit for its gross margin |
| 11 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

### Gate 3 on a small example

| Company | Cost answer | Revenue | Cost | Operating profit | Gate 3 |
|---|---|---|---|---|---|
| A | amounts | 100 | 60 | 20 | Passes: 40.00%, the gross margin |
| B | amounts | 100 | 70 | 20 | Fails: 30.00% |
| C | 'none' | 100 | | 40 | Passes: 40.00%, the operating margin |
| D | 'none' | 100 | | 20 | Fails: 20.00%, the operating margin |
| E | 'none' | 100 | | not read | Not worked out: operating profit is missing |
| F | refused, or not asked | 100 | | 20 | Not worked out: cost of revenue is missing |
| G | amounts | 0 | 10 | -10 | Fails: no revenue |

### Gate 4 on a small example

Three years are shown where the gate reads ten.

| Yearly margins | Gate 4 |
|---|---|
| 38%, 40%, 42% | Passes: a spread of 1.63 points |
| 30%, 40%, 50% | Fails: 8.16 points |
| Two years with a cost, one year 'none' | The operating margin is read for all three |
| Fewer than ten years | Not worked out: young |
| One year without an amount | Not worked out |
| One year without revenue | Fails |

### The verdicts and what a file says

The verdicts are those of ADR 0150: `passes`, `fails`, `not_worked_out`. One row a company and gate in `gates.csv`, after the row of gate 2, in the screen's order. The value of gate 3 is the margin as a percentage with two decimals; that of gate 4 the spread in points with two decimals. The reason names the twelve months by their last day, and says where the operating margin was read.

`gross_margins.csv`, beside `margins.csv`, holds one row a fiscal year and one for the newest twelve months of each company of revenue: the revenue, the cost of revenue or that it is 'none', the operating profit, both margins where they can be made, and which of the two a gate reads of the period.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2027-01-01 |
| 2 | What every gate shares is moved out of `pyvalue.poc2.gates` into `pyvalue.poc2.gate_parts`, and gate 5 into `pyvalue.poc2.margin_gates`, where gates 3 and 4 join it; the rule of a margin's division is one function. The command on the runs of `gates-30-service` writes the same bytes before and after | Done on 2027-01-01: the seven files of `gates-30-service` are the same bytes after the move. `gates.py` went from 862 lines to 696 with gate 5 out and gates 3 and 4 in the new module; gate 5's tests moved with it |
| 3 | `pyvalue.poc2.gross_margin`: the two margins of a period or the reason it has none, the three figures of three runs joined, and the file | Done on 2027-01-01, 24 tests |
| 4 | Gates 3 and 4 in `pyvalue.poc2.margin_gates`, beside gate 5, and in `gates_of` | Done on 2027-01-01: every row of the two examples above is a test, with seven properties of the two gates |
| 5 | The command `pyvalue poc2 gates` takes the run cost of revenue is taken from, and writes `gross_margins.csv` | Done on 2027-01-01: `--cost-of-revenue-run`, `data/poc2/worked/<name>/gross_margins.csv` beside the other files, the same bytes when run twice |
| 6 | The runs: `rev-3`, the 30 saved answers on revenue replayed; `cor-1`, the saved answers on cost of revenue replayed, with Yum! Brands (ADR 0166) and Intuit asked. They stop at USD 0.80 above the ledger | Done on 2027-01-01. `rev-3`: 30 answers replayed and kept, no request, the 1,580 rows of `rev-2` and `rev-added-1`. `cor-1`: 27 answers replayed, Yum! Brands and Intuit asked and both kept, PulteGroup not named; 26 kept, Caterpillar and Coeur Mining refused, Blackstone 'cannot_tell'. USD 0.41 in ten requests; the ledger stands at USD 49.58 of 55 |
| 7 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2027-01-01, in `data/poc2/worked/gates-30-gross/`: the verdicts and the values are those counted by hand. Gate 3: 15 pass, 8 fail, 7 not worked out. Gate 4: 22 pass, none fails, 8 not worked out. Intuit passes at 80.63% and 1.73 points, Yum! Brands at 44.70% and 2.20. The rows of the other nine gates and the five other files are the same as in `gates-30-service`. No verdict of a kept answer changes with a blind reading in the run's place. The first trial's figures give the same two verdicts at 23 of 30. Deere, 36.42%, and Kimberly-Clark, 36.48%, pass gate 3 within 5% of its limit. Four companies pass all eleven gates: PayPal, ADP, Monster Beverage and Intuit |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author:

| What | Why |
|---|---|
| Where a figure is missing beside a revenue of zero or below, the gate says what is missing, and is not worked out | The one rule of a margin's division, `margins.margin_of`, says a missing amount first, as it did for gate 5 (ADR 0154). No company of the 30 has such a period |
| A year without revenue fails gate 4 also where another of the ten years lacks an amount | Decision 7: it is sure whatever the other years hold, as in gate 5 |
| A period answered 'none' is told by its row's state also where the row has no first day | A run writes a 'none' period with its last day alone |
| In `gross_margins.csv` the cost of a 'none' period is written `none`, and a column says which margin is read of the period by itself | An empty cell would read as a missing amount. Which margin a gate reads is the gate's, and is in the reason of its row |
| The value of gate 4 is rounded to two decimals, and the verdict is not taken from it | A spread of 7.0005 points is written `7.00` and fails |
| A company met in the revenue alone gets gates 3 and 4, after the companies of the other figures | As each figure's companies before it (ADR 0156, decision 5). The 30 of revenue are all among the 32 the gates already had |
| The folder the command writes is `gates-30-gross` | As `gates-30-service`: the companies are the same 32, and gates 3 and 4 add two rows to 30 of them |
| Intuit's answer leaves "Amortization of acquired technology" out of its cost of revenue | Not a change of code: found by the measure. Its statement prints the line with its two cost lines under "Cost of revenue", and the blind reader counts it. The cost is 4% lower by the run, inside the 5% the readings agree within, and the first trial read the same lines. Gate 3 is 80.63% by the run and about 79.7% with the line |

## How it is measured

The sample is the 30 companies of cost of revenue. The ledger stands at USD 49.18 of 55 before the runs, which stop at USD 49.98.

| Measure | Against |
|---|---|
| The verdicts and the values of gates 3 and 4 | The count made by hand before the code, in the context above |
| The rows of gates 1, 2, 5 to 10 and 13, and the files of the returns, the margins, the conversions, the leverage and the interest cover | Those of `data/poc2/worked/gates-30-service/`: the same for the companies in both |
| Intuit's new answer, and Yum! Brands' | Their blind readings, and the first trial's fiscal years |
| The blind readings of cost of revenue that fall on the twelve months | The run's amounts, and each verdict that changes with a reading in their place |
| The same code on the first trial's figures of the same 30 | The verdicts, each difference named |
| The verdicts that rest on a value within 5% of a limit | Named |
| The command run twice | The same bytes |

## Alternatives considered

| Alternative | Why not |
|---|---|
| All five companies without a kept answer asked | The author's choice went the other way: only Intuit's place on the shortlist waits on its answer |
| The operating profit of Berkshire Hathaway and FedEx asked | The author's choice went the other way |
| The sample standard deviation | The legacy screen's is the population's, and the limit of 7 points was set on it. S&P Global's operating margin, 6.82 points, would be 7.19 |
| A gross margin in the years that have one and the operating margin in the others | A spread of two measures says nothing (ADR 0100) |
| A twelve months' row with the state `none` written by the run | It would change the file of every figure for what one reader needs; the quarters already say it |
| The periods of operating profit, as for gate 5 | Eight of the 30 companies have no operating profit, and a gross margin needs none |
| A gate 4 that fails on the years it has where one is missing | A year not known can move a spread to either side of the limit |

## Not decided here

- Whether PulteGroup, Caterpillar, Coeur Mining and Blackstone are asked for their cost of revenue, and Berkshire Hathaway, FedEx and Revolution Medicines for their operating profit.
- Whether S&P Global has a cost of revenue (ADR 0165). No verdict turns on it.
- Gates 3 and 4 where no twelve months can be made: the newest fiscal year in their place (ADR 0092).
- Whether a lending arm's depreciation of what it leases is a cost of revenue (ADR 0165).
