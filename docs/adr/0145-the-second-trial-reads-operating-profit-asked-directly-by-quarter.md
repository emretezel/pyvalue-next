# ADR 0145: The second trial reads operating profit, asked directly, by quarter

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-28
- **Decided by**: The author, on 2026-12-28: decisions 1 to 5. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Supersedes: the row "Operating profit waits" of [ADR 0144](0144-the-second-trial-reads-equity-asked-directly-and-checked-by-the-balance.md). Everything else there stands.
- Goes with: ADR 0050 (a flow is stored by quarter) and ADR 0095 (twelve months from the years to date), whose arithmetic is used as it is.

## Context

The first gate divides after-tax operating profit by debt plus equity less cash. The second trial reads the three below the line. Operating profit, before tax, is the first of the three above it; pretax income and income tax give the tax and come later.

It is the trial's first figure of a period. A report states a quarter and the year to date, and no report states a fourth quarter, so quarters have to be worked out.

Measured that day on the saved reports of the 22 companies, with no request:

| What | Found |
|---|---|
| An operating line on the income statement, for the whole company | None at ADP, PACCAR, PulteGroup, Deere, Coherent, HCA, Chevron and Sempra |
| The tag of an operating profit all the same | At Deere and Coherent in a note only. At Sempra on the income statement, with no amount for the whole company |
| An operating line in some years only | Coeur Mining: in 9 of 46 reports, the newest years |
| Fiscal years that can be made from the printed line's one tag | All ten at the companies that print it in every year; seven at Airbnb, which has no more |
| Quarters that cannot be made apart | Some, where a later report restated the year without its quarters: HP, Kroger, Ford, S&P Global among others. They are one longer row |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Operating profit is asked in one go, in a conversation of its own**, and is not put together from figures asked one by one | The author |
| 2 | **The operating line a company prints is read as it stands**, one-off charges included | The author, asked between that and taking them out |
| 3 | **Where a company prints no operating line, it is pretax income plus interest expense less interest income.** Other gains and losses stay in. Where the company prints no interest income, none is taken off (ADR 0093) | The author, asked between that and taking other gains out |
| 4 | **In that sum all interest is added back, a lending arm's too**: its debt is in the invested capital. A printed line that is after the arm's interest, as Caterpillar's, is read as printed | The author |
| 5 | **It is tried on 22 companies**: equity's without Northern Trust and Charles Schwab, which are left out of the screen, and with HCA and Chevron, which print neither an operating line nor interest income on a line of the income statement | The author |
| 6 | **A period is known by its last day, and every quarter and fiscal year is wanted**, for ten fiscal years and the running one. A quarter inside a longer row has no amount and says so; a fiscal year without an amount is refused | Claude's proposal |
| 7 | **Every period says whether it is printed or worked out** | Claude's proposal, after choice 3 of `docs/metric-inputs.md`: the two are never blended unseen |
| 8 | **The exchange is that of cash and equity**: the lines once, with their amounts, at most 12 requests, no conversation on the kind | Claude's proposal |
| 9 | **Operating profit is read blind before its first run**, five periods a company | Claude's proposal, as ADR 0139's decision 7 |

### On a small example

| Made-up company | Pretax income | Interest expense | Interest income | Operating line | Operating profit |
|---|---|---|---|---|---|
| Prints an operating line | 90 | 15 | 5 | 97 | **97** |
| Prints none | 90 | 15 | 5 | | **100** |
| Prints none, and no interest income | 90 | 15 | | | **105** |
| Prints none, and has a lending arm | 90 | 5, and the arm's 30 | | | **125** |

A quarter, for the first company: 97 for the year less 70 for its first nine months gives 27 for the fourth quarter.

### The doubts of operating profit

The doubts any figure has hold where they fit a period. `hole` and `low` are not asked: a profit does fall and rise.

