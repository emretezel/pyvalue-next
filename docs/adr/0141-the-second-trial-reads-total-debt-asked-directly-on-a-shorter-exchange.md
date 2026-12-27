# ADR 0141: The second trial reads total debt, asked directly, on a shorter exchange

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-27
- **Decided by**: The author, on 2026-12-27, in the planning of that day: decisions 1 to 3. Decisions 4 to 8, the words for total debt, its doubts and the steps are Claude's proposal, approved with the plan and not yet looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md). Its decisions stand, with two widened for the new figure: the sample (decision 6) and which conversations a run holds (decision 9).
- Goes with: ADR 0138 (one figure of one company per conversation), ADR 0140 (how a line is read, and the checks on parts), ADR 0110 (debt is all the company owes on the day), ADR 0048 (figures that can be read two ways are kept apart).

## Context

The second trial has one figure, short-term debt. On 2026-12-27 the author asked for the next:

> "For poc2, we have recently tried one figure which was short term debt. We now need to add new figure, total debt which we can use for return on invested capital."

And, before it:

> "How can we optimize token usage without suffering correctness in poc2 for multiple figures."

What was read in the code that day:

| Point | Evidence |
|---|---|
| Every gate that reads debt reads total debt, and none reads short-term debt alone | `_DEBT` in `pyvalue.poc.screen`; gates 1, 2, 8, 9 and 13 of `docs/qarp-screen.md`, and the enterprise value |
| The first trial works total debt out as short-term plus long-term debt | `pyvalue.statements.rules` |
| The second trial is written for one figure | `FIGURE` in `pyvalue.poc2.reading`; the words, the opening, the doubts and the files all name short-term debt |
| The split between current and long-term is what the runs and the blind readers disagree on | All 11 readings of 80 that differ in the runs `fifth` and `sixth`: McDonald's 4, Charles Schwab 4, PulteGroup 2, Northern Trust 1 (`docs/poc2.md`) |

### Where the tokens go

Measured on 2026-12-27 on the ledger and the saved conversations of the runs `fifth` and `sixth`: 16 companies each, 32 conversations on short-term debt, with no request made.

| What | `fifth` | `sixth` |
|---|---|---|
| Requests, and cost | 171, USD 1.59 | 145, USD 1.15 |
| Requests whose prompt is over 100,000 tokens, which cost five times as much on Claude Haiku 5.5 | 59, USD 1.22 | 37, USD 0.82 |
| What the same tokens cost at the prices of a short prompt | USD 0.61 | USD 0.50 |
| So the price of the long prompts | USD 0.98 | USD 0.65 |
| The first request of every conversation | USD 0.11 | USD 0.10 |
| What a conversation grows by that is the model's own earlier replies, thinking included | 36% | 38% |

What is sent in those 32 conversations, 4.9 million characters without the model's thinking:

| Part | Share | What was seen in it |
|---|---|---|
| The opening words | 35.5% | 54,658 characters a company, of which the list of every line is 46,751. Every later request reads them again |
| `search_all_reports`, 60 calls | 21.8% | Of the 700,421 characters of printed lines it found, 478,924 are left when a sentence printed word for word in several reports is shown once |
| `search_pages`, 161 calls | 13.4% | |
| `try_lines`, 54 calls | 8.5% | Of the 342,600 characters of its rows, one a day, 292,917 are the names of the lines and the report's number, written again on every day |
| `read_page`, `show_statement`, `show_lines_over_time` | 15.5% | |
| The model's answers and calls, and the rest | 5.3% | |

The list of every line holds 170 to 437 lines a company. Most are assets, equity and lines of notes that have nothing to do with borrowing:

