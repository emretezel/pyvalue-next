# ADR 0141: The second trial reads total debt, asked directly, on a shorter exchange

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-27
- **Decided by**: The author, on 2026-12-27, in the planning of that day: decisions 1 to 3. Decisions 4 to 8, the words for total debt, its doubts and the steps are Claude's proposal, approved with the plan and not yet looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md). Its decisions stand, with two widened for the new figure: the sample (decision 6) and which conversations a run holds (decision 9).
- Changed by ADR 0142 in what total debt is: financing obligations count. The sample's Deere, Ford, Caterpillar and Sempra stay in the screen.
- Changed by [ADR 0151](0151-a-conversation-opens-with-every-unique-tag-of-the-companys-reports.md) in what the opening lists (decision 5): every unique tag of the company's reports, in place of the figure's part of the lines. That record's code is not built yet.
- Changed by [ADR 0164](0164-short-term-debt-is-taken-out-of-the-second-trial.md) in decision 2: short-term debt is taken out of the code, and no run can name it. Its saved answers and its blind readings stay as a record.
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
| The lines the 64 saved answers of the runs `third` to `sixth` name | 385: 275 of the company as a whole, and 110 of a part of it. Every one of the 275 is in the shorter list as it was built. Of the 110, 56 are parts a balance sheet prints, which are listed as before, and 54 are parts only a note states, which no list held before either: the search finds them. (First written here as "348 are in that shorter list", from a count that told a part by its tag alone; corrected on 2026-12-27 with the code as built) |
| The one line the words of a borrowing do not tell | Charles Schwab's repurchase agreement liability, a line of a note. The list holds it by the words of a repurchase agreement |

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
| `adds:<tag>` (new) | A line read on a day that is the sum of other lines read on the same day, from the same report, on two days or more: a total beside its parts, where no sum of a balance sheet says so. It is raised for any figure | Asks for a reason at first; it becomes a refusal if the runs show it is never wrong |
| `held:<day>` (new) | Liabilities held for sale of a fifth of the debt read or more (ADR 0110) | Asks for a reason, or for the note's debt lines |
| `note:<tag>` | Not carried over. A debt note states many lines about the debt that are not the debt | Added only if a run shows a miss it would have caught |

Each new doubt is tried on saved answers and on the first run before it is kept, as in ADR 0140.

## The steps and their status

Each step ends with the quality gate green and the work not committed (ADR 0139, decision 11).

| # | Step | Status |
|---|---|---|
| 1 | This record; the row for this phase in ADR 0139; the status in `docs/poc2.md` and `docs/architecture.md` | Done |
| 2 | One figure becomes a figure's description, with no change of behaviour. The 64 saved answers of the runs `third` to `sixth` are judged again with no request: every day and every doubt as before | Done on 2026-12-27: `FigureSpec` and `Place` in `pyvalue.poc2.figures`, with `SHORT_TERM_DEBT` the one figure described; an answer says which figure it is of. The module of the doubts is four: `doubts`, `place_doubts`, `borrowing` and `judgement`. The saved answers judge the same, byte for byte, and the words and the tools' forms have the digests they had. `pyvalue poc2 run --figure NAME` names the figures; where none is named it is short-term debt until total debt is built. 2,523 tests |
| 3 | The shorter exchange: the opening's list, the search, what an answer gives. Then one run of the 16 on short-term debt, held against `fifth` and `sixth` | Done on 2026-12-27: `can_be_debt` in `pyvalue.poc2.figures` and `Line.asset_or_equity` in `pyvalue.poc2.lines`; `days_text` and `search_text` in `pyvalue.poc2.views`; the words on short-term debt are version 5. The run `seventh`, USD 1.23: no agreement is lost, 13 of the 16 companies cost less than half, and three long conversations keep the run's cost where it was. The results are below. 2,530 tests |
| 4 | Total debt: its words, what its opening shows, its doubts; the two companies added. Tested on a scripted model, with no request | Done on 2026-12-28: `TOTAL_DEBT` and the place `LIABILITIES` in `pyvalue.poc2.figures`, the words of every figure made from one text; `sum_beside_its_parts` in `pyvalue.poc2.doubts` and `held_for_sale` in `pyvalue.poc2.place_doubts`; Caterpillar and Sempra in `pyvalue.poc2.companies`. A run asks for total debt where it names no figure. No request was made: what a naive answer gives at the 18 companies is under "Total debt tried with no request". 2,548 tests |
| 5 | The blind readings of total debt, before any run | Done on 2026-12-28: 90 readings in `docs/readings/poc2-total-debt-90.csv`, 85 amounts and 5 `none`, committed before any model was asked for total debt |
| 6 | The runs: the 13 picked to tune the words, then all 18 twice with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-28: `debt-picked-1`, `debt-1` and `debt-2`, USD 5.10. The first run gave nothing to tune, so the words stay version 1. 87 and 89 of 90 readings agree, and the two runs differ on 18 of 760 days, all Monster Beverage's few millions. The kind of Sempra is not the same in the runs |

