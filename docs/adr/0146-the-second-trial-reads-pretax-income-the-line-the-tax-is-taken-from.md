# ADR 0146: The second trial reads pretax income, the line the income tax is taken from

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-29
- **Decided by**: The author, on 2026-12-29: the figure and its 24 companies; and earlier, decision 3 and the rule decision 2 follows. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0145](0145-the-second-trial-reads-operating-profit-asked-directly-by-quarter.md), whose periods, reading and output are used as they are.

## Context

The first gate divides operating profit after tax by debt plus equity less cash. The tax on it is worked out with a rate: income tax divided by pretax income. The second trial reads operating profit and the three balances. Pretax income is the next of the two figures the rate needs; income tax is the last. Two more gates read both, `reasonable_price` and `owner_earnings_growth` (`docs/qarp-screen.md`).

Asked on the same day whether the gate could do without: after-tax income is after interest, so a company would look worse only because it borrows; and a profit before tax hides that companies and countries are taxed differently. The gate stays as it is.

Measured that day on the saved reports, with no request:

| What | Found |
|---|---|
| A pretax line on the income statement | At all 22 companies of operating profit |
| More than one tag for it over the years | ADP, Coherent, Insulet, CoStar, Kroger, Coeur Mining, Intuit, PayPal and Monster; PulteGroup in two quarters |
| A tag that names something else, so that only the printed name tells | PayPal and Intuit (`IncomeLossAttributableToParent`), PulteGroup (`...BeforeIncomeTaxesDomestic`) |
| Two lines of different scope, both named before income taxes | PACCAR: 2,677 million without its investment income, 3,024 in all, in 2025. Sempra: 1,169 on the statement, 1,789 in a note. Berkshire Hathaway: 92,049 before equity earnings, 82,459 after |
| Which of them the tax is taken from | The reports' own sums say it: net income is one line plus and income tax minus |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **It is tried on 24 companies**: the 22 of operating profit, with Berkshire Hathaway (a line before equity earnings and one after them) and Kimberly-Clark (three tags, equity interests, continuing operations) | The author, asked between the 24 and the 22 |
| 2 | **Pretax income is the last line of the income statement before the income tax is taken off**, for continuing operations and for the whole company, the minority's part included, as printed. Where equity earnings are added below the tax (Sempra, Deere) they are not in it; where they are added above it (Berkshire Hathaway) they are | Claude's proposal, from the author's rule on Sempra in ADR 0145 |
| 3 | **The latest report wins** where a year was restated | The author, on operating profit |
| 4 | **The exchange is operating profit's**: its own conversation, the lines once with their amounts, quarters and fiscal years, at most 12 requests, none on the kind of company | Claude's proposal |
| 5 | **Where no report states a line for the whole company, the note's domestic and foreign part are added up.** Net income plus tax is never used (`docs/metric-inputs.md`) | Claude's proposal |
| 6 | **Code holds the answer against the line the report's own sums take the tax from** (`taxed`, below) | Claude's proposal |
| 7 | **It is read blind before its first run**, five periods a company | Claude's proposal, as before |

### On a small example

| Line of a made-up income statement | Amount | Pretax income |
|---|---|---|
| Income before taxes and equity earnings | 90 | No: another line stands nearer the tax |
| Equity earnings | 10 | |
| Income before income taxes | 100 | **Yes** |
| Income tax | 20 | |
| Net income | 80 | The report's own sum: 100 less 20 |

### The doubts of pretax income

Those of any figure of a period hold: `empty`, `stated`, `unknown`, `unused`, `none`, `twice`, `quoted`, `adds`, `outside`, `same`, `uneven`. Those on interest and on the operating line stay operating profit's. Two are its own:

| Key | When | What code does |
|---|---|---|
| `taxed` | A sum of a report takes the income tax from a pretax line, and the answer reads another amount for the period from another line. The newest report that states the period is asked, and none older than the one the period is read from | Refuses |
| `pretax` | As for operating profit: a year is read from a note's line, and the statement prints another amount | Refuses |

`same` lets the domestic and the foreign part stand side by side: they are two amounts, not one under two tags. `pretax` now asks the report's sums first which line the tax is taken from: it would have refused Berkshire Hathaway's right line, for operating profit too.

The approved plan had two other doubts in the place of `taxed`: that pretax income less tax is net income (`bottom`), and that the statement has another line of the same name (`scope`). `taxed` sees what both would, and also Sempra's note, which leads to net income just as well as its statement does.

### What the runs changed

Added on 2026-12-29 by Claude, not looked at by the author:

| What | Why |
|---|---|
| `taxed` asks no report older than the one the period is read from | It refused Kimberly-Clark's first quarter of 2024, 643 million, which is worked out of restated periods. Only an older report states that quarter by itself, at 781 |
| `taxed` asks the newest report that states the period | In two runs Kimberly-Clark's 2023 was read under an old tag: 2,021 million, for 1,606 in its report for 2025. Decision 3 says the latest report wins |
| A period read from the right line alone is right, whatever its amount | CoStar and Insulet print one amount in tenths of a million and later in millions |
| The words say that a quarter without an amount is mostly no gap (version 2) | Most requests of the first run looked for such quarters and quoted them from pages, which code refused |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-29 |
| 2 | The doubts of any figure of a period apart from those of operating profit, which stay as they are | Done on 2026-12-29: the 87 saved answers of `op-1` to `op-4` and the openings, judged again, are the same |
| 3 | Pretax income: its words, names, companies and doubts, tested on a scripted model | Done on 2026-12-29 |
| 4 | The 24 openings and naive answers judged by code, with no request | Done on 2026-12-29: the sums tell the line for all ten fiscal years at every company (Airbnb seven), no right line is refused, and every wrong line tried is |
| 5 | The blind readings, before any run | Done on 2026-12-29: 120 readings, `docs/readings/poc2-pretax-income-120.csv` |
| 6 | The runs: the 19 picked to tune the words, then the 24 twice with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-29: 115 of 120 readings agree, four quarters have no amount of their own, and one year was restated later |

## How it is measured

| Measure | Against |
|---|---|
| Pretax income in 120 periods, within 5%: the newest quarter, the newest and the oldest fiscal year, and two quarters drawn at random, a company | The blind readings; the five drawn companies counted apart |
| Two runs of the 24 | Each other, period by period |
| Fiscal years | The first trial's, in `data/poc/all-us-adr-0137/years.csv` |
| The pretax line under a worked-out operating profit | The run `op-4` |

The ledger stands at USD 27.11 of 55. The runs stop at USD 2.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Take the income tax itself off operating profit, and read no pretax income | Interest lowers the tax bill, so a company in debt would look better than it is |
| Let code read the line the tax is taken from, and ask no agent | Every figure is the agent's (ADR 0138), and other vocabularies may state no such sum. As a check it is worth the same |
| Ask pretax income and income tax in one conversation | One figure a conversation is the author's choice (ADR 0138) |

## Not decided here

- Income tax, the tax rate and what it means in a year of a loss, and the first gate itself.