| Key | When | What code does |
|---|---|---|
| `printed` | The income statement states the standard operating line for the whole company, and the answer works the figure out | Refuses |
| `unnamed` | Another line there is named like an operating profit, and the answer does not name it | Asks for a reason |
| `outside` | A named line stands in a note only, such as a total of the segments | Asks for a reason |
| `sign` | An interest line is not taken back out of pretax income: its sign is not the opposite of the one the report's own sum gives it | Refuses |
| `uneven` | A year, and the year to date taken from it, are read from different lines, so that the last quarter is wrong: interest income stated once a year only | Asks for a reason |
| `none` | The answer says the company has no operating profit | Refuses |

### What building and running changed

Added on 2026-12-29 by Claude. The checks were not looked at by the author one by one. The author confirmed the same day the rules on investment income, on income before tax before equity earnings, and that interest which is part of revenue stays in the profit, and decided the one on restated years:

| Key | When | What code does | Why |
|---|---|---|---|
| `alone` | A period is read from interest alone | Refuses | A sum adds whichever of its lines a report states, so pretax income that changed its tag leaves the interest |
| `bare` | Pretax income alone, where other periods have interest | Asks | The same, the other way round. Not asked where interest is under 1% of the profit |
| `same` | One report states one amount under two tags, and both are named | Refuses | Intuit's and Coherent's pretax income stands under one tag on the statement and another in the note on tax |
| `pretax` | A year is read from a note's pretax income, and the statement prints another amount | Refuses | Sempra's note adds its equity earnings: 3,218 million for 2,598 in 2025. Two full runs made that error |
| `interest` | The income statement prints interest the answer does not read | Asks | Sempra's interest income, left out for two years |
| `mixed` | A named line joins interest with something else | Asks | As for the other figures |

- `uneven` is not asked where what falls into the quarter is under 1% of it.
- The printed line is not held against the worked-out one: no such doubt was needed. `left` and `part` are not asked either.
- One file holds the quarters, the fiscal years and the newest twelve months, with a column that says which; a second file was planned.
- An "investment income" line, which joins interest with dividends and gains, is taken off where no interest income is stated apart (PACCAR).
- A line that joins interest expense with other things stays in the profit where an interest expense is stated apart, be it a lending arm's alone (PACCAR).
- Income before tax is the line the statement prints, also where it is before equity earnings (Sempra).
- The newest report that states a period is read, as everywhere (ADR 0050), so a year is read as restated: the latest report always wins (the author, 2026-12-29). A quarter of a year that was restated without its quarters has no amount of its own. Equity is read the other way, as its own day printed it (the author, ADR 0144).

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-28 |
| 2 | Periods beside days in the reading, the lines, the views, the answer's form, the output and the score. No change for debt, cash and equity | Done on 2026-12-29 |
| 3 | Operating profit: its words, names, companies and doubts. Tested on a scripted model | Done on 2026-12-29 |
| 4 | The 22 openings and naive answers judged by code, with no request | Done on 2026-12-29 |
| 5 | The blind readings, before any run | Done on 2026-12-29 |
| 6 | The runs: the 17 picked to tune the words, then the 22 twice with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-29 |

## How it is measured

| Measure | Against |
|---|---|
| Operating profit in 110 periods, within 5%: the newest quarter, the newest and the oldest fiscal year, and two quarters drawn at random, a company | The blind readings; the five drawn companies counted apart |
| Two runs of the 22 | Each other, quarter by quarter and year by year |
| Fiscal years | The first trial's, in `data/poc/all-us-adr-0137/years.csv` |
| Requests, tokens and cost a company | Those of cash and equity |

The ledger stands at USD 23.11 of 55. The runs stop at USD 4.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Work it out from revenue, costs and expenses, each asked apart | Selling costs, research and the like are read by no gate, and most companies print the line |
| Work it out for every company from pretax income and interest | It takes in gains on investments and stakes that a printed operating line leaves out |
| Read fiscal years only | Quarters are wanted from every figure, and the twelve months to the newest quarter need them |

## Not decided here

- Pretax income and income tax as figures of their own, the tax rate, and the first gate itself.
