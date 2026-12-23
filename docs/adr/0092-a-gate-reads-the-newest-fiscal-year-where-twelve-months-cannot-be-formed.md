# ADR 0092: A gate reads the newest fiscal year where the newest twelve months cannot be formed

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record. The fallback itself is older: [ADR 0040](0040-ten-fiscal-years-of-yearly-statements-first.md) says "a metric over the trailing twelve months falls back to the fiscal year", and it was agreed for the first design on 2026-11-27. It was never built for the proof of concept.
- Date: 2026-12-23
- Changes [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md) in two points: what a gate reads for the newest period, and the kinds of row the agent may give, which become five.
- Goes with [ADR 0076](0076-a-figure-for-the-non-operating-line-and-the-debt-service-gate-falls-back-on-it.md): the last resort of an input is read after this fallback, not before it.
- Settles the most common reason a gate stayed open after the run on every US company: `docs/poc-agent.md`, "The newest period without its quarters".

## Context

The agent's run on every US company (ADR 0091) left 156 gates open at 45 companies that are not young. The most common reason, at 15 companies and 26 gates: a gate reads an input for the newest twelve months, and no four quarters of it can be formed, although the company's reports state the figure.

The author set the goal on 2026-12-23:

> "we need to fix the first issue until all 15 companies / 26 gates clear. Always remember the main goal of shortlisting quality companies and don't get distracted by unimportant details. These are largest US companies and the sec filings should include all data for us to calculate the figures, make resaonable assumptions if needed. If a line cannot be told, see whether it can be derived from other lines in a sensible way."

What the 15 companies' reports print, read in the saved pages and the tagged data:

| What the reports print | Companies | The newest fiscal year has the figure |
|---|---|---|
| The line once a year, and one net or combined line in each quarterly report | Delta, United, Hilton (working capital, line by line); Ares, Blackstone (depreciation); EMCOR (interest expense); Lennar, GM (interest, in a note of the yearly report) | Yes, in all eight |
| The line in some quarterly reports, and not in the yearly report between them | Neurocrine, Strategy, ResMed (interest expense) | Neurocrine: no. Strategy and ResMed: as a net line only |
| The line under one tag in the yearly report and another in the quarterly ones | Sempra (cost of energy, by product) | Yes |
| No such line in the newest report, after years with one | Palo Alto (interest expense) | Yes, as zero |
| No line at all | MasTec (operating profit), Lululemon (interest) | No: ADR 0093 and ADR 0094 |

Two things kept these gates open:

1. **The scorecard had no fallback.** For the newest period a gate read the trailing twelve months and nothing else. A figure printed once a year has none, by its making.
2. **The agent had no true answer.** "Not printed" settles the question, and takes away every amount of the periods it holds for: it is false where the newest quarter prints the line and the yearly report before it does not. So the agent answered "cannot tell" in eight cases, and with that gave up the rows it had found for the fiscal years: Sempra's ten years of gross profit, Lennar's and GM's interest.

The limits of a conversation were not the reason. The 15 cases took 5 to 12 of the 16 requests a case may take, and no reply was cut off.

## Decision

| # | Decision |
|---|---|
| 1 | **For the newest period, a gate reads an input's trailing twelve months; where they cannot be formed, its amount for the newest closed fiscal year.** That year ended at most three quarters before the newest report |
| 2 | **It holds for a flow, input by input.** A balance is a state on one day and has no such reading. A gate may read one input from the year and its others from the twelve months, and says which: `scorecard.csv` has a column `from_fiscal_year` |
| 3 | **The check still asks.** Twelve months that cannot be formed are a problem as before, put to the agent, because most of them can be mended: the run on every US company formed 182 of 304. An open question keeps its gate open, fallback or not |
| 4 | **A fifth kind of row, `quarters_missing`, is the agent's answer where they cannot.** It says: the company prints the line, and no report gives it for one of the four quarters. It settles that problem and no other, and changes no amount |
| 5 | **Such a row names its last day.** It holds for the newest period it was given for. When a later report moves that period on, the question is asked again |
| 6 | **"Not printed" for the newest period settles the question as before**, and the gate then reads the fiscal year too: the kept answers of the run on every US company stand |
| 7 | **The figures the input means come before its last resort, their fiscal year included** (ADR 0076). Last year's interest line is read before this year's wider line. Where neither has anything, the rules for zero follow (ADR 0079, ADR 0080, ADR 0094) |
| 8 | **The prompt says how twelve months are made and what to try first**: one row for both tags, a row for each report's periods, the net line worked out from its two parts, a page amount. Then `quarters_missing`, with the fiscal years mended in the same answer. Its version is 12 |

The rule on a small example, a company whose yearly report prints interest expense and whose quarterly reports print one net line:

| Period | Interest expense in the reports | Read by the gate |
|---|---|---|
| Fiscal year 2025 | 100 | |
| First quarter of 2026 | not printed | |
| Newest twelve months, to March 2026 | cannot be formed | 100, from the fiscal year 2025 |

## Why

- **It is the answer a reader would give.** Asked for United's working capital of the last twelve months, an analyst reads the last yearly report: no newer figure exists.
- **Asked first, because a fallback hides what can be mended.** A tag that changed in the newest quarter would otherwise leave every gate on a year-old figure and nobody would know.
- **A kind of its own, because the two existing ones say something else.** "Not printed" takes amounts away. "Right as loaded" is given without days for a doubt about a note, and would then answer for every later quarter. `quarters_missing` changes nothing and ends with its period.
- **On the screen, not in the load.** No row is made up: the figure has no twelve months in any file. Only the scorecard reads the year in their place, as it reads zero for a debt that is not printed (ADR 0079).

## Consequences

- **Six of the 15 companies need no new answer.** Delta, United, Hilton, Ares, EMCOR and Palo Alto had answered "not printed" for the newest period, and their gates now read the fiscal year. MasTec and Lululemon need none either, by ADR 0093 and ADR 0094.
- **The cases of the other seven were asked again** in the run `issue-1-a`: `docs/poc-agent.md`, "The newest period without its quarters".
- **A metric built on a gate has to say which basis it is on**, input by input. The proof of concept computes no metric; the column is what it will read.
- **The rows the agent gives on its word are three kinds now**: "not printed", "right as loaded" and "quarters missing". None is checked by code beyond its form, and all are listed for reading (finding 5).
- **A mixed basis is possible in one ratio**: operating profit of the newest twelve months over last year's interest. It is wrong by what the input changed in at most three quarters. Whether a gate should then take every input from the year is for the metrics, and not decided here.
