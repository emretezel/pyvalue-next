# ADR 0170: The second trial works out gate 11

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2027-01-01
- **Decided by**: The author for decision 1, asked on a small example on 2027-01-01, and for the standing rules of decisions 2, 3 and 10. The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Adds a gate to those of [ADR 0150](0150-the-second-trial-works-out-gates-1-2-and-13.md) to [ADR 0167](0167-the-second-trial-works-out-gates-3-and-4.md), and takes their rules for a young company and for a missing figure.
- Goes with: [ADR 0168](0168-the-second-trial-reads-the-share-count-the-average-diluted.md), which left open which two periods gate 11 compares and what it says of a company with fewer than six fiscal years or without a count. This record answers it. And [ADR 0169](0169-share-counts-of-a-companys-reports-are-put-on-one-basis.md), whose basis the two counts are on.

## Context

Gate 11 of the screen, `share_count_growth`, asks whether a company keeps its share count down (`docs/qarp-screen.md`): the yearly growth of the share count over five years, at most 1% a year. The second trial reads the share count since 2027-01-01 (ADR 0168): the average diluted count a report states, for a fiscal year and for a quarter of three months, on the basis of the company's newest report. The run `sc-1` holds it for 35 companies, every answer kept. The gate was not built.

Measured on 2027-01-01, with no request and nothing written:

| What | Found |
|---|---|
| The 35 companies of `sc-1` | Every one has six or more fiscal years that follow one another: Airbnb seven, Revolution Medicines eight, the others ten. No fiscal year lacks a count |
| The newest fiscal year against the fifth before it, counted by hand | 25 pass, 10 fail |
| The newest quarter against the same quarter five years before | Four companies pass that fail by fiscal years: Airbnb, Sempra, Insulet and CoStar Group. FedEx has no quarter five years back, since it moved its year end |
| The four companies that pass the eleven gates worked out so far (ADR 0167) | All four pass either way: PayPal, ADP, Monster Beverage and Intuit |
| The blind readings of the share count (`docs/readings/poc2-share-count-175.csv`) | Both ends, the newest fiscal year and the fifth before it, were read blind at all 35 companies. The readings give the same verdict at 35 of 35 |
| The ledger | USD 49.74 of 55 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The gate holds the share count of the newest fiscal year against that of the fifth fiscal year before it** | The author, 2027-01-01, on the example below, asked between this, the newest quarter against the same quarter five years before, and whichever of the two is the newest |
| 2 | **A company with fewer than six fiscal years has no verdict**: `not_worked_out`, with the reason `young`. The years are those that follow one another, counted back from the newest | The author's standing rule (ADR 0156, decision 2) |
| 3 | **Only a count of a kept answer is read.** Where one of the two years has no count, the gate is `not_worked_out`, and names the year | The author's rule (ADR 0162) |
| 4 | **The gate passes where the newer count is at most 1.01 to the fifth power times the older one**, held as fractions. Exactly 1% a year passes. No root is taken for the verdict | Claude: the gate's words are "at most" |
| 5 | **Only the two ends are read.** A year between them without a count changes nothing | Claude, as gate 13 (ADR 0150) |
| 6 | **The value is the growth a year in percent with two decimals**, below zero where the count fell. The fifth root is taken in decimals, with far more digits than are written, for the writing alone, as the spread of gate 4 (ADR 0167). The reason is the last days of the two years | Claude |
| 7 | **No file of years is written.** The gate reads the fiscal years of the run's own file of the share count, and the counts stay there alone, as for gate 10 | Claude |
| 8 | **The counts are as the figure gives them**: on the basis of the newest report (ADR 0169), and as printed in a year of loss, where the diluted average is the basic one (ADR 0168) | Carried over |
| 9 | **The screen's table says gate 11 reads six fiscal years**, where it said five: a change over five years needs both ends, as gate 13. The first trial still does not check the gate | Claude |
| 10 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

### Decisions 1 to 4 on a small example

Each company has six fiscal years or more, except E.

| Company | The fifth year before | The newest year | Growth a year | Gate 11 |
|---|---|---|---|---|
| A | 100 | 104 | 0.79% | passes |
| B | 100 | 106 | 1.17% | fails |
| C, which buys its shares back | 100 | 90 | -2.09% | passes |
| D, exactly at the limit | 10,000,000,000 | 10,510,100,501 | 1.00% | passes |
| D with one share more | 10,000,000,000 | 10,510,100,502 | 1.00% | fails |
| E, with five fiscal years | | | | `not_worked_out`: `young` |
| F, whose answer on the count was not kept | | | | `not_worked_out`: the count is missing |

The author was asked on a company whose fiscal year ends in December and whose newest reports are the yearly report of 2025 and three quarterly reports of 2026: the year 2020 counts 100 shares and the year 2025 104; the third quarter of 2021 counts 100 and the third quarter of 2026 107. The gate reads 104 against 100.