| What | Measured on the 16 |
|---|---|
| The lines on the liabilities side of a balance sheet, the lines of notes whose name speaks of borrowing, and the parts of ADR 0140 | 83,812 of the list's 747,454 characters: 11% |
| The lines the 64 saved answers of the runs `third` to `sixth` name | 385. 348 are in that shorter list |
| The 37 that are not | 36 are parts that only a note states, which the full list does not hold either, and which the search finds: Amazon's commercial paper by kind of debt 16 times, Monster Beverage's credit line 13, PayPal's short-term borrowings 5, Deere's debt of a business held for sale 2. One is a line of the company as a whole, Charles Schwab's repurchase agreement liability, which the word "repurchase" brings in |

The model's own earlier replies cannot be taken out. A conversation here is one loop of tool calls, which the API treats as one turn: the thinking of its earlier requests stays in the prompt and is billed as read, a request with some of it removed is refused, and one with all of it removed loses the reasoning (Anthropic's documentation of thinking with tool use, read on 2026-12-27).

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Total debt is a figure of its own, asked directly.** In one conversation the agent names every line that is borrowed money, current and long-term, and code adds them up. It is not worked out from short-term debt plus a long-term debt asked apart | The author, asked between the two |
| 2 | **Short-term debt runs only when a run names it.** A run asks for the kind of company and for total debt. Short-term debt stays in the code, and its saved answers are a check at no cost: total debt is never below short-term debt | The author, asked between that and always both |
| 3 | **Total debt is tried on 18 companies**: the 16 of ADR 0139, with Caterpillar and Sempra added | The author, asked between the 16, the 18 and a larger sample |
| 4 | **The code takes a figure's description** in place of the one figure it is written for. Short-term debt is the first, with its words and its saved answers unchanged | Claude's proposal |
| 5 | **The opening lists the figure's part of the lines.** The tool that lists lines still shows every line when asked with no words, and the opening says how many it leaves out | Claude's proposal |
| 6 | **Two tools say the same in fewer characters, and leave nothing out**: the search shows a sentence several reports print word for word once, with the reports; what an answer gives names each line once and writes the days as rows of amounts | Claude's proposal |
| 7 | **The shorter exchange is measured on short-term debt before total debt is built**, against the runs `fifth` and `sixth`. A measure that loses agreement with the blind readings is taken out | Claude's proposal |
| 8 | **Total debt is read blind before its first run**, on 90 days: the 80 days of short-term debt, and five each at the two companies added | Claude's proposal, as ADR 0139's decision 7 |

### On a small example

| Line of a made-up balance sheet | 2024 | 2025 | Named for total debt |
|---|---|---|---|
| Commercial paper | 30 | 0 | Yes |
| Current part of long-term debt | 20 | 25 | Yes |
| Long-term debt | 100 | 110 | Yes |
| Operating lease liabilities | 40 | 45 | No |
| Accounts payable | 50 | 60 | No |
| **Total debt, as code reads it** | **150** | **135** | |

Asked apart, short-term debt would be 50 and 25 and long-term debt 100 and 110, and the two answers would have to agree on which of them holds the current part: named in both, it counts twice; named in neither, it is lost. One answer has no such seam.

### The sample

| Added | Why |
|---|---|
| Caterpillar | It prints its debt by business. Its total debt was wrong in every state of the first trial (`docs/poc-agent.md`) |
| Sempra | 8,155 million of debt stands inside its liabilities held for sale at the end of 2025 (ADR 0110) |

All 44 reports of each are saved, with their pages. Thirteen companies are picked, and the words are tuned on them; the five drawn are run with the words frozen. Of the 18, Deere, Ford, Northern Trust and Charles Schwab are left out by their kind, so 14 reach a gate. The four are run and measured all the same (ADR 0139, decision 9). The sample of short-term debt stays the 16 it was.

### What total debt is

The words to the model, version 1, to be tuned on the picked companies.

