# ADR 0147: A quarter worked out of two reports is on one basis, and operating profit is held to the taxed line

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-29
- **Decided by**: The author, on 2026-12-29: decision 2, asked on a made-up example between three ways. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Goes with: [ADR 0145](0145-the-second-trial-reads-operating-profit-asked-directly-by-quarter.md) and [ADR 0146](0146-the-second-trial-reads-pretax-income-the-line-the-tax-is-taken-from.md), whose figures it mends. It changes no rule of theirs.

## Context

Pretax income was run on 24 companies (ADR 0146). Two holes were known at its end, and measuring the second found a third case, which reaches a gate.

1. **A stale year under operating profit.** Pretax income refuses a year read under an old tag once a later report restated it under another (`taxed`): Kimberly-Clark's 2023 is 1,606 million by its report for 2025, and 2,021 under the tag of older reports. Operating profit worked out from pretax income has no such check.
2. **A quarter on two bases.** A quarter no report states is one amount less another, each read from the newest report that states it. Where only one of the two was restated, the quarter mixes two bases.

Measured on the saved answers that day, with no request:

| What | Found |
|---|---|
| The check of 1 on the 37 saved answers that work operating profit out (1,557 periods) | Refuses none of `op-3` and `op-4`. Refuses Sempra's in `op-1` and `op-2`, read from the note's line in 63 periods: rightly |
| The rule of 2 on 1,862 quarters made of two amounts, in 173 saved answers | Finds two quarters, and no other |
| Intuit, last quarter of fiscal 2017, in one answer of `pt-1` | 13 million: the year as restated, 1,390, less nine months as first reported, 1,377. The year was 1,367 at first, so the quarter was -10 |
| S&P Global, last quarter of 2025, in all 8 answers on both figures | Pretax income 1,959 million: the year, 6,227, less nine months restated in September 2026 without a business since sold, 4,268. They were 4,596 at first, so the quarter was 1,631. The newest twelve months are 7,329 for 7,001 |

The second is no fault of an answer: one tag, read as the load reads it. The load drops the quarters inside a year that a later report restated (ADR 0145). It does not look the other way, at a year that is not restated yet when its nine months are.

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Operating profit worked out from pretax income is asked `taxed` too.** The pretax part of each period has to be the line the newest report takes the income tax from, or its amount | Claude's proposal, from the author's "the latest report wins" |
| 2 | **A quarter that is one amount less another, read from two reports, is worked out on one basis.** Where the newer of the two reports restated its amount and no report restated the other, both are taken as first reported | The author, asked between this, no amount at all, and leaving it |
| 3 | **The newest twelve months take such a quarter the same way.** A fiscal year is untouched: it is what the newest report states | Claude's proposal, follows from 2 |
| 4 | **Restated means a difference of more than 0.5% between two reports for one period**, read by the rows the answer names for either amount. So a tag changed inside a fiscal year hides no restatement | Claude's proposal |
| 5 | **The file of periods says which amounts are as first reported**, in its column `reason`. The plan had a new column, which the files of earlier runs lack, so that they could no longer be scored | Claude's proposal |
| 6 | **No words change and no version is raised**, so every saved answer is judged again at no cost | Claude's proposal |

### Decision 1 on a small example

| | Report for 2023 | Report for 2025 |
|---|---|---|
| Income before tax 2023, tag A | 110 | |
| Income before tax 2023, tag B, without a business since sold | | 90 |
| Interest paid 2023 | 10 | 10 |

An answer that names A plus interest gives 120 for 2023. It is refused, and B plus interest gives 100.

### Decision 2 on small examples

| Case | Year | Nine months | Last quarter before | Last quarter now |
|---|---|---|---|---|
| The year restated later, the nine months never (Intuit) | 137 at first, 139 restated | 138 | 139 - 138 = 1 | 137 - 138 = -1 |
| The nine months restated later, the year not yet (S&P Global) | 400 | 300 at first, 240 restated | 400 - 240 = 160 | 400 - 300 = 100 |
| Both restated | 137 at first, 139 restated | 138 at first, 141 restated | 139 - 141 = -2 | The same |
| Both from one report | 400 | 300 | 100 | The same |

In the second case the year stays 400 and its first three quarters stay as restated, 240 together, so the four quarters no longer add up to the year: the last holds a quarter of the business sold, which no report has taken out yet. The newest twelve months, with 250 for the nine months after, go from 410 to 350. Without the business they would be about 330, which the next yearly report will tell.

The author was asked between three ways on that example. No amount for the quarter was the smallest change, and makes a gate fall back on the fiscal year: 400, and 6,227 million at S&P Global, about a tenth too low. Leaving it gives 410.

**The limit of the rule.** A restatement that changed the last quarter alone looks the same: the year is restated and the nine months are not. Such a quarter then comes out as first reported, where the restated one would be right. None was found.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-29 |
| 2 | Decision 1: `taxed` for an operating profit that is worked out | Done on 2026-12-29 |
| 3 | Decisions 2 to 5: a stretch knows its period and its report (`pyvalue.poc2.bases`); a quarter and the twelve months on one basis; the reason in the file | Done on 2026-12-29 |
| 4 | Every saved answer judged before and after, with no request | Done on 2026-12-29: of 9,288 lines of verdicts, refusals and periods, only those expected changed. Intuit's quarter is -10, S&P Global's 1,631 of pretax income and 1,674 of operating profit, its twelve months 7,001 and 7,301, and Sempra's two refused answers are refused by `taxed` |
| 5 | `op-4` judged again under its name; pretax income once more on all 24 | Done on 2026-12-29: `op-4` asked Coeur Mining alone and keeps 22 of 22; `pt-3` keeps 24 of 24 and agrees with 114 of 120 readings, one restated later and five inside a longer row |
| 6 | The results in `docs/poc2.md` | Done on 2026-12-29 |

## How it is measured

| Measure | Against |
|---|---|
| Each new test | The code without its change, where it has to fail |
| The 173 saved answers, before and after | Only the two quarters, S&P Global's twelve months and Sempra's refusals in `op-1` and `op-2` may change |
| S&P Global | Last quarter of 2025 at 1,631 million of pretax income, twelve months at 7,001, the year still 6,227 |
| Intuit in `pt-1` | Last quarter of fiscal 2017 at -10, the year still 1,390 |
| A new run of pretax income on the 24 | The 120 blind readings, and `pt-2` period by period |

The ledger stands at USD 28.12 of 55. The runs stop at USD 0.50.

## Alternatives considered

| Alternative | Why not |
|---|---|
| No amount for such a quarter, and no twelve months | The author's choice went the other way: the fiscal year a gate would fall back on is further from the figure than the quarter as first reported |
| Refuse the answer, and let the agent give a fiscal year one line | It mends Intuit's quarter only. At S&P Global the answer names one tag and has nothing to change |
| Change the load, so that a year's quarters stay as first reported until the yearly report restates the year | The load is the first trial's too, and the three quarters a report did restate would be read as they were before |

## Not decided here

- The load drops a year's restated quarters once the yearly report restates the year: Intuit's fiscal 2018 has four right quarters that one run shows and another leaves without amounts.
- Kimberly-Clark's quarters of 2016, read in one repeat and without amounts in the other.
- Income tax, the tax rate and the first gate.
