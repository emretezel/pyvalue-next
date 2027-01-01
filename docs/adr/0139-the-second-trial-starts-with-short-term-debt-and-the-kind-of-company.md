# ADR 0139: The second trial starts with one figure, short-term debt, and the kind of company

- **Status**: Accepted. Phase 1 is under way: its steps and their status are in the tables below. The phases are each planned on their own, and their status is kept up to date in this record.
- **Date**: 2026-12-25
- **Decided by**: The author, on 2026-12-25, in the conversation and the planning of that day: decisions 1 to 7 and 11. Decisions 8 to 10, the tools, the doubts and the phases after the first are Claude's proposal, approved with the plan and not yet looked at one by one.
- Replaces the phases of ADR 0138 and its sentence that the second trial "needs no load, check, acceptance or tool of its own". The decisions of ADR 0138, 1 to 8, stand.
- Changed by ADR 0140 in its answer form, its tools and its doubts: a sum is a sum also for a line stated by a part of the company, a day has one line, and a line printed only by parts is shown. The other decisions stand.
- Followed by ADR 0141, which adds a phase: total debt as a second figure, asked directly, tried on the 16 and two more companies. A run then holds the conversation on the kind and those on the figures it names.
- Changed by ADR 0142 in decision 3: a company with a genuine business of its own stays, also with a large lending arm or large stakes. A lender or an insurer is left out as before.
- Changed by [ADR 0164](0164-short-term-debt-is-taken-out-of-the-second-trial.md) in the figure of its first phase: short-term debt is taken out of the code. What the phase found stands as a record.
- Goes with: ADR 0070 (the agent names where a number is, code reads it), ADR 0120 (a balance quoted from the page of a report without tagged statements), ADR 0039 and ADR 0082 (which businesses are kept out of the universe).

## Context

ADR 0138 decided a second trial, `pyvalue.poc2`, in which the agent works out every figure. Its phases began by running the first trial's load and checks with an empty mapping, so that every figure a gate reads became a case.

The same day the author set a narrower first phase:

> "In the first phase of poc2, I want to try only a single figure, short-term debt. The code should ask the agent, here are all the reports of the company, historical, some are tagged, some are untagges, we need quarterly and yearly for x years, the lines we shoudl read to establish short-term debt of the company. Then back and forth conversation and final answer on which lines to read for short term debt and code should read."

On how it is tested:

> "Should we try on a small sample and let Claude Code itself check for correctness (i.e. you, not via API)."

And on the companies whose invested capital says nothing:

> "For the kind of companies you excluded above where the invested capital is not meaningful, the code should also ask the agent whether this company is such company and the agent should decide on inclusion. New tool if necessary to help agent decide on company type."

Short-term debt is one of three figures of debt, and debt is a part of invested capital: debt plus equity less cash (`docs/qarp-screen.md`). That formula misreads some kinds of business. A lender's debt is its raw material. A maker with a lending arm carries the arm's debt. A company that holds its customers' money inside its cash looks richer in idle cash than it is. A company with large stakes in others carries capital whose income is not in its operating profit.

What was read in the code and on disk that day:

| Point | Evidence |
|---|---|
| With one figure no gate can be worked out | The first trial makes a case only from a problem of a gate (`poc/cases.py`), and its gates read total debt, not short-term debt |
| Every report saved is from 2016 on | `FIRST_YEAR = 2016` in `sources/sec/index.py`: ten fiscal years and their quarters |
| Almost every US report is tagged | Seven yearly reports of all US companies have their statements in pages only: HP 2017, Square 2016, Airbnb 2021, Revolution Medicines 2020, Flutter 2024, Samsara 2022, GE HealthCare 2023. No quarterly report |
| The first trial's tools stop short of "all reports" | A tag's history shows fiscal years, not quarter ends; the search of printed pages takes every yearly report at once, and a quarterly report one at a time |
| A company's balance lines are few enough to list whole | 208 to 307 unique tagged balance lines across all 44 reports (Monster 208, Caterpillar 298, Amazon 307), of which 29 to 45 stand on a balance sheet |
| The SEC's industry code is on disk, unread | In the saved header page of a filing, for 517 of 589 filers |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Phase 1 is short-term debt alone** | The author |
| 2 | **The agent is shown every saved report of the company, tagged or in pages only, and names the lines to read** for each balance-sheet day of the ten newest fiscal years, quarter ends included. Code reads the amounts | The author |
| 3 | **A second conversation decides the kind of company.** A lender or insurer, a company with a large lending arm, one that holds client money inside its cash, and one with large stakes in other companies is **left out whole** | The author, asked between that, leaving out only the gates that read invested capital, and the agent choosing: "The whole company" |
| 4 | **Negative or near-zero equity is not the agent's call.** Code sees it from the figures year by year, and the gate's rule decides it when the gate is built | The author: "No, leave it to the gate" |
| 5 | **Untagged reports are the real ones only**: the sample has HP's of 2017 and Airbnb's of 2021. Showing tagged reports as pages only, to measure the page reading against the hidden tags, is a later phase | The author |
| 6 | **A sample of 16 companies**: 11 picked for a known difficulty and 5 drawn at random | The author |
| 7 | **Claude Code checks**, not an agent on the API. It reads the figures from the pages blind before the first run, and judges every difference after it | The author's proposal; that the reading comes before the run is Claude's |
| 8 | **The second trial gets small checks of its own for the figure, called doubts**, in place of the first trial's check of what the gates read | Claude's proposal |
| 9 | **Both conversations run for every company of the sample**, also for one the agent leaves out, so that both are measured | Claude's proposal |
| 10 | **The 11 picked companies are what the prompt and the tools are tuned on. The 5 drawn are run once, with the prompt frozen** | Claude's proposal |
| 11 | **Nothing is committed without the author's approval.** Each step ends with the quality gate green and the work uncommitted | The author: "I don't any code to be commited without approval." |

