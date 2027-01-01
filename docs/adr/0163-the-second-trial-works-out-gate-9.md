# ADR 0163: The second trial works out gate 9

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2027-01-01
- **Decided by**: The author for decision 2, asked on 2027-01-01 on a small example, and for the standing rule of decision 9. The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Adds one gate to those of [ADR 0150](0150-the-second-trial-works-out-gates-1-2-and-13.md), [ADR 0154](0154-the-second-trial-works-out-gate-5.md), [ADR 0156](0156-the-second-trial-works-out-gate-10.md), [ADR 0158](0158-the-second-trial-works-out-gates-6-and-7.md) and [ADR 0160](0160-the-second-trial-works-out-gate-8.md), and takes their rules for the arithmetic and for a period that is joined by its days.
- Goes with: [ADR 0161](0161-the-second-trial-reads-interest-expense.md), which read the one figure the gate lacked and left open what the gate reads for a company without an interest amount, and whether a company without net debt is spared its interest; [ADR 0162](0162-a-gate-reads-no-figure-of-an-answer-that-was-not-kept.md), by which a refused answer gives the gate no amount.

## Context

Gate 9 of the screen, `debt_service`, asks whether a company can pay its interest with room to spare (`docs/qarp-screen.md`): operating profit divided by interest expense, of the trailing twelve months, at least 6. A company whose gate 8 is at most 1.5 passes without its interest being read. The second trial reads operating profit (ADR 0145) and, since ADR 0161, interest expense, and works out gate 8 (ADR 0160). The gate was not built.

Measured on 2027-01-01, with no request and nothing written:

| What | Found |
|---|---|
| The companies gate 8 is worked out on | 22: those of operating profit (the run `op-5`), each with its twelve months |
| Interest expense | The run `ie-1`: 23 answers, 21 kept, Ford's and Monster Beverage's refused. The twelve months have an amount at 20 companies; Monster Beverage, Airbnb and Apple have no row of twelve months. Apple is not among gate 8's 22 |
| Gate 8 at most 1.5 | 12 of the 22: PayPal, ADP, Amazon, HP, CoStar Group, PulteGroup, Intuit, PACCAR, Insulet, Coherent, S&P Global and Chevron |
| No net debt | Three: Monster Beverage, Airbnb and Coeur Mining. Each has earnings above zero |
| Gate 8 above 1.5 | Seven: Deere, Ford, McDonald's, Kroger, Caterpillar, Sempra and HCA Healthcare. Each has the twelve months of interest expense on the same days as its operating profit; Ford's is of a refused answer |
| Gate 9 on the 22, counted by hand | 18 pass: the 12, the three without net debt, and McDonald's 8.02, Caterpillar 7.25 and Kroger 6.80. Three fail: HCA Healthcare 5.16, Deere 3.25 and Sempra 2.19. Ford is not worked out |
| The four companies that pass gates 1, 2, 5, 6, 7, 8, 10 and 13 | All four pass gate 9: ADP, Intuit and PayPal by their gate 8, Monster Beverage without net debt |
| The first trial's rule for sparing (`pyvalue.poc.cases`) | Net debt at most 1.5 times the earnings, and the earnings above zero: a company without net debt is spared where it earns something, and not where it does not. Eight of the first trial's 406 companies have no net debt and no earnings (ADR 0160), and each fails gate 10 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The interest cover of a company is the operating profit of its newest twelve months (ADR 0145) divided by their interest expense (ADR 0161). Gate 9 passes where the cover is at least 6**, and passes a company whose leverage (ADR 0160) is at most 1.5 without reading its interest | Claude, from `docs/qarp-screen.md` and the legacy screen's `interest_coverage` and `SPARING_LEVERAGE` |
| 2 | **A company with no net debt passes gate 9 whatever it earns, and its interest is not read** | The author, 2027-01-01, on companies E and F of the example below, asked between this, the first trial's rule (F's interest is read) and reading the interest always |
| 3 | **Where the interest expense is zero, the gate passes and nothing is divided**: the company has no debt service. The figure is never below zero (ADR 0161) | `docs/qarp-screen.md`, ADR 0076 |
| 4 | **An operating profit of zero or below beside an interest above zero is divided as any other**, and the cover, zero or below, fails | Claude. The ratio has its plain meaning: nothing was earned to pay the interest with |
| 5 | **Where the company is not spared and its interest has no amount, the gate is not worked out**, and names what is missing: a company that owes money and prints no interest, or one whose answer was refused (ADR 0162). The non-operating line in the interest's place (ADR 0076) is not built | Claude. No company of the 22 needs it: Airbnb, the one that prints none, has no net debt |
| 6 | **Where gate 8's leverage is itself missing, a cover of 6 or more still passes; a cover below 6 leaves the gate not worked out.** A company with net debt and no earnings (ADR 0160, decision 3) is not spared, and its cover is read | Claude, as ADR 0150: a gate says only what is certain. The leverage that is not known might have spared the company |
| 7 | **The periods are the twelve months of operating profit**, joined to interest expense by company and last day; an interest of other days is not the period's and is missing. The leverage is that of the same twelve months | As ADR 0160, decision 5 |
| 8 | **The arithmetic is exact**: fractions of whole amounts, held against the limits as fractions, written as a ratio with two decimals | As ADR 0150, decision 8 |
| 9 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

### Decisions 1 to 5 on a small example