## How it is measured

The shorter exchange, on short-term debt:

| Measure | Against the runs `fifth` and `sixth` |
|---|---|
| Readings that agree with the blind readers' first reading, of 80 | 69 and 67 |
| Days on which the run differs from each of the two, of 672 | The two differ from each other on 21 |
| Requests, and those over 100,000 tokens | 171 and 145; 59 and 37 |
| Cost | USD 1.59 and 1.15 |

What it came to, in the run `seventh` of 2026-12-27:

| Measure | `fifth` | `sixth` | `seventh` |
|---|---|---|---|
| Readings that agree with the blind readers' first reading, of 80 | 69 | 67 | 69: the 11 that differ are the 11 of the rule of prompt 2 |
| Days that differ from `seventh`, of 672 | 1: PayPal on 2026-03-31, where `seventh` reads the 2,157 million the page gives and `fifth` 1,594 | 22: Monster Beverage 18, Charles Schwab 2, PayPal 2 | |
| The kind of company agrees, of 16 | 16 | 16 | 16 |
| Requests of the 16 conversations on short-term debt | 140 | 112 | 134 |
| Of them over 100,000 tokens | 59 | 37 | 36 |
| The first request of such a conversation, in tokens | 37,118 | 37,118 | 15,858 |
| Cost of the run | USD 1.59 | USD 1.15 | USD 1.23 |
| Of it, the conversations on short-term debt of the 13 companies other than PayPal, Monster Beverage and McDonald's | USD 0.75 | USD 0.68 | USD 0.30 |
| Those of the three | USD 0.80 | USD 0.44 | USD 0.90 |

Measured with no request, on the 16 companies and on what the conversations of `fifth` and `sixth` asked for:

| What the agent is shown | Before, in characters | After | Checked |
|---|---|---|---|
| The 16 openings | 874,537 | 227,722 | 611 of the 4,367 rows of the lists of every line are listed |
| The 60 searches of every report | 1,072,150 | 819,255 | Each of the 4,861 printed lines found is in the short form, with its report, page and line |
| What code answers to the 94 answers tried or given | 693,023 | 402,210 | Each line, where it stands and its amount is in the short form, on each of 3,968 days |

The 64 saved answers of the runs `third` to `sixth` judge as before: the views changed, and what is read did not.

### What changed while it was built

