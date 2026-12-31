# ADR 0157: The second trial reads operating cash flow, as printed

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: The author, on 2026-12-31: decisions 1 and 2, each asked on a small example; and earlier, decisions 3 to 5. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0155](0155-the-second-trial-reads-net-income-the-groups-as-printed.md), whose exchange is used and whose figure gates 6 and 7 divide this one by; [ADR 0137](0137-collections-on-sold-receivables-are-operating-cash.md), whose rule holds here; [ADR 0147](0147-a-quarter-worked-out-of-two-reports-is-on-one-basis.md).

## Context

The second trial reads nine figures and works out gates 1, 2, 5, 10 and 13. Gates 6 and 7 (`cash_conversion`, `cash_conversion_ten_years`) divide operating cash flow by net income (`docs/qarp-screen.md`). Net income is read since ADR 0155, so operating cash flow is the one figure the two gates lack. It is the first figure of the second trial that stands on the cash-flow statement: the five figures of a period read so far stand on the income statement, and the code they share says so in several places.

A cash-flow statement states the year to date and no quarter. A quarter is a year to date less the one before, which the reading of a figure of a period does already (ADR 0145).

Measured that day on the saved reports and on the first trial's output, with no request:

| What | Found |
|---|---|
| The 1,200 tagged reports of net income's 28 companies: the operating lines that the report's own sum of the change in cash adds | Exactly one in all but 8 reports, which have no such sum. The company's amounts add up by it in all but 21 |
| That one line's tag | The plain total in most. The total "of continuing operations" in 93 reports of twelve companies. Eleven print one total only: Deere, Ford, Caterpillar, PACCAR, HCA Healthcare, Berkshire Hathaway, Blackstone, Kroger, Kimberly-Clark, Monster Beverage, Coherent. S&P Global prints a sold business beside it |
| A sold business's operating cash printed apart | S&P Global, with no total of the two. Coeur Mining, Sempra and Coherent, beside their total. Yum! Brands' 2016, stated by the two parts only (found while it was built) |
| The first trial's 406 US companies with a line for receivables they sold (ADR 0137) | 15. None is among the 28 |
| Gate 7 with those collections counted and without, by the first trial's fiscal years | Its value moves at 12 companies and its verdict turns at two: Archer-Daniels-Midland (-0.27 as printed, 1.47 counted) and DuPont (0.66 and 1.31) |
| The load the second trial reads through (`pyvalue.poc.load`) | Adds those collections to operating cash flow by itself, whatever lines an answer names |
| A conversation on net income | USD 0.008 to 0.017 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Operating cash flow is as printed, with a business the company sold or closed in it** | The author, asked between this and the cash of the continuing business |
| 2 | **It is tried on 30 companies**: net income's 28, and T-Mobile and Archer-Daniels-Midland, which collect on receivables they sold | The author, asked between this, the 28 alone, and the 28 with all 15 |
| 3 | **What a company collects on receivables it sold, less what it pays into them, is operating cash** (ADR 0137) | The author, on 2026-12-25 |
| 4 | **The latest report wins** where a year was restated, and a quarter worked out of two reports is on one basis (ADR 0147) | The author, earlier |
| 5 | **Nothing is committed or pushed without the author's word** | The author's standing rule |
| 6 | **Where a statement prints one total of its operating activities, that line is the figure, whatever its tag** | Claude's proposal: eleven of the 28 tag their only total as that of continuing operations in some reports |
| 7 | **Code carries decision 3 out, not the agent.** The load adds the lines by their printed names, as in the first trial. The agent is told so and shown the lines, and an answer that names one is refused: the amount would count twice | Claude's proposal: the rule is the author's, its telling was sampled in the first trial (59 of 60 readings), and it is one rule for every company |
| 8 | **Cash provided is above zero and cash used below zero**, whatever the page calls the line. Every cash-flow statement prints the total, so an answer of 'none' is refused | Claude's proposal |
| 9 | **The exchange is net income's**: its own conversation, the lines once with their amounts by quarter and fiscal year, every tag below them, at most 12 requests | Claude's proposal |
| 10 | **Code holds the answer against the line the report's own sum of the change in cash adds** (`operating`, below) | Claude's proposal |
| 11 | **One pass, as for net income**: the 25 picked, then the 5 drawn with the words frozen. The runs stop at USD 1.50 | Claude's proposal |
| 12 | **It is read blind before its first run**: the 140 periods net income was read in, and five each at the two companies added, 150 readings | Claude's proposal, as before |