| Company | Gate 8 | Operating profit | Interest | Gate 9 |
|---|---|---|---|---|
| A | 0.80 | 30 | 10 | Passes: spared, the interest is not read |
| B | 2.00 | 70 | 10 | Passes: 7.00 |
| C | 2.00 | 30 | 10 | Fails: 3.00 |
| D | 2.00 | 30 | the answer was refused | Not worked out: interest expense is missing |
| E | no net debt | 30 | 10 | Passes: spared |
| F | no net debt | -20 | 10 | Passes: spared |
| G | 2.00 | 30 | 0 | Passes: no interest |
| H | 2.00 | -20 | 10 | Fails: -2.00 |

The author was asked about E and F.

### The verdicts and what a file says

The verdicts are those of ADR 0150: `passes`, `fails`, `not_worked_out`. One row a company in `gates.csv`, between the rows of gates 8 and 10, in the screen's order. The value is the cover, where the gate read one. The reason names the twelve months by their last day, or says what spared the company: its leverage, or that it has no net debt.

A company's twelve months have a cover, or one reason they have none: `no_interest`, where the interest expense is zero; or `missing`, and then the file names each amount. `interest_cover.csv`, beside `leverage.csv`, holds one row a company: the two amounts and the cover, for a spared company too.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2027-01-01 |
| 2 | `pyvalue.poc2.interest_cover`: the cover of a company's twelve months or the reason it has none, the two figures of two runs joined, and the file | Done on 2027-01-01 |
| 3 | `pyvalue.poc2.gates`: gate 9, a verdict, a value and a reason, beside gates 1, 2, 5, 6, 7, 8, 10 and 13 | Done on 2027-01-01 |
| 4 | The command `pyvalue poc2 gates` takes the run interest expense is taken from, and writes `interest_cover.csv` | Done on 2027-01-01: `--interest-run`, `data/poc2/worked/<name>/interest_cover.csv` beside the other files, the same bytes when run twice |
| 5 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2027-01-01: the verdicts and the values of the 22 are those counted by hand, 18 pass, three fail and Ford is not worked out. The rows of the other eight gates are the same, and the four other files the same bytes as in `gates-30-leverage`. The first trial's figures give the same verdict at 20: Ford fails there on an interest without its lending arm's, and PACCAR fails there at 5.36, not spared on the first trial's smaller cash. Of the 22 blind readings of the twelve months' interest, 20 agree, and the other two are the refused answers; one verdict would change with a reading in the run's place, Ford's, to a failure. No verdict rests on a value within 5% of a limit. The four companies that pass the eight gates built before pass all nine |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author:

| What | Why |
|---|---|
| Where the cover is below 6 and the leverage is missing, the row is `not_worked_out` and still gives the cover as its value | Decision 6. The gate read the cover; what it lacks is the leverage, which the reason names |
| The leverage the gate reads is that of the same first and last day as the cover | Decision 7. Two stretches can end on one day, and another stretch's debt says nothing of this interest |
| A company whose operating profit has fiscal years and no twelve months gets a row of gate 9 that is `not_worked_out` and says so | As for gate 8 (ADR 0160): it would otherwise have had no row and no reason |
| A company met only in the covers gets gate 9 alone, with no leverage: it passes on a cover of 6 or more and is otherwise not worked out | Decision 6. The command never meets it |
| The folder the command writes is `gates-30-service` | The companies are the 30 of `gates-30`: gate 9 adds a row to 22 of them and no company |
| PACCAR is spared here and not in the first trial | Found by the measure against the first trial. Its leverage is 1.16 on a cash with long-term marketable securities (ADR 0143) and 1.84 without; its cover is 5.36. It fails gates 1 and 2 |

## How it is measured

No conversation is held: the ledger stands at USD 45.90 of 55 before and after. The sample is the 22 companies gate 8 is worked out on.

| Measure | Against |
|---|---|
| The verdicts and the values of the 22 | The count made by hand before the code, in the context above |
| The rows of gates 1, 2, 5, 6, 7, 8, 10 and 13, and the files of the returns, the margins, the conversions and the leverage | Those of `data/poc2/worked/gates-30-leverage/`: the same |
| The blind readings of operating profit and of interest expense that fall on the twelve months | The run's amounts, and each verdict that changes with a reading in their place |
| The same code on the first trial's figures of the same 22 | The verdicts, each difference named |
| The verdicts that rest on a value within 5% of a limit | Named |
| The command run twice | The same bytes |

## Alternatives considered

| Alternative | Why not |
|---|---|
| A company without net debt is spared only where its earnings are above zero, as in the first trial | The author's choice went the other way: the gate asks about the debt's interest, and cash covers the debt. Gates 5, 6 and 10 judge the losses |
| The interest is read whatever the net debt | The author's choice went the other way. Monster Beverage and Airbnb would be not worked out, for a figure that says nothing of a company whose cash is above its debt |
| The non-operating line where a company prints no interest (ADR 0076) | One more figure and one more conversation a company, for no company of the 22 |
| The cover of a spared company as the gate's value | The gate did not read it. It is in `interest_cover.csv` |
| A cover below 6 fails where the leverage is missing | The leverage might be at most 1.5, and the company would then pass |
| The amounts of gate 9 in `leverage.csv` | They are another ratio of another figure; a file of their own, as each measure has |

## Not decided here

- What gate 9 reads for a company with net debt above 1.5 times its earnings that prints no interest line (Apple, were its debt, cash and operating profit read): the non-operating line of ADR 0076, or nothing.
- Gate 9 where no twelve months can be made: the newest fiscal year in their place (ADR 0092).
- Whether a lending arm's interest counts where the printed operating profit is already after it, as at Caterpillar (ADR 0161). It is counted, and Caterpillar passes at 7.25.
- Whether Ford is asked for its interest expense again (ADR 0162, decision 7).
