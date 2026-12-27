# ADR 0140: In the second trial a sum is a sum, a day has one line, and a line stated by parts is shown

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-26
- **Decided by**: Claude proposed all five decisions on 2026-12-26, from the saved conversations of the runs `third` and `fourth`. The author approved them with the plan of that day, and has not looked at them one by one. Three things changed while the code was built, each from a measurement and none yet seen by the author: decision 5, one check added and one narrowed. They are set out under "What changed while it was built".
- Changes the answer form, the tools and the doubts of ADR 0139. The other decisions of ADR 0139 stand.
- Goes with: ADR 0070 (the agent names where a number is, code reads it; a line stated only by a part of the company is named by its part).

## Context

Two runs of the same sixteen companies, with the same words and the same model, differed on 34 of 672 days (`docs/poc2.md`). The author asked about Ford, which was right in the run `fourth` and wrong on eight days in the run `third`, 130 million in place of about 54,000:

> "As you say the problem with Ford between 3rd and 4th run seems to stem from poor protocol/tools/checks between the agent and the code. Can you plan an inprovement."

Both saved conversations were read again, request by request. The agent was not careless. Code misled it in four ways.

| # | Fault | Evidence |
|---|---|---|
| 1 | **`sum` is no sum where a line is stated by a part of the company.** The form says "whichever of the tags a report states, added up". The first trial's rule reads a row that names a part only from a report that states every tag of the row (`AgentRow.reading`) | Ford prints "Debt payable within one year" for its car business and for Ford Credit and never for the whole, and has spelled the two parts five ways since 2015. Both runs first gave the natural answer: one line that names every spelling. It read 0 of 44 days. Were `sum` a sum, it reads 33 of the 44 right at once |
| 2 | **Code gave the wrong reason.** It answered "no report states it on any of those days" for parts the reports do state | The agent of `fourth` wrote: "Single parts work when the date window is given", and both cut the answer into seven to nine periods |
| 3 | **Of two lines that hold for a day, the later replaces the earlier, in silence.** The agent of `third` meant a small third part to be added, in a line of its own for 2019 and 2020 | Code read that part alone on eight days, and said "Code would keep this answer" above 53,493, then 130, then 49,471. Two to six of sixteen answers a run have lines that overlap |
| 4 | **A line printed only by parts is hidden.** Asked for `us-gaap:DebtCurrent` over time, the tool answers "No report states a balance"; the search lists 15 of Ford's 328 balances by part, in the order of the alphabet, and not the ones wanted | Each conversation opened nine balance sheets one by one, and took 19 to 20 requests and USD 0.33 |

No doubt of ADR 0139 looks at a part of the company. So nothing was asked about the fall to 130.

## Decision

| # | Decision |
|---|---|
| 1 | **`sum` adds whichever of the lines named the report states**, for the company as a whole or for a part of it. `all` stays what it is: the lines are only together the figure |
| 2 | **One day, one line.** An answer in which two lines hold for the same day is refused, with the lines and the days named. There is no order among lines |
| 3 | **A line a balance sheet prints only by parts is shown like any other line**: in the opening words, in the list of every line, and on every wanted day |
| 4 | **Checks look at parts**: a part read beside a part of itself, a part of the same line the report states and the answer does not read, a part that states far more than the line as a whole, a line named for other days that states more on a day than all that is read there, and a borrowing printed by parts only of which no part is named. One check looks at the amounts: a stretch of days under a tenth of the days on both sides |
| 5 | **A day is read from one report**: of the reports that state the most of the lines named for the day, the newest. Parts are not gathered across reports |

### On a small example

A maker with a bank arm prints its short-term debt by the two parts only. Its report for 2024 spells the parts otherwise, and adds a third.

| Day | Maker | Bank | Other | One `sum` line naming all five spellings: before | after |
|---|---|---|---|---|---|
| 2023 | 100 | 900 | | nothing: no report states all five | 1,000 |
| 2024 | 110 | 950 | 5 | nothing | 1,065 |

| Answer | Before | After |
|---|---|---|
| Line 1: 2023 to 2024, maker and bank. Line 2: 2024, other | 2024 reads 5, and the answer is kept | Refused: lines 1 and 2 both hold for 2024 |

### The checks