### Decisions 1 and 6 on a small example

| Line of a made-up cash-flow statement | Amount | Operating cash flow |
|---|---|---|
| Net income | 70 | |
| Depreciation and other adjustments | 20 | |
| Cash from operating activities, continuing business | 90 | No: the sold business is not in it |
| Cash from operating activities, sold business | 10 | |
| Net cash from operating activities | 100 | **Yes: 100** |
| Net cash used in investing activities | -40 | |
| Net cash used in financing activities | -25 | |
| Change in cash | 35 | |

Where the statement prints the 90 and the 10 and no line for the two together, the figure is both lines added up. Where it prints one total only, that line is the figure, also under a tag that says "continuing operations".

### Decisions 3 and 7 on a small example

| Line of a made-up cash-flow statement | Amount | Operating cash flow |
|---|---|---|
| Net cash from operating activities | 20 | The agent names this line |
| Collections on sold receivables, under investing | 80 | Code adds it |
| The figure | | **100** |

### The doubt of operating cash flow

Those of any figure of a period hold: `empty`, `stated`, `unknown`, `unused`, `twice`, `quoted`, `adds`, `outside`, `same`, `uneven`. One is its own:

| Key | When | What code does |
|---|---|---|
| `operating` | A report's own sum of the change in cash adds one line of operating activities, or the continuing and the sold business apart. The answer reads another amount for a year to date, before what code adds for sold receivables. The newest report that states the year to date is asked, and none older than the one it is read from, as for `bottom` (ADR 0155). Also: the answer reads the continuing operations' part of a line a report states for discontinued operations too (`operating:continuing`), says 'none' for a period (`operating:none`), or names a line code adds for sold receivables (`operating:sold`) | Refuses |