### On a small example

A made-up company prints three lines under current liabilities.

| Line of the balance sheet | 2024 | 2025 | The agent's answer |
|---|---|---|---|
| Commercial paper | 30 | 0 | Named |
| Current portion of long-term debt | 20 | 25 | Named |
| Accounts payable | 50 | 60 | Not named |
| **Short-term debt, as code reads it** | **50** | **25** | |

### The sample

| Why picked | Companies |
|---|---|
| A lending arm | Deere, Ford |
| Client money | PayPal, ADP |
| Negative equity, which must stay | McDonald's |
| Current debt stated only in a note | Amazon |
| No debt | Monster Beverage |
| One yearly report in pages only | HP (2017), Airbnb (2021) |
| Should be left out | Northern Trust, Charles Schwab |
| Drawn at random | CoStar Group, Kroger, PulteGroup, Coeur Mining, Intuit |

The five were drawn with Python's `random.Random(20261225).sample` from the 361 US companies of the universe that are neither among the first trial's 36 nor among the picked, in the order of their SEC numbers.

Northern Trust and Charles Schwab left the universe on 2026-12-21 (ADR 0082); their reports stay on disk. Schwab's were saved before the pages were, so its kind is decided from the tagged data alone.

### The tools of the agent

The author asked two things of the plan, and they shaped the tools:

> "If the balance sheet lines don't include the information how does the agent see other reports to check whether figure is in any of them?"

> "should there be a tool returning all unique tags across all reports, for the agent to decide which lines to read? Do search tools use wildcards?"

| Tool | New | What it gives |
|---|---|---|
| `list_lines` | Yes | Every unique tagged line of the company across all its reports, of the figure's kind: for short-term debt the balances of the company as a whole. One row a line: its newest printed name, its tag, whether it stands on a balance sheet or in a note only, the first and the last day it is stated, on how many of the wanted days, and its newest amount. It is in the opening words. A report in pages only has no tags and is not in it |
| `show_lines_over_time` | Yes | With nothing named: every line a balance sheet prints under current liabilities, at every wanted day, also in the opening words. With a tag or words: that line on every wanted day wherever a report states it, on a statement or in a note, and the days no report does |
| `search_all_reports` | Yes | One search of every report, yearly and quarterly, in the tagged lines and in the printed pages. One row a report: what was found, with the amount or with page and line, or that nothing was |
| `try_lines` | Yes | Code reads the lines proposed and answers with short-term debt on every wanted day, where each amount came from, and the doubts. For a day without an amount it names the reports that cover the day |
| `submit` | Yes | The lines, each with the days it holds from and to; a number quoted by page and line where no tag gives it; a reason for each doubt left. Or that it cannot tell |
| `show_company_profile` | Yes | The SEC's industry code and its words; the newest yearly balance sheet and the one five years before, each line as a share of total assets; the parts the company reports by |
| `submit_kind` | Yes | The kind, from a closed list; left out or not; the reason; and a line quoted as evidence, which code finds on the page |
| `show_statement`, `show_sum`, `search_pages`, `read_page` | No | One report's statement as printed; a total's parts; one report's pages |