| What | Planned | Built | Why |
|---|---|---|---|
| The search | A sentence several reports print word for word is shown once, with the reports | So, and each page a line was found on is named once, under a short name the lines call it by | Shown once with its report, page and line written out at every place, the 60 searches were 1,073,321 characters where they had been 1,072,150: the places cost what the sentences saved |
| Which lines the opening lists | The liabilities side of a balance sheet, and the lines of notes whose name speaks of borrowing | A line of a balance sheet unless a sheet adds it into its assets or its equity; a line of a note whose name speaks of borrowing or of a repurchase agreement | A line no sum of a balance sheet holds is listed and not left out; and the one line of an answer that the words of a borrowing did not tell is a broker's repurchase agreements |
| The words to the model on short-term debt | Not named in the plan | Version 5 | They said the opening shows every line. An agent told so would take a line that is not listed for a line that is not there |
| The doubt of a total beside its parts (`adds`) | A named line that equals the sum of other named lines on every day all of them are stated | A line a day reads that is the sum of other lines the same day reads, from one report | A line that changed its tag is named under every tag it has had, as the rules say, and a later report states an earlier day again under the newer tag. The first form asked about Deere's long-term borrowings and four more such lines, of Deere and of Caterpillar, which are never both read on a day |
| What the opening on total debt shows on every wanted day | The liabilities side of the balance sheets | The lines among the liabilities whose name speaks of borrowing, the liabilities of a business held for sale, and the sum of the liabilities | Sempra prints 103 lines among its liabilities: 39,000 characters on every wanted day. Each of them is in the list, with its newest amount |
| The words that tell a borrowing | Not named in the plan | Notes sold to lenders are told too: senior, convertible and subordinated notes. They are told as due later than a year | PulteGroup and Northern Trust print "Senior Notes" as a line of the balance sheet, which was no borrowing by the words. Told as due later, they change nothing for short-term debt: the 64 saved answers judge as before |
| The companies of `--picked` and `--sample` | Not named in the plan | Those of the figures a run asks for: 13 and 18 for total debt, 11 and 16 for short-term debt | The sample of short-term debt stays the 16 it was |

### Total debt tried with no request

On 2026-12-28, before any reading and any run, code judged a naive answer at each of the 18 companies: one line that adds up every line of the balance sheets whose name speaks of borrowing. It is what an agent that did not think would give, and what code says of it shows what the doubts catch.

| What | Result |
|---|---|
| The 18 openings | 247,756 characters, 13,800 a company; Sempra's is the longest, 31,008 |
| `held` | Raised at Sempra from 2025-09-30 on, where the balance sheet prints 11,175 million of liabilities held for sale beside 50,420 million of debt read; and at Coeur Mining on 2016-12-31 |
| `adds` | Raised at six companies, each a total read beside its parts or the same debt under two tags in one report: Intuit's long-term debt beside its current and its later part, Caterpillar's short-term borrowings beside those of its two businesses, HP, Charles Schwab, ADP and Monster Beverage. Not raised for a line that only changed its tag |
| `above` | Refuses the naive answer at CoStar Group, PulteGroup and Intuit, where it is more than the liabilities |
| The 64 saved answers on short-term debt | Judge as before: the new doubts and the new words raise nothing there |

### What the run says

- **Nothing was lost.** The readings agree as in the better of the two runs before, and `seventh` gives the same amount as `fifth` on 671 of 672 days, where `fifth` and `sixth` differ on 21. The one day that differs is righter.
- **A short conversation costs less than half.** Amazon's fell from USD 0.17 to 0.03 and Ford's from 0.19 to 0.06: none of Amazon's requests and one of Ford's is now over 100,000 tokens, where ten and nine were.
- **A long conversation costs what it did.** PayPal, Monster Beverage and McDonald's are three quarters of the run: 55 requests, 33 of them over 100,000 tokens. What fills them is not the opening. It is the pages the agent reads to find a borrowing that only a sentence states: of what was sent in `seventh`, the pages searched and read and the statements shown are 52%, and the opening 12%.
- **So the run as a whole did not get cheaper**, against Claude's estimate of a third to a half. What would is not among the measures of this record: shorter answers of the three tools that show pages, which are the first trial's, or fewer requests in a hunt.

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
- **What is left out of the opening was not used.** Of the 385 lines the agents named in four runs, the shorter list as built holds every one the full list held. And the full list is one call away.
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

- Whether lease liabilities count as debt (ADR 0048). With it, Amazon's "financing obligations" on buildings: 8,158 million at the end of 2025, not counted now.
- Whether Caterpillar and Sempra are left out by their kind. Caterpillar is left out in all three runs, for its lending arm; Sempra in two of three, for its stake in Oncor. Neither has a blind reading of its kind.
- No figure conversation for a company its kind leaves out: for the run on every company, not for the sample.
- Shorter answers of the tools that show pages (`search_pages`, `read_page`, `show_statement`), which fill the long conversations.
- One cached opening for the figures of a company.
- A stronger model for the companies that cost most.
- Long-term debt as a figure of its own, should a metric ever read it.
- The figures of the income and the cash-flow statement (ADR 0139, phase 2).
