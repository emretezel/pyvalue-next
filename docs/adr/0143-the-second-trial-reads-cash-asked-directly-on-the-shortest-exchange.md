# ADR 0143: The second trial reads cash, asked directly, on the shortest exchange

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-28
- **Decided by**: The author, on 2026-12-28: decisions 1 to 3. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md). Its decision 9 (a run holds the conversation on the kind too) becomes a choice of the run.
- Goes with: ADR 0141 (total debt, asked directly; its words and saved answers are unchanged), ADR 0048 (cash, short-term investments and long-term marketable securities are three things), ADR 0056 (restricted cash only where the balance sheet's own cash line holds it), ADR 0142.

## Context

The gates subtract cash from debt: in invested capital, in net debt and in the enterprise value. The second trial reads total debt and no cash. The author asked for it on 2026-12-28:

> "Similar to how we just designed debt for poc2, plan cash figure. We want to optimise minimum token usage to maximum figure resutls. Do not agent run debt again, focus on cash."

Measured that day on the saved reports of the 20 companies below, with no request:

| What | Total debt | Cash |
|---|---|---|
| Where the lines are | The balance sheet, notes, sentences | Mostly one to three lines of the balance sheet, stated on every day |
| The lines table and the list of an opening | 13,800 characters on average | About 1,500 to 7,700, by a rough filter of names |
| A conversation, in the run `stays-1` | 4 to 26 requests; USD 2.20 for 18 companies | To be measured |
| The forms of the tools | 14,900 characters, of which the answer's form is written twice: in `try_lines` and in `submit` | |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Cash is one figure, asked directly: cash and cash equivalents, short-term investments and long-term marketable securities.** Each line is named, so code can show the parts where a company prints them apart | The author, asked between that, cash with short-term investments, and cash alone |
| 2 | **It is tried on 20 companies**: the 18 of total debt, with PACCAR and Insulet added | The author, asked between the 20 and the 18 |
| 3 | **Debt is not asked again.** Its words, its forms and its saved answers stay as they are | The author |
| 4 | **The conversation on cash is the shortest there is.** A line of the balance sheet is shown once, with its amount on every day; there is no tool to try an answer, since `submit` gives back what the answer reads and its doubts, up to three times; and pages are searched only where the balance sheet does not settle a line | Claude's proposal |
| 5 | **A run may leave out the conversation on the kind of company** (`--no-kind`). The kinds are settled in `stays-1` | Claude's proposal |
| 6 | **Cash is read blind before its first run**, five days a company, on the days read for total debt | Claude's proposal, as ADR 0139's decision 7 |

### On a small example

| Line of a made-up balance sheet | 2025 | Cash |
|---|---|---|
| Cash and cash equivalents | 100 | Yes |
| Short-term investments | 60 | Yes |
| Long-term marketable securities | 40 | Yes |
| Stake in another company | 30 | No |
| Restricted cash, a line of its own | 5 | No |
| **Cash, as code reads it** | **200** | |

### The companies added

| Added | Why |
|---|---|
| PACCAR | Its balance sheet prints cash by business, trucks and financial services, and no amount for the company as a whole |
| Insulet | Its cash line holds restricted cash since 2021 |

They are picked, and so tuned on: 15 picked, and the five drawn as before.

### What cash is

| Case | Rule | Whose |
|---|---|---|
| Restricted cash as its own line, and the cash-flow statement's total that holds it | Out. Read whole only where the balance sheet's own cash line folds it in | ADR 0056 |
| Money and securities held for customers, printed apart | Out | Claude's reading |
| One line "Cash and short-term investments" (Caterpillar to 2019) | Read whole, never beside its part | Claude's reading |
| "Long-term investments" that mix securities with stakes in companies (PayPal) | The note's marketable securities, and not the line. The whole line only where the report says it is all securities | Claude's reading, from ADR 0048 |
| Stakes in other companies, loans, receivables | Out | ADR 0048 |
| Securities set aside for a purpose: insurance claims, a pension or decommissioning trust, a pledge | Out, unless they stand inside a printed line of marketable securities, which is read whole | Claude's reading |
| The cash of a lending arm, and of a business held for sale | In, as their debt is (ADR 0110, ADR 0141) | Claude's reading |

### The doubts of cash

The doubts any figure has hold as they are. Those of a figure's place take cash's form:

| Key | For cash | What code does |
|---|---|---|
| `above` | More than total assets | Refuses |
| `unnamed:<tag>` | A line among the assets whose name speaks of cash or marketable securities and that the answer does not name. Restricted and customers' lines are not asked about | Asks for a reason |
| `outside:<tag>` | A named line that only a note states | Asks for a reason |
| `mixed:<tag>` | A named line whose printed name speaks of restricted cash, customers or long-term investments | Asks for a reason |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-28 |
| 2 | The code no longer takes a figure for a debt: the names that tell its lines, its side of the balance sheet, the shape of its exchange. No change for debt | Done on 2026-12-28: `FigureSpec`, `Place` and `Naming` in `pyvalue.poc2.spec`; `printed_by_parts` lists a side of the balance sheet; `pyvalue poc2 run --no-kind`. The openings on both debts and the saved answers of eight runs, `third` to `seventh`, `debt-1`, `debt-2` and `stays-1`, judged before and after: byte for byte the same |
| 3 | Cash: its words, names, place and companies. Tested on a scripted model | Done on 2026-12-28: `pyvalue.poc2.cash`; PACCAR and Insulet in `pyvalue.poc2.companies`. `pyvalue poc2 run --figure cash` |
| 4 | The 20 openings and a naive answer judged by code, with no request | Done on 2026-12-28; the results are under "Cash tried with no request" |
| 5 | The blind readings, before any run | Done on 2026-12-28: 100 readings in `docs/readings/poc2-cash-100.csv`, committed before any model was asked for cash |
| 6 | The runs: the 15 picked to tune the words, then the 20 twice with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-28: four runs, USD 1.63. Cash agrees with 91 and 92 of 100 blind readings in the two full runs, at two cents a company. What was changed between the runs is under "Changed by the runs" |

### Cash tried with no request

A naive answer at each of the 20 companies: one line that adds up every line of the balance sheets whose name speaks of cash or securities that are free to spend.

| What | Cash | Total debt |
|---|---|---|
| The words of the conversation, in characters | 4,715 | 8,184 |
| The forms of its tools | 10,444 | 14,918 |
| An opening, on average | 5,877, from 3,610 (Airbnb) to 8,620 (Northern Trust) | 13,800, over the 18 |

| Seen | Changed before any request |
|---|---|
| Sempra's reports print its utilities' cash and what a new accounting rule moved, 24 parts: its opening was 17,875 characters | A part is listed only where a wanted day has no amount for the company as a whole: 5,412 |
| PACCAR states its securities under some 50 kinds of security: 36,628 characters | A breakdown by kind of security, or by how its value was measured, is no part of the company, and is not shown: 6,179 |
| CoStar Group's quarterly reports of 2022 to 2024 state only the total with restricted cash, which is zero there | The words say that this total stands in for cash on days no report states the cash line |

The naive answer is refused at CoStar Group and Insulet (days with no amount) and at Northern Trust (a total beside its parts). The lines called long-term investments at PayPal, Intuit, CoStar Group and Insulet raise `mixed`.

### Changed by the runs

The words are version 3 since the second run on the picked companies, and were frozen for the two full runs. All of this is Claude's, but for what the author confirmed after.

| Seen | Changed |
|---|---|
| The first thing most conversations did was to ask again for lines the opening listed, to see their amounts | The opening shows the lines of notes with their amount on every wanted day, and says that its two tables are every line there is |
| Caterpillar took 19 requests and USD 0.18, a third of the first run | A conversation on cash takes 12 requests at the most (`FigureSpec.most_requests`) |
| The agents looked long for the free part of securities an insurance arm holds or that are pledged | A note's line of securities is read whole where no tag states the free part apart. The author confirmed it on 2026-12-28, after the runs |
| Sempra's tag of cash held for sale holds 3,406 million of restricted cash at the end of 2025 | The words say that cash held for sale counts without its restricted cash |
| Airbnb's balance sheet of the end of 2019 is only in a report in pages. A later report tags the day's cash, and nothing its 1,061 million of securities | A new doubt, `no_sheet:<day>`: a day read from tags that no tagged balance sheet shows. It is asked of a figure among the assets only, so debt's saved answers stand |
| Northern Trust's deposits with the central bank and with other banks do not say "cash", and so were not shown | Those names count as cash, and the meaning of cash names them. The meaning was changed after the blind readings; the blind reader had counted those deposits |

## How it is measured

| Measure | Against |
|---|---|
| Cash on 100 days, within 5% | The blind readings |
| Two runs of the 20 | Each other, day by day |
| Cash and cash equivalents alone, from the lines named | The first trial's year-ends, in `data/poc/all-us-adr-0137/years.csv` |
| Requests, tokens and cost a company | Total debt's in `stays-1` |

A measure that saves tokens and loses agreement is taken out. The ledger stood at USD 21.10 of 55 before the runs and stands at USD 22.72 after them.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Three figures, one for each part | A company that prints two parts as one line has no answer for either, and the hunt for the split costs tokens. The lines named give the split where there is one |
| Code proposes the answer and the agent confirms it | It makes a plain mapping again, and an agent shown an answer tends to agree with it |
| Cash and total debt in one conversation | Debt would be asked again |

## Not decided here

- Whether the gates subtract all of it, a lending arm's cash among it.
- The same shorter exchange for total debt: it would change its forms and have it asked again.