A search takes words. Every word has to be found, as a part of a longer word and whatever its capitals, in the line's printed name or its tag: `borrow` finds "Borrowings" and `ShortTermBorrowings`. So no wildcard sign is needed, and none is read. `search_all_reports` adds alternatives, separated by `|`: `commercial paper | current portion debt | short-term borrow` finds a line that matches any one of the three.

### Where the balance sheet does not print the figure

| Step | Tool | What comes of it |
|---|---|---|
| Is it tagged anywhere? | `list_lines`, then `show_lines_over_time` with the tag | A note's tag is named like any line, and code reads it on every day a report states it |
| Is it printed only? | `search_all_reports` gives page and line in each report | The agent quotes page and line for that report's day; code finds the number there and reads it |
| Is it stated at all for the day? | `try_lines` lists the days still empty | The agent answers each: the company has none, which is zero, or the report does not state it, which is no amount |

A day answered "not stated" is counted and reported. It is never read as zero.

### The doubts

| Doubt | What code does |
|---|---|
| A wanted day has no amount and no answer of "none" or "not stated" | Refuses the answer |
| A day is answered "not stated" and a report states a named line for it | Refuses |
| A named line no report states; a line counted twice through its own total; an amount above total current liabilities | Refuses |
| A line under current liabilities whose printed name speaks of borrowing is not named | Asks for a reason |
| A line in a note only, whose name speaks of borrowing and of being due within a year, is neither named nor a part of a named line | Asks for a reason |
| A named line stands outside the balance sheet's current liabilities | Asks for a reason |
| A named line's printed name speaks of something else too: a lease, an accrual, "other" | Asks for a reason |
| The lines that give the amount change between two days, or the amount falls to nothing between two days that have one | Asks for a reason |

The reasons are kept in a file of the run, and are read in the check.

## The phases and their status

Each phase gets its own plan when the author asks for it. This table is kept up to date; the decisions above are not edited.

| # | Phase | Ends with | Status |
|---|---|---|---|
| 1 | Short-term debt and the kind of company on the 16 | The figures against the blind readings, the kinds, the doubts, the cost, and what differs between two runs | Planned on 2026-12-25. All six steps done by 2026-12-26. The author's verdict is open |
| 1b | Total debt, asked directly, on a shorter exchange between agent and code (ADR 0141) | Total debt against the blind readings and the first trial on 18 companies, and what the shorter exchange costs and keeps | All six steps of ADR 0141 done by 2026-12-28, and the author's two rules of ADR 0142 the same day. The author's verdict is open |
| 1c | Cash, asked directly, on the shortest exchange (ADR 0143) | Cash against the blind readings and the first trial on 20 companies, and what a conversation costs | All six steps of ADR 0143 done on 2026-12-28. The author's verdict is open |
| 1d | Equity, asked directly, checked by the balance sheet's own sum (ADR 0144) | Equity against the blind readings and the first trial on 22 companies, which completes invested capital | All six steps of ADR 0144 done on 2026-12-28. The author's verdict is open |
| 2 | A figure of the income or the cash-flow statement, where a quarter is worked out from the year to date: operating profit, asked directly (ADR 0145) | Operating profit against the blind readings and the first trial on 22 companies, by quarter and by fiscal year | All six steps of ADR 0145 done on 2026-12-29. The author's verdict is open |
| 2b | A conversation opens with every unique tag of the company's reports, the same list for every figure (ADR 0151) | Each figure against its blind readings and its last run, and what the longer opening costs | All four phases of ADR 0151 done on 2026-12-30: the six figures run once with the list for USD 9.62, read as well as before, at 2.4 times the cost, with no gate verdict changed. A fault of the conversation's code that the run showed, a kept answer replaced by a second answer of the same reply, was mended the same day. The author's verdict is open |
| 2c | A figure that cannot be below zero is never kept below zero: an answer that gives one is refused, a line stated below zero is a doubt, and the agent settles the sign (ADR 0152) | Every saved answer judged again with no request: none refused, one with the new doubt, every other verdict the same | All three phases of ADR 0152 done on 2026-12-30, with no request: of 906 saved answers none is refused, six have the new doubt, all McDonald's on cash, and four differ only in a minus now written. McDonald's was asked again on cash the same day, for USD 0.02: the same lines, kept with a reason under the doubt |
| 3 | Tagged reports shown as pages only, the page reading measured against the hidden tags | To be planned | Not planned |
| 4 | Every figure of a company, and the gates | To be planned | Not planned |
| 5 | The first trial's 36 companies, then all US companies, compared with the first trial | To be planned | Not planned |

