# ADR 0169: The share counts of a company's reports are put on one basis, by what a later report states again

- **Status**: Accepted. It is built with step 3 of [ADR 0168](0168-the-second-trial-reads-the-share-count-the-average-diluted.md).
- **Date**: 2027-01-01
- **Decided by**: Claude's proposal, approved by the author with the plan of ADR 0168 on 2027-01-01 and not looked at one by one.
- Goes with: [ADR 0168](0168-the-second-trial-reads-the-share-count-the-average-diluted.md), whose figure it serves; [ADR 0147](0147-a-quarter-worked-out-of-two-reports-is-on-one-basis.md), which puts two amounts of money on one basis and writes what it did into the file's column `reason`.

## Context

A share count is stored as a report states it (ADR 0052). Two things make the counts of one company's reports differ by more than the shares it issued or bought back.

1. **A split.** After a split of two for one, every later report counts twice the shares. A report states its own year and the two before it, so the two years before a split are stated again on the new basis, and every year before those never is. `docs/metric-design-notes.md` names it: "a later report restates the earlier count, which gives the factor".
2. **A fault of scale.** A report may state a count of 205 million as 205: the number of the page, without the page's "in millions".

Measured on 2027-01-01 on the saved reports of the 35 companies of ADR 0168, as ratios only:

| What | Found |
|---|---|
| Companies whose later report states the average of an earlier year at another ratio than 1 | Nine of the 35 |
| Of those, a ratio that is one number for every year the report states again, and no power of a thousand | Seven companies, eight splits: the ratios are 1.5, 2, 3, 4, 10 and 20 |
| Of those, a ratio of exactly one millionth | Two companies, four yearly reports. At one of them every yearly report since 2024 is so, and its three newest years are stated by no yearly report at the right scale |
| A five-year growth to 2025 that crosses a split on a year no report states again | Three of the seven companies |

The rule itself, run at the 35 companies in step 4 of ADR 0168, finds nine splits at the seven companies: 20, 4, 10 and 10 for one, two for one twice, three for one, three for two, and a ninth of two for one that only a quarterly report of November 2026 states. It finds reports off in scale at three companies: a million times at two of them, in twelve and in three reports, and a thousand times at the third, in one.

## Decision

The reports are walked from the oldest to the newest. Each period a report states that an earlier report stated too gives a ratio: the report's count divided by the newest earlier one.

| # | The ratios of one report | What code does |
|---|---|---|
| 1 | Every ratio is within 2% of 1 | Nothing: the same basis |
| 2 | Every ratio is within 0.5% of one number, which is a power of a thousand | **A fault of scale.** The larger count is right, and the counts of the reports that state the smaller are multiplied to it |
| 3 | Every ratio is within 0.5% of one other number, such as 2 or 1.5 | **A change of basis.** Every count an earlier report states is multiplied by the number. One change follows another: a count from before two splits is multiplied by both. A report that states one period again, and no more, is a change of basis only at a plain ratio |
| 4 | The ratios are not one number, and one of them is more than 2% from 1 | No factor. The doubt `basis:<filing>` asks the agent what the report did |

| # | And | Decided by |
|---|---|---|
| 5 | **A period's count is the newest report's statement of it**, on the newest basis. What was multiplied, and by what, is written in the file's column `reason` | From the author's "the latest report wins", and as ADR 0147 |
| 6 | **The agent is shown every factor** in what an answer gives, and is asked nothing about a ratio that is one number | Claude's proposal |
| 7 | **The arithmetic is exact.** A factor is a fraction of two whole counts, rounded to the nearest of the plain ratios a split has where one is within 0.5%, and a count on the newest basis is rounded to a whole share | Claude's proposal: a count is printed in millions with one decimal, so the ratio of two printed counts is a split's ratio only nearly |

### On a small example

| The report of | States year 0 | Year 1 | Year 2 | Year 3 |
|---|---|---|---|---|
| Year 1 | 98 | 100 | | |
| Year 2, after a split of two for one | | 200 | 202 | |
| Year 3, with the page's number typed without its millions | | | 0.000202 | 0.000205 |

| Year | Count | How |
|---|---|---|
| 0 | 196 | 98 as the report of year 1 states it, times 2 |
| 1 | 200 | As the report of year 2 states it |
| 2 | 202 | The report of year 3 states it last, a million times off: its counts are multiplied by a million |
| 3 | 205 | The same |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author.

| What | Why |
|---|---|
| The larger count is right, however many reports state the smaller. The plan had the scale most reports state as the right one | Every report of McDonald's since February 2024 states its count a million times too small, twelve so far. In some years they will be most of its reports of ten years, and the rule would have turned. A fault of scale is a page's number typed without the page's millions, which states too few shares; and a growth of the count is the same at either scale |
| A report that states one period again, and no more, changes the basis only at a plain ratio, such as 2 or 3/2. Any other single ratio is asked about under `basis` | One ratio is one number by itself. A quarterly report of a first quarter states one earlier period again, and a count stated again 4% higher there is a correction, not a split |
| A ratio beyond two hundred holds a power of a thousand, and what is left of it is the split's | A report may count twice the shares and state them a million times off at once |
| A report off in scale by a thousand was found at a third company | Coherent's quarterly report of May 2020 |

## Why

- **The factor is in the reports themselves**, and is the same number for every year a report states again. A ratio read from a sentence of a note would have to be found, and a split paid as a dividend in shares is often told in other words.
- **A fault of scale is told the same way**, and needs no second rule: it is a ratio that is one number.
- **A quarterly report gives the factor too.** It states the same quarter of the year before again, so a split is found in the first report after it, before any yearly report.
- **A ratio that is not one number is something else**: a change of an accounting rule, a year stated again without a business. Code does not guess it.

## Consequences

- **A growth of the share count across a split is the growth of the shares**, not the split.
- **A split no report states again is not found**: where a report is missing between two others. The doubt `jump` of ADR 0168 asks about a year more than one and a half times the year before.
- **A small dividend in shares is a change of basis too**, where the next report states the earlier years again at one ratio, such as 1.05.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The agent reads each split and its ratio from the pages | A sentence in a note, in no fixed place; the reports' own numbers give the factor with no reading |
| A list of splits from a data vendor | No such source is in the project, and the reports hold the factor |
| A scale fault told by the size of the count alone, such as under a million shares | A small company has few shares; two reports' statements of one period say it without a limit |
| The newer report always right on the scale | At one of the companies every report since 2024 is off |
| The scale most of the company's reports state as the right one | The plan's rule. The same company's reports off in scale become the most in time |

## Not decided here

- The same rule for the cover page's count, which no report states again: its basis would be taken from the average's.