| Key | What it catches | What code does | Seen at |
|---|---|---|---|
| `twice:` (widened) | A day reads a line for a part and for a part of that part, from the same report | Refuses | Ford 2019: the "Other" part of 130 million is stated again by its kind of debt |
| `part:<tag[part]>` | The report a day is read from states the same line for another part of the same kind too, with an amount, and the answer does not read it | Asks for a reason | Ford 2018-03-31: 3,751 read for the car business, 49,232 of Ford Credit not |
| `part:<tag[part]>` | The report states the line for a part with more than twice what it states for the company as a whole, so the part is not inside the line | Asks for a reason | Amazon's term loan of 8,000 million under the tag of its short-term borrowings of 1,100, left out in the run `third` |
| `left:<tag>` | A line the answer names for other days is stated on this day, with more than all the answer reads there | Asks for a reason | Ford in the run `third`: 51,179 stated, 130 read |
| `unnamed:<tag>` (widened) | A balance sheet prints a borrowing by parts only, among its current liabilities, and the answer names none of its parts | Asks for a reason | An answer of "none" for Ford would have been kept |
| `low:<day>` | A stretch of days under a tenth of the days on both sides of it. The words say which lines each is read from | Asks for a reason | Ford 2016-03-31: the report tags 1,941 of the 47,741 its page prints |
| `quoted:<day>` | A number is quoted from a page for a day on which a line read as `none` holds: the day reads zero, and nothing reads the quote | Refuses | PayPal 2017-09-30 in the run `hard-1`: 800 million quoted, zero read |

A part is "a part of that part" where it names every axis and member the other names, and more. Two parts are "of the same kind" where they name the same axes with another member. A part whose name speaks of a fair value, of what is left to draw or of interest is not the debt, and is not asked about.

### The tools

| Tool | What changes |
|---|---|
| The opening words, `list_lines` | A line a balance sheet prints only by parts is listed once for each part, as `tag[part]`, marked "by part". Only a line that some balance sheet adds into its current liabilities is listed so, or into all its liabilities where it has no current part: Ford prints 27 lines by parts, its common stock by class among them. Measured on the sample: at most 19 more rows (Ford) |
| `show_lines_over_time` | Asked for a tag, it shows the tag's parts on every wanted day as well, in place of "No report states a balance" |
| `search_all_reports` | The balances by part that it finds are listed with those a balance sheet prints first, then by amount, 30 of them, with how many more there are |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record, and the pointer in ADR 0139 | Done |
| 2 | A kind of row in the first trial that adds whichever of its lines a report states, parts included. The first trial's kinds are unchanged | Done: `RowKind.READ_ANY` in `pyvalue.poc.overrides`; the first trial's form lists `FIRST_TRIAL_KINDS`. With step 5, the load reads such a row from the reports that state the most of its lines (`_fullest` in `pyvalue.poc.load`) |
| 3 | The answer form of the second trial: `sum` as decided, lines that overlap refused, the words to the model | Done: `sum` is `read_any`; `Answer` refuses lines that share a day; a line is told "no report states it" only where none does; the words to the model are version 4 |
| 4 | The tools: parts in the list of lines, over time and in the search | Done: `printed_by_parts` and `parts_of` in `pyvalue.poc2.lines`. On the sample the lists gain 19 rows at Ford, 2 at McDonald's and at PulteGroup, 1 at Deere and at Intuit, none at the eleven others; Ford's opening words grow from 45,700 to 55,400 characters |
| 5 | The checks | Done: in `pyvalue.poc2.doubts`, with `pyvalue.poc2.parts` to tell parts apart. 2,500 tests |
| 6 | The saved answers of `third` and `fourth` judged again with no request, then the runs, recorded in `docs/poc2.md` | Done on 2026-12-26: four runs, USD 3.83. Ford and Amazon read the same in both runs of the sixteen and as the page gives them; two runs differ on 21 of 672 days, 18 of them Monster Beverage's few millions. A refusal was added from the first run (`quoted:`), and a check for a borrowing a note states by a part only was measured and taken out |

## What changed while it was built

The saved answers of the runs `third` and `fourth` were judged again with the new code before any run, with no request. Three things came of it.

| What | Planned | Built | Why |
|---|---|---|---|
| Which report a day is read from (decision 5) | The newest that states one of the lines named | Of those that state the most of the lines named, the newest | With the planned rule Amazon's short-term debt changed on three year-ends: on the last day of 2020 from 1,880 million to 1,155. The report for 2021 states that day again in the column beside its own, with the current part of its long-term debt and without the commercial paper of the note in the report for 2020 |
| A check on a stretch of days far below both sides (`low:`) | None: measured on the saved runs, it is raised on swings that are true | Built | Decision 1 itself needs it. A sum now reads a report that tags one part of a line alone, where before it read nothing and the day was refused as empty: Ford's 2016-03-31 would read 1,941 million, kept without a word. On the saved answers it is raised five times at ADP and once each at Amazon and Monster Beverage, as measured before; each costs the agent a sentence |
| A borrowing stated only by a part and not named | Asked about like a note's line | Two narrower checks: a part with more than twice the line as a whole, and a line a balance sheet prints by parts only with no part named | Ford states 328 balances by a part, its debt by every kind and segment. The first form of "more than the whole" was raised 15 times on the saved answers and was right once: the others were a fair value, the amount to repay beside the amount carried, a segment before what the group owes itself |

A fifth check came from the first run with the new form (`hard-1`): a quote for a day a line of `none` holds for (`quoted:`). It is the rule "one day, one line" for a quoted number.