`operating` sees the cash of the continuing business named where a sold business follows, a subtotal before the changes in working capital, a stale year and a turned sign, on every year to date a sum covers and not only on those read blind.

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| `operating` is asked of every year to date a period is made of, and not of the period | A cash-flow statement states no quarter after the first: a quarter is two years to date, and no sum speaks of the difference. A reading now keeps each stretch with its report and its period (`reading.StretchRead`) |
| The sums are followed down from the change in cash to every operating line under it | S&P Global adds its change in cash up from the cash of its continuing operations and that of its discontinued ones, each a sum of sections of its own. A sum that adds an operating line and a line of investing or financing would have named the continuing business alone |
| `operating:continuing` | Yum! Brands' reports of 2016 state every line of the cash-flow statement by continuing and discontinued operations only. No sum speaks of a line stated so, and the continuing part alone, 1,204 million for 2,033, was kept |
| The doubts about the lines of a reading (`uneven`, `same`, `adds`, `twice`) are asked of the lines the answer names, and not of those code adds | T-Mobile's reports of 2016 print its collections inside the operating cash, and its later ones on a line under investing. The line code adds was read for the year and not for its nine months, and code asked the agent about a line it may not name |
| A line code adds is shown with the sign code adds it with | What Archer-Daniels-Midland paid into its sold receivables is taken off, and read with a minus |
| Which lines the tables show is told by a line's printed name and its tag, and never by the part of the company it is stated for; a tag that only ends in the section's name is one line of the section | Yum! Brands' axis of continuing and discontinued operations is named after operating activities, and every line stated by it was shown; so were an excess tax benefit and a change in segregated cash |
| The words ask for a reason under `uneven` where one year to date prints the total and the one before it the continuing and the discontinued operations apart | S&P Global's nine months of 2025 and 2026, restated in the report of September 2026 |
| The made-up company of the tests states a line of the cash-flow statement for the year to date alone | As companies do. The tests of the five figures of the income statement are as they were |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | A figure of a period says which statement it stands on, and the code the five figures share asks it; the reading of a report's cash-flow sums: the operating line the change in cash is added up from, by period. Every saved answer on the five figures of a period is judged before and after and must be the same | Done on 2026-12-31: `spec.Place.statement`, and `pyvalue.poc2.flows` gathers a figure's lines for it. The 514 saved answers of every run on operating profit, pretax income, income tax, revenue and net income, with the 140 openings and lists of their companies, judged by the code before and by the code after steps 2 and 3, give the same 177,850 lines, byte for byte. `pyvalue.poc2.cash_flow_sums` names the operating lines in 1,273 of the 1,292 tagged reports of the 30 companies, and says nothing of the other 19 |
| 3 | Operating cash flow: its words, names, companies and doubt, tested on made-up reports and a scripted model | Done on 2026-12-31: `pyvalue.poc2.operating_cash_flow` and `pyvalue.poc2.operating_cash_flow_doubts`. 3,049 tests |
| 4 | The 30 openings and answers made by code, judged with no request: the right line kept, every wrong line tried refused; the fiscal years held against the first trial's | Done on 2026-12-31, with no request. An answer made by code is kept at all 30: one tag at 20 companies, the plain total and the total "of continuing operations" at nine, and S&P Global's and Yum! Brands' in two lines each. All 295 fiscal years agree with the first trial within 0.5%. 82 wrong answers were tried and none kept: the sign turned and 'none' at each of the 30, 17 other lines the tables show, each alone, the total with a line code adds at T-Mobile and Archer-Daniels-Midland, and the continuing business without the sold one at S&P Global and Yum! Brands. The tables are in `docs/poc2.md`, "The tenth figure: operating cash flow" |
| 5 | The blind readings, before any run | Done on 2026-12-31: 150 readings, `docs/readings/poc2-operating-cash-flow-150.csv`, by five blind readers. All are amounts, 11 below zero; 68 are quarters worked out of two years to date. Code found every number on the line its reader named. Three add the lines for sold receivables, two add discontinued operations printed apart, and three have a second reading |
| 6 | The runs: the 25 picked to tune the words, then the 5 drawn with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-31: the run of the 25 kept every answer and differed from no reading for a reason of the words, so no word was changed. The run of the 5 drawn kept every answer too. Together they agree with 137 of 150 readings. Four differ, each a period a later report restated, which the reader read in the period's own report; nine are quarters inside a year a later report restated without its years to date. All 295 fiscal years agree with the first trial within 0.5%. In no conversation did `operating` have to refuse a line. USD 0.76 for the two runs |

## How it is measured

| Measure | Against |
|---|---|
| Operating cash flow in 150 periods, within 5%; the five drawn companies counted apart | The blind readings |
| Fiscal years, within 0.5% | The first trial's operating cash flow, in `data/poc/all-us-adr-0137/years.csv` |
| Every period a sum covers | The report's own sum of the change in cash |
| T-Mobile's and Archer-Daniels-Midland's years with collections | The printed total plus the line under investing |

Two runs are not held against each other, as for net income. The ledger stood at USD 41.60 of 55 before the runs, which stop at USD 1.50. It stands at USD 42.36 after them.

## Consequences

- **Gates 6 and 7 divide like by like.** Net income has a sold business in it (ADR 0155), and so has the cash.
- **The figure is not always a printed number.** At a company that collects on receivables it sold, it is the printed total plus a line under investing. The file of the figure names both lines.
- **A figure of a period is no longer always on the income statement.** Its place says which statement, and the shared code asks the place.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The cash of the continuing business | The author's choice went the other way. Gates 6 and 7 would divide cash without the sold business by a net income with it, and many statements print no such line |
| The 28 companies alone | The author's choice went the other way: the rule for sold receivables would be tried on no real company |
| All 15 companies with sold receivables | The author's choice went the other way: 43 companies and 215 readings for one rule |
| The agent names the line for sold receivables | The rule is the author's and the same at every company; the load's telling by printed name was sampled in the first trial. Left open for a market where the names differ |
| Operating cash flow by code from the standard tag, with no conversation | Eleven of 28 companies file their only total under another tag in some reports, and S&P Global and Yum! Brands print a sold business apart with no total |

## Not decided here

- Gates 6 and 7, and what gate 6 says where the net income of the twelve months is zero or below.
- Whether the agent, and not code, names the lines for sold receivables in a market where their names differ.