| Rule | Why |
|---|---|
| All borrowed money the company owes on the day, whenever it falls due: short-term borrowings, commercial paper, bank loans, notes, bonds, term loans, convertible notes, the current and the long-term part | The meaning (`MEANINGS` of the first trial: "All borrowings") |
| The lines of the balance sheet are read, which carry the amount owed. A note's principal amount, its fair value and the credit not drawn are not the debt | A debt note states the same borrowing several ways |
| Never a total beside its parts | Long-term debt "including current portion" and the current portion would count the current part twice |
| A line printed as debt with finance leases folded in is read whole. Lease liabilities printed as lines of their own are not named | Short-term debt's reading (ADR 0139). Whether leases count as debt stays the author's open choice (ADR 0048, `docs/qarp-screen.md`) |
| Borrowings that stand inside another line, and that a note states, are named or quoted | As for short-term debt: PayPal's overdraft inside accrued expenses |
| Borrowings of a business held for sale are added from the note | ADR 0110 |
| A lending arm's debt is debt | The kind of company decides whether the company stays, not the figure |

The opening shows the liabilities side of the balance sheets on every wanted day, where short-term debt shows the current liabilities.

### The doubts of total debt

The doubts that hold for any figure are as they are: a day left empty, a line no report states or that states nothing on its days, a line counted twice, a number quoted for a day said to have none, the checks on parts of ADR 0140, a hole and a stretch far below both sides. The ones that depend on where a figure's lines stand change:

| Key | For total debt | What code does |
|---|---|---|
| `above` | More debt than total liabilities, where a report states them | Refuses |
| `unnamed:<tag>` | A line on the liabilities side of a balance sheet whose name speaks of borrowing, which the answer neither names nor reads through a named sum. A line named long-term is no longer passed over | Asks for a reason |
| `outside:<tag>` | A named line that no balance sheet shows among its liabilities | Asks for a reason: which line of the balance sheet holds the money |
| `mixed:<tag>` | As for short-term debt | Asks for a reason |
| `adds:<tag>` (new) | A named line that equals the sum of other named lines on every day all of them are stated: a total beside its parts, where no sum of a balance sheet says so | Asks for a reason at first; it becomes a refusal if the runs show it is never wrong |
| `held:<day>` (new) | Liabilities held for sale of a fifth of the debt read or more (ADR 0110) | Asks for a reason, or for the note's debt lines |
| `note:<tag>` | Not carried over. A debt note states many lines about the debt that are not the debt | Added only if a run shows a miss it would have caught |

Each new doubt is tried on saved answers and on the first run before it is kept, as in ADR 0140.

## The steps and their status

Each step ends with the quality gate green and the work not committed (ADR 0139, decision 11).

| # | Step | Status |
|---|---|---|
| 1 | This record; the row for this phase in ADR 0139; the status in `docs/poc2.md` and `docs/architecture.md` | Done |
| 2 | One figure becomes a figure's description, with no change of behaviour. The 64 saved answers of the runs `third` to `sixth` are judged again with no request: every day and every doubt as before | Done on 2026-12-27: `FigureSpec` and `Place` in `pyvalue.poc2.figures`, with `SHORT_TERM_DEBT` the one figure described; an answer says which figure it is of. The module of the doubts is four: `doubts`, `place_doubts`, `borrowing` and `judgement`. The saved answers judge the same, byte for byte, and the words and the tools' forms have the digests they had. `pyvalue poc2 run --figure NAME` names the figures; where none is named it is short-term debt until total debt is built. 2,523 tests |
| 3 | The shorter exchange: the opening's list, the search, what an answer gives. Then one run of the 16 on short-term debt, held against `fifth` and `sixth` | Not started |
| 4 | Total debt: its words, what its opening shows, its doubts; the two companies added. Tested on a scripted model, with no request | Not started |
| 5 | The blind readings of total debt, before any run | Not started |
| 6 | The runs: the 13 picked to tune the words, then all 18 twice with the words frozen; recorded in `docs/poc2.md` | Not started |

## How it is measured

The shorter exchange, on short-term debt:

| Measure | Against the runs `fifth` and `sixth` |
|---|---|
| Readings that agree with the blind readers' first reading, of 80 | 69 and 67 |
| Days on which the run differs from each of the two, of 672 | The two differ from each other on 21 |
| Requests, and those over 100,000 tokens | 171 and 145; 59 and 37 |
| Cost | USD 1.59 and 1.15 |

Total debt:

| Measure | Against |
|---|---|
| Total debt on 90 days, within 5% | The blind readings |
| Total debt at the year-ends | The first trial's, in `data/poc/all-us-adr-0137/years.csv`, at the companies both read. Each difference is read on the page |
| Two runs of the 18 | Each other, day by day |
| Total debt is never below short-term debt | The saved answers of `fifth` and `sixth`, at the 16 |
| Each difference | Whether it moves a gate (gates 1, 2, 8, 9 and 13, and the enterprise value) |

The ledger stands at USD 12.53 of the 55 of ADR 0138. Estimates, not measured: about USD 1 for step 3, and USD 3 to 6 for step 6.

## Why

- **One answer has no seam.** The rule that short-term debt follows the balance sheet's own split exists only because the screen adds two figures answered apart. Asked whole, a borrowing is named once, wherever the company classifies it, and the disagreement with the blind readers that phase 1 could not settle has nothing left to be about.
- **A figure nobody reads is not asked for.** One conversation a company in place of two is the largest saving there is, and it costs no correctness.
- **The price is in the long prompts, and the opening is in every prompt.** Six of every ten cents of the run `fifth` are the higher price of requests over 100,000 tokens. The opening is read again by every request, so each line taken out of it is taken out twelve times in a conversation of twelve.
- **What is left out of the opening was not used.** Of 385 lines the agents named in four runs, the shorter list lacks one that the full list holds. And the full list is one call away.
- **Saying the same in fewer characters cannot lose a figure.** The search and the try show every hit and every amount they showed before.
- **Short-term debt has a baseline, and total debt has none.** Measured first on the old figure, a loss from the shorter exchange shows as a loss. Measured on the new figure it could not be told from the figure's own difficulty.

## Consequences

- **A run's files change**: one file of amounts a figure, and the lines and the doubts say which figure they are of. `short_term_debt.csv` keeps its name, so the runs there are can still be scored.
- **`pyvalue poc2 run` asks for total debt** unless it is told otherwise, and `pyvalue poc2 score` is told which figure.
- **Each figure's words have a version of their own.** A change to the words of total debt does not make short-term debt be asked again.
- **The module of the doubts is split in two**: the doubts any figure has, and those that depend on where its lines stand.
- **An agent that needs a line outside the figure's part of the list has to ask for it.** It is told that there are such lines and how many.
- **Nothing is stored in the database**, and the first trial is unchanged.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Long-term debt as a second figure, and code adds the two | The first trial's way. Two conversations a company, and a seam between two answers. The author chose total debt asked directly |
| Short-term and long-term debt in one conversation | The exploring is shared, and code could check the seam. But one figure of one company per conversation is the author's (ADR 0138, decision 4), and no gate reads the two apart |
| A lower effort | Measured in the first trial: at high effort Claude Haiku 5.5 puts right most of what no check raises (ADR 0075) |
| Taking the model's earlier thinking out of a conversation | The API refuses a request with some of it removed |
| One cached opening shared by the figures of a company | It saves on the first request alone, 7 to 9% of a run. Worth it when a statement has several figures |
| Build total debt first, and shorten the exchange afterwards | Total debt has no baseline to measure a loss against |

## Not decided here

- Whether lease liabilities count as debt (ADR 0048).
- No figure conversation for a company its kind leaves out: for the run on every company, not for the sample.
- One cached opening for the figures of a company.
- A stronger model for the companies that cost most.
- Long-term debt as a figure of its own, should a metric ever read it.
- The figures of the income and the cash-flow statement (ADR 0139, phase 2).