A fourth thing was a mistake of the plan: `twice:` was to refuse a line that names a part and a part of that part. Ford's reports since September 2025 spell a part with one axis less than those before, so by their names the older spelling is a part of the newer, and an answer has to name both. The check looks at what a day reads from one report.

## How it is measured

| Measure | Before | After (the runs `fifth` and `sixth`) |
|---|---|---|
| Readings of short-term debt that agree with the blind readings, of 80 | 69 and 67 | 69 and 67: the same readings differ, by the rule of prompt 2 |
| Days on which two runs of the sixteen differ, of 672 | 34 | 21; without Monster Beverage's few millions, 3 where there were 13 |
| Ford's conversation: requests, and cost | 19 to 20, USD 0.33 | 12 and 7, USD 0.19 and 0.17 |
| The new doubts raised, and whether each was right | none raised | In `docs/poc2.md`: every one answered with a reason that names the page; one refusal mended a wrong day at PayPal |

The saved answers judged again, before any run:

| | `third` | `fourth` |
|---|---|---|
| Refused for lines that share a day | Ford, PayPal, McDonald's, Intuit | Deere, McDonald's |
| Days whose amount changes, of 672 | none | none |
| New doubts that find a miss | Amazon's term loan (`part:`); Amazon 2022-03-31, said to be not stated, where two named lines state 13,481 million (`left:`) | PayPal 2026-03-31, said to be not stated, where a named line states 1,394 million (`left:`) |
| New doubts to be answered with a reason | `low:` five times at ADP, once at Amazon and at Monster Beverage; `part:` once at Coeur Mining | `low:` five times at ADP, once at Amazon; `part:` once at Coeur Mining |

Ford's one-line answer, which both runs gave first and which read no day, now reads 33 of the 44 days as the run `fourth` ended with them. Code names what is left: five days with no amount since a new spelling of September 2025, the "Other" part counted twice on three days, Ford Credit not read on three days of 2018, and 2016-03-31 far below the days beside it.

The saved answers of `third` and `fourth` are judged again first, with no request: which are refused for lines that overlap, which days change under the new `sum`, which doubts are raised.

## Why

- **A form that says one thing while code does another makes the agent guess.** Each of the two agents worked out a rule of its own from what code answered, and one rule was wrong. A model that is told the truth needs fewer lines, and fewer lines leave fewer places for a slip: Ford's answer is one line, not eight.
- **An order among lines is a rule nobody sees.** "The later replaces the earlier" is a convenience of the first trial, where rows are added one case at a time. In an answer written whole it only hides which line a day is read from. Refusing costs one more try where lines overlap, and says which.
- **The agent can only name what it is shown.** A line stated by parts is on the balance sheet like any other. Hiding it made the agent open reports one by one, which is what the tools of ADR 0139 were built to spare.
- **The checks are of lines first, and of amounts where nothing else sees.** All but one name a line the answer leaves out and the amount it states. The one on amounts, a stretch far below both sides, is raised on swings that are true as well, five times at ADP. It is kept because a day on which a report tags one part of a line and prints the rest untagged shows in nothing else.

## Consequences

- The first trial gains one kind of row, which its own form does not offer. Its saved answers and its checks are unchanged.
- An answer saved before this record may read otherwise when judged again: a `sum` that named a part read only reports that state every tag, and now reads any that states one. The words to the model change, so every company is asked again.
- A `sum` may now read a part and miss its neighbour where a report spells the neighbour in a way the answer does not name, or prints it untagged. The checks `part:` and `low:` are there for it.
- A day may be read from an older report where it states more of the lines named than a newer one that states the day again. A figure restated in the newer report is then not read; for a balance of debt that is rare, and a report that leaves a line out of its second column is common.
- Lines that overlap were a short way to write "none, except in these quarters". Such an answer now names each stretch of days.

## Alternatives considered

- **Keep the order among lines, and show it**: say in the answer to `try_lines` which line each day is read from. Rejected: the agent of `third` was shown the fall to 130 and did not react; a refusal cannot be passed over.
- **Gather the parts of a day across reports.** Rejected: a later report states the same day again under its own spelling, so a line that names both spellings would count the part twice.
- **A reader of the second trial's own, apart from the first trial's load.** Rejected for now: the next phase reads a flow by quarters, which the first trial's load does, and one place should say what a row means.
- **A short name for each part**, so that the agent need not write a long breakdown. Not done: a part written otherwise than a report writes it is refused since the run `picked-2`, and a short name would make a saved answer harder for a person to read.

## Not decided here

- A borrowing that only a sentence of a note states, inside another current line: PayPal's bank overdraft, its drawing under the Paidy agreement. A check for it was measured: raised about 30 times a run on the sample and right once. What finds it is the agent's search, which is not the same twice.

- Running each company twice and treating a difference as a doubt.
- A stronger model for the companies that cost most.
- Shorter opening words, so that a conversation stays under 100,000 tokens.