### The verdicts and what a file says

The verdicts are those of ADR 0150: `passes`, `fails`, `not_worked_out`. One row a company in `gates.csv`, between the rows of gates 10 and 13, in the screen's order. The value is the growth a year, and the reason the two last days, `2020-12-31 to 2025-12-31`, with what is missing after them where a count is.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2027-01-01 |
| 2 | `pyvalue.poc2.gates`: gate 11, a verdict, a value and a reason, beside the other gates, and the reading of a run's fiscal years of the share count; the screen's table | Done on 2027-01-01: `share_count_growth`, `yearly_growth`, `share_count_of_run`, and `gates_of` takes the counts. The table's gate 11 reads six fiscal years. 16 tests of its own, three of them property-based: more shares never turn a fail into a pass, a split of both years changes nothing, and the verdict is the whole-number comparison. 3,581 tests |
| 3 | The command `pyvalue poc2 gates` takes the run the share count is taken from | Done on 2027-01-01: `--share-count-run`, the same bytes when run twice |
| 4 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2027-01-01, in `data/poc2/worked/gates-35-shares/`: the verdicts of the 35 are those counted by hand, 25 pass and ten fail, and none is left without a verdict. The rows of the other eleven gates and the seven other files are the same bytes as in `gates-30-gross`. With the blind readings of the two years in place of the run's counts the verdict is the same at 35 of 35. The four companies that pass the other eleven gates pass gate 11 too |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author:

| What | Why |
|---|---|
| A count of zero or below is met as a year without a count: the gate is not worked out, and names the year | No kept answer holds one (ADR 0168, decision 8), so only a file made by hand can. The gate would otherwise divide by it |
| The fiscal years of net income and of the share count are read from a run by one function, `gates._fiscal_years_of_run`, behind `net_income_of_run` and `share_count_of_run` | The reading of gate 10 named no figure but in two words |
| The command prints the fiscal years of the share count on a line of its own, as it does those of net income | The share count is a run of its own, and three of its 35 companies have no other gate: CME Group, Netflix and Apple |
| The test that holds the screen's document to its table reads the periods of gate 11 too, which the first trial does not check | The document now says six fiscal years, as the table |
| `docs/operations.md` names the options `--cost-of-revenue-run` and `--share-count-run`, gates 3 and 4 and `gross_margins.csv` | The entry had stayed at eleven runs when gates 3 and 4 were built (ADR 0167) |

## How it is measured

No request is made, so the ledger stays at USD 49.74 of 55. The sample is the 35 companies that have a share count.

| Measure | Against |
|---|---|
| The verdicts of the 35 | The count made by hand before the code. Fail: Amazon, Insulet, CoStar Group, Sempra, Blackstone, S&P Global, Coherent, Airbnb, Coeur Mining, Revolution Medicines. The other 25 pass |
| The rows of the other eleven gates, and the other files | Those of `data/poc2/worked/gates-30-gross/`, made from the same twelve runs: the same bytes |
| The blind readings of the two years the gate reads | The run's counts |
| The counts code reads from the two standard tags alone | The lines the run reads each company from: 34 of the 35 are read from those two tags and nothing else, so their verdicts are the same by the run's own file of lines. Berkshire Hathaway states neither |
| The verdicts that rest on a value near the limit | Named |
| The command run twice | The same bytes |

## Alternatives considered

| Alternative | Why not |
|---|---|
| The newest quarter against the same quarter five years before | The author's choice went the other way. It is up to nine months newer. A fourth quarter has no count (ADR 0168), so a company whose newest report is its yearly one would be read by a quarter older than its year; a company that moved its year end has no quarter five years back; and only 35 of the 1,123 quarters were read blind |
| The newest period a report states, year or quarter, against the same five years before | The author's choice went the other way: two rules in one gate |
| The yearly growth worked out in floating point and held against 1% | A fifth root is no fraction. The power of the limit is one, so the verdict is exact, and the same on every machine |
| A file of the share count of every fiscal year beside `returns.csv` | It would hold nothing the run's file does not: one figure, not worked out of others |
| The legacy screen's count, the shares outstanding on a day | The author chose the average diluted count (ADR 0168) |

## Not decided here

- A count that is not one kind in every year (ADR 0168): Blackstone's diluted average holds its partnership units in 2016 and 2018 and leaves them out in the other years. The five years to 2025 do not cross it.
- A year of loss at one end of the five years: its diluted average is the basic one, so it counts fewer shares than the same shares would in a year of profit.
- A business that is old and counts as young: a spin-off, or a company under a new SEC number (`docs/poc-agent.md`, open item 20).
- Gate 12, whose market value needs the cover page's count and a price, and gate 14.