### The steps of phase 1

| # | Step | Status |
|---|---|---|
| 1 | This record, and the status of ADR 0138 and of the architecture document | Done |
| 2 | A seam in the first trial's tools, so that the tools that only look need no case of the first trial. No change of behaviour | Done: `looking_tools` in `pyvalue.poc.agent.tools` |
| 3 | A reader of the SEC's industry code from the saved header page | Done: `filer_industry` in `pyvalue.sources.sec`; it finds a code for 517 of the 589 saved filers |
| 4 | The package `pyvalue.poc2` and its two commands, tested on a scripted model with no request | Done: 97 tests, no request made yet |
| 5 | The blind readings of the sample, finished before the first run | Done on 2026-12-25: 80 readings of short-term debt and 16 kinds, in `docs/readings/`. Fifteen companies were read before any run; Charles Schwab after its pages were fetched from the SEC on the author's word, and before the agent was run on it |
| 6 | The runs and what they found | Done on 2026-12-25 and 2026-12-26: seven runs, USD 8.70, recorded in `docs/poc2.md`. The kinds agree with the blind readings at all 16 companies in every run. Short-term debt agrees with the readers' first reading on 67 to 69 of 80 days; the others follow one rule added from the runs. Two runs of the same companies differ on 34 of 672 days, among them wrong amounts at Amazon and Ford that code kept |

## How it is measured

| Measure | Against |
|---|---|
| Short-term debt on 80 days, five a company: the newest quarter end, the newest and the oldest year-end, and two quarter ends drawn at random; at HP and Airbnb the year of the report in pages only | The blind readings, within 5% |
| The kind of each of the 16, and whether it is left out | The blind readings |
| Each difference | Read against the page by Claude Code, which says which side is right |
| The doubts and the agent's reasons | Read one by one |
| The lines and the kinds that differ between two runs of the 16 | Each other |
| The five drawn companies, run once with the prompt frozen | The same measures, apart |
| Requests and cost of a conversation | The ledger of the second trial, limited to USD 55 (ADR 0138) |

The blind readings are made by subagents of the Claude Code session, each given the figure's meaning and the saved pages written out as text, and no tag and no amount of a run.

## Why

- **One figure first shows whether the conversation works before fifteen figures are built on it.** Short-term debt is a balance, so no quarter has to be worked out from a year to date; that is why a figure of a flow is the next phase.
- **A list of every line does not depend on what the agent thinks to look for.** A search finds a wording the agent asked for. The balance sheet shows 29 to 45 of a company's 208 to 307 balance lines; the others are in the notes, where Amazon states the current part of its debt.
- **The doubts are what the first trial's check was: an agent's wrong line is silent.** They ask about what a reader of the balance sheet would ask about, and cost no request of their own.
- **A reading made before the run cannot lean on it.** The first trial's lessons were that random blind readings found the faults, and that a reader who had seen an amount agreed with it.
- **The whole company is left out because the author chose so.** Claude recommended leaving out only the gates that read invested capital.

## Consequences

- **Two packages meet**: `pyvalue.poc2` calls into `pyvalue.poc`, the sources and the statements, a new arrow which the architecture test lists.
- **The first trial's tools get a seam** and no change of behaviour; its tests hold that.
- **The sources read one more thing from a saved filing**: the industry code.
- **A company the agent leaves out is not removed from the universe** by this phase. What follows from the agent's answer is decided with the phase that works the gates.
- **Nothing is stored in the database**, and no command of the first trial changes.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The phases of ADR 0138: the first trial's load and checks with an empty mapping, every figure at once | The author wants one figure first; and with one figure no gate can be worked out, so the first trial's check has nothing to raise |
| Leave out only the gates that read invested capital | Claude's recommendation. The author chose the whole company |
| The agent finds lines by searching alone | It finds only what it thinks to search for, and reaches the quarterly reports one at a time |
| Wildcard signs or regular expressions in a search | A part of a word already matches; a pattern typed wrong finds nothing and says nothing |
| An agent on the API as the checker | The author proposed Claude Code |

## Not decided here

- What happens to a company the agent leaves out: whether a row of `excluded.csv` follows, and who confirms it.
- How large a lending arm, client money or stakes must be for a company to be left out. The agent is given the principle, and the sample shows where it draws the line.
- Whether lease liabilities count as debt (`docs/qarp-screen.md`). Short-term debt keeps the first trial's reading: a lease is no borrowing, and a line the company prints as debt with its finance leases folded in is read whole.
- Markets other than the US.
