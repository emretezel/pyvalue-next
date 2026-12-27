# The second proof of concept

- Status: phase 1 is built and was run on the sample of 16 on 2026-12-25 and 2026-12-26. What the runs found is below. Whether it is good enough to build on is the author's verdict, which is open. The decisions are in [ADR 0138](adr/0138-a-second-trial-the-agent-derives-every-figure.md) and [ADR 0139](adr/0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md); the phases and their status are kept in ADR 0139. The answer form, the tools and the doubts were changed after those runs, by [ADR 0140](adr/0140-in-the-second-trial-a-sum-is-a-sum-a-day-has-one-line-and-parts-are-shown.md); the tables of this file describe them as they are now.
- This file is the record of what was built, run and found, as `docs/poc-agent.md` is for the first trial.

## What it does

For one company the code holds two conversations with a model.

| Conversation | The question | The answer | What code does with it |
|---|---|---|---|
| The kind of company | Does debt plus equity less cash say how much capital this business uses? | One of five kinds, whether the company is left out, a reason, and a line as evidence | Checks that the answer is consistent and that the evidence is where the agent says |
| Short-term debt | Which lines is it read from, on every balance-sheet day of ten fiscal years? | Lines, each read as a sum, as all together, or as "none"; numbers quoted from a page; days no report states; a reason for each doubt | Reads the amounts, raises its doubts, and keeps the answer where nothing refuses it and every doubt has a reason |

The agent types no amount (ADR 0070). A saved answer is judged again by code on every later run, with no request.

How a line is read (ADR 0140):

| | What it means |
|---|---|
| `sum` | Whichever of the tags a report states, added up, also where a tag is named for a part of the company. So one line holds every tag a line has had, and every spelling of its parts |
| `all` | The tags are only together the figure |
| `none` | The company has no short-term debt in these days: zero |
| One day, one line | No two lines may hold for the same day. An answer whose lines share a day is refused, with the lines and the days named |
| Which report | A day is read from one report: of those that state the most of the tags named, the newest |

## What the agent is shown

| View | Where | What it answers |
|---|---|---|
| The reports | Opening words | Which reports there are, tagged or in pages only |
| The lines under current liabilities, on every wanted day | Opening words, `show_lines_over_time` | Where a tag starts and stops; whether two tags are one line under two names. Asked for a tag, the tool shows the parts of the company it is stated for as well |
| Every line the company states a balance for | Opening words, `list_lines` | What there is at all, notes included |
| The parts of a liability a balance sheet prints by parts only | In both lists, as `tag[part]`, marked "by part" | Ford's debt payable within one year, for the car business and for Ford Credit, in each of the five ways its reports spell them |
| One search of every report | `search_all_reports` | Whether a figure is in any report, tagged, stated only for a part of the company, or only printed. Of the balances by a part, those of a line a balance sheet prints come first, then the largest |
| What an answer gives | `try_lines` | Short-term debt on every wanted day, where each amount came from, and the doubts |
| What kind of business it is | Opening words, `show_company_profile` | The SEC's industry, the balance sheet by share of total assets, the parts the company reports by |

## The doubts

| Doubt | Key | Effect |
|---|---|---|
| A wanted day has no amount and nothing is said of it | `empty` | Refused |
| A day is said to be not stated, and a named line gives it | `stated` | Refused |
| A named line no report states | `unknown:<tag>` | Refused |
| A line written twice, or a sum named beside a line added into it | `twice:<tags>` | Refused |
| A day that reads a line for a part of the company and for a part of that part | `twice:<tag[part]>` | Refused |
| A named line that no report states on any day it is named for | `unused:<tag>` | Refused |
| Two lines that hold for the same day | told when the answer is read | Refused |
| More short-term debt than current liabilities | `above` | Refused |
| A borrowing under current liabilities that is not named; one printed by parts only, of which no part is named | `unnamed:<tag>` | A reason |
| The report a day is read from states the line for another part of the same kind too, and the answer does not read it | `part:<tag[part]>` | A reason; at most eight, the largest first |
| A part stated with more than twice the line as a whole, which the answer names | `part:<tag[part]>` | A reason |
| A line named for other days that states more on a day than all that is read there | `left:<tag>` | A reason |
| A note's line that speaks of borrowing due within a year, and is neither named nor held by a named line | `note:<tag>` | A reason; at most eight, the largest first |
| A named line outside the current liabilities | `outside:<tag>` | A reason |
| A named line whose printed name speaks of something else too | `mixed:<tag>` | A reason |
| Days without debt between two days with debt | `hole:<day>` | A reason |
| A stretch of days under a tenth of the days on both sides | `low:<day>` | A reason |

Which lines speak of borrowing is told by their printed names and the names of their tags, by word lists in `pyvalue.poc2.doubts`. The lists hold no tag, so they are not tied to one vocabulary. They are a first version, to be tuned on the eleven picked companies.

## What was seen while building it

Read from the saved reports on 2026-12-25, with no model asked:

| Company | What its reports show |
|---|---|
| Amazon | No borrowing under current liabilities. A note states `us-gaap:LongTermDebtCurrent` on all 44 wanted days, and `us-gaap:ShortTermBorrowings` beside it |
| Deere | A balance sheet without a current part: all its liabilities in one list. Its short-term borrowings change their tag, 26 days under `us-gaap:DebtCurrent` and 20 under a tag of its own. The year-end of 2016 is dated 31 October in one report and 30 October in the next: one wanted day |
| Airbnb | Its first yearly report is in pages only. The year-end of 2019 is wanted, and no tagged report shows its balance sheet |

## The blind readings

Read on 2026-12-25, before any run (`docs/readings/poc2-short-term-debt-80.csv`, `docs/readings/poc2-kinds-16.csv`; `docs/readings/README.md` says how). 16 blind readers, one a company, about 1.7 million tokens in all, not on the ledger. Fifteen read before any run on the sample; Charles Schwab was read after its pages were fetched from the SEC, and before the agent was run on it.

| What | Count |
|---|---|
| Readings of short-term debt | 80: 64 amounts, 14 "none", 2 "not stated" |
| Kinds | 16: 12 ordinary, 2 with a lending arm (Deere, Ford) and 2 lenders (Northern Trust, Charles Schwab), the four left out |

What the readers found that a run will be held against:

| Company | What the page shows |
|---|---|
| Amazon | No debt line under current liabilities. The current portion is in the debt note, and since 2025 a sentence adds borrowings under other short-term credit facilities, 455 and 380 million, inside "Accrued expenses and other" |
| PayPal | The same until 2026: the current portion and 200 million of commercial paper stand inside accrued expenses, by a note. The newest balance sheet prints "Short-term debt" as a line |
| McDonald's | At its year-ends the balance sheet prints no current debt: commercial paper and maturities within a year are classified as long-term, because a line of credit backs them. The note states the amounts. Two quarterly reports state nothing: "not stated" |
| ADP | The current portion is one to fifteen million, in a note. The larger amount is its obligations under reverse repurchase agreements, which the reader counted as a borrowing and named the other reading |
| Deere, Ford | Balance sheets without a current part. Deere: short-term borrowings and short-term securitization borrowings. Ford: debt payable within one year, the company's and Ford Credit's |
| Kroger, HP, Coeur Mining | The current line joins debt with finance leases and is read whole; at Coeur the whole line is finance leases in four of five days |
| PulteGroup | No current part, and no line of debt due within a year: read from the table of maturities by calendar year, so the quarter-end amounts are a range |
| Northern Trust | A bank: federal funds purchased, repurchase agreements and other borrowings |
| Charles Schwab | A broker with a bank, and no current part: other short-term borrowings and Federal Home Loan Bank borrowings on the newest balance sheets, and long-term debt alone on the older ones. The reader added the notes that fall due within a year from the maturities table, and named the balance sheet's two lines alone as another reading |
| Airbnb | No debt on the day only its report in pages states, the end of 2019 |

## The first live try

On 2026-12-25, on Apple, which is not in the sample (run `try-apple`, Claude Haiku 5.5 at high effort).

| What | Result |
|---|---|
| The first request of the conversation on short-term debt | Refused by the API with status 400: "The compiled grammar is too large". Both `try_lines` and `submit` held the model to the whole form of an answer, and two strict copies of it are more than the API compiles |
| What was changed | `submit` alone is strict. What is tried is read as strictly by code (`form.parse_answer`), which tells the model what is wrong. Pinned by `tests/regression/test_poc2_one_strict_answer_form.py` |
| The kind | Ordinary, kept at the first answer: one request, USD 0.0012 |
| Short-term debt | Kept: four requests (a look and a search, two tries, the answer), USD 0.0071, 41 of 41 days read |
| The lines | Commercial paper plus the current part of term debt. For the two quarter ends of March and June 2020 the company printed its commercial paper as "Commercial paper and repurchase agreements" under another tag, and the agent named that tag for those two days |
| The opening words | About 32,000 tokens with the system words and the tools: the list of every line is most of it |

About half a cent was spent outside the ledger, on two requests made from throwaway scripts to read the API's reason for the refusal.

## The runs on the sample

Seven runs on Claude Haiku 5.5 at high effort, USD 8.70 on the ledger of 55. Code kept every answer of every run: none was refused, none ended without an answer, and no model said it could not tell.

| Run | Prompt | Companies | Kind agrees with the blind reading | Short-term debt agrees with the reader's first reading | Cost, USD |
|---|---|---|---|---|---|
| `try-apple` | 1 | Apple, not in the sample | | | 0.01 |
| `picked-1` | 1 | 10 picked, without Charles Schwab | 10 of 10 | 45 of 50 | 1.33 |
| `picked-2` | 2 | 11 picked | 11 of 11 | 46 of 55 | 1.34 |
| `drawn-1` | 2 | 5 drawn, once, the prompt frozen | 5 of 5 | 23 of 25 | 0.36 |
| `second` | 2 | All 16 again | 16 of 16 | 66 of 80 | 1.74 |
| `third` | 3 | All 16 | 16 of 16 | 69 of 80 | 2.02 |
| `fourth` | 3 | All 16 again | 16 of 16 | 67 of 80 | 1.90 |

**The kind of company held in every run.** Deere and Ford are left out for their lending arms, Northern Trust and Charles Schwab as lenders, and the other twelve stay, McDonald's with its negative equity among them. The blind readers say the same of all 16.

### What was changed between the runs

Decided by Claude from the runs, and not confirmed by the author.

| After | Change | Why |
|---|---|---|
| `picked-1` | Prompt 2: short-term debt follows the balance sheet's own split. Borrowings a company keeps inside its long-term debt line stay long-term debt, also where they fall due within a year | McDonald's classifies its commercial paper and the maturities of the year as long-term, backed by a line of credit. The run counted them at two year-ends and not at a third. The screen adds short-term and long-term debt, so naming them would count them twice |
| `picked-1` | Prompt 2: before answering "none", search every report for a borrowing that a sentence states and no line prints | Monster Beverage states 1.1 and 9.8 million drawn on a credit line in a sentence, "included in accounts payable" |
| `second` | Prompt 3: on a balance sheet without a current part, only what the company itself calls short-term is short-term debt; its notes, term loans and senior notes are long-term | PulteGroup: one run read its financial-services debt, the next named all its debt, 2,378 million at the end of 2015 against 303 |
| `second` | A new refusal: a line that states nothing on any day it is named for (`unused:<tag>`) | Amazon: the term loan of 8,000 million was named for three quarter ends of 2023 as a part that matched nothing, and a sum goes on without a line no report states |

PulteGroup is one of the five drawn companies. Since prompt 3 it is no longer a company nothing was tuned on.

### Against the blind readings

In the runs `third` and `fourth`, eleven readings differ in both, and all eleven are the rule of prompt 2: money due within a year that stands inside the long-term debt line, which the reader counted and the run does not.

| Company | Days | The reader | The run |
|---|---|---|---|
| McDonald's | 4 | 2,388 and 1,527 million at two year-ends, "not stated" at two quarter ends | None: the balance sheet prints no current borrowing |
| Charles Schwab | 4 | The balance sheet's lines plus the notes that fall due within the year, and 7 million of a lease | The balance sheet's two lines |
| PulteGroup | 2 | Financial-services debt plus the senior notes that fall due | Financial-services debt |
| Northern Trust | 1 | Short-term borrowings plus 1,400 million of advances inside long-term debt | Short-term borrowings |

In nine of the eleven the reader named the run's reading as its second one. The run `fourth` differs on two readings more: it missed Monster Beverage's two small borrowings again, which `third` found.

### Two runs of the same companies

| Runs compared | Prompt | Days the same | Days that differ | Kinds that differ |
|---|---|---|---|---|
| `picked-2` with `drawn-1`, and `second` | 2 | 615 of 672, and 3 more within 5% | 54: PulteGroup 44, Monster Beverage 5, Amazon 3, Ford 1, PayPal 1 | 0 |
| `third` and `fourth` | 3 | 638 of 672 | 34: Monster Beverage 21, Ford 8, Amazon 3, McDonald's 1, PayPal 1 | 0 |

The lines are written the same in both runs at 3 and at 4 of the 16 companies: the others reach the same amounts by other rows.

What the differing days are, read against the page where it says so:

| Company | Days | What differs | Which run is right |
|---|---|---|---|
| Amazon | Three quarter ends of 2023 | 10,900 against 18,900 million on 2023-03-31 | The larger. The page gives a current portion of 2,000, commercial paper of 7,800, other facilities of 1,100 and a term loan of 8,000. The runs `picked-2` and `third` left the term loan out; it is stated only as a part of short-term borrowings |
| Ford | 2016-03-31 | "Not stated" against 47,741 million | The amount: the note prints 1,941, 11,914, 13,655 and 20,231, which `second` quoted from the page |
| Ford | Eight quarter ends of 2019 and 2020, in `third` | 130 million, or nothing, against about 54,000 | Not read on the page. Every other day of Ford is about 50,000 million; its debt payable within a year is stated only by parts whose names changed in those years |
| PulteGroup | All 44 days, in `second` | All its debt against its financial-services debt | The smaller. Mended by prompt 3: `third` and `fourth` agree on every day |
| PayPal | 2026-03-31 | 1,594 against 2,157 million | Probably the smaller: the page prints a current portion of 1,394 and commercial paper of 200. Where the other 563 stands was not found |
| Monster Beverage | 5 and 21 days | "Not stated", a few millions, or none | Too small to matter: at most 10 million |

**None of the wrong days of Amazon and Ford is among the 80 blind readings.** Code kept each of those answers, and five days a company did not find them. Holding two runs against each other did.

### Against the first trial

The year-end amounts of `picked-2` and `drawn-1` beside the first trial's (`data/poc/all-us-adr-0137/years.csv`), at the 13 companies both read: 97 of 115 agree within 5%. Of the 18 that differ, 16 are ADP and Deere, where the second trial counts borrowings the first left out and the blind readers count too: obligations under reverse repurchase agreements and commercial paper at ADP, short-term securitization borrowings at Deere. The other two are Amazon at the end of 2020, where the second trial adds 725 million of commercial paper, not read on the page, and PayPal at the end of 2023, where the page prints the second trial's 1,249 million.

### The cost

| What | Measured |
|---|---|
| A conversation on the kind | One to four requests, USD 0.001 to 0.005 |
| A conversation on short-term debt | 3 to 23 requests, USD 0.01 to 0.68 |
| The ten cheaper companies of a run | About USD 0.02 each |
| The six dearer ones (PayPal, Ford, Amazon, Monster Beverage, McDonald's, ADP) | USD 0.10 to 0.68 each |
| A run of the 16 | USD 1.7 to 2.0, nine to ten minutes with six agents |

A request whose prompt passes 100,000 tokens costs five times as much on Haiku 5.5. The opening words are about 32,000 tokens, and every search and every table shown is carried along, so a conversation of twenty requests passes the mark. The dear companies are the ones whose debt is stated in notes and by parts.

### What the runs say

- **The kind of company is settled by one cheap conversation**, the same in seven runs and the same as the blind readers.
- **Where the balance sheet prints its short-term debt, the lines are found and are the same from run to run**: ten of the 16 companies.
- **Where the debt is stated in notes or only by parts, Haiku's answer is not the same twice**, and a wrong one is kept: Amazon's term loan, Ford's parts. No doubt of today raises them.
- **Five blind days a company are too few to find a wrong stretch.** Two runs held against each other found every fault in this record.

Not built, and Claude's proposals for what follows: a doubt for a stretch of days that stands far below or above its neighbours (Ford's 130 between two 50,000s); a doubt for a borrowing stated only for a part of the company that the answer does not name (Amazon's term loan); two runs of a company held against each other as a check of its own; a stronger model for the companies whose debt is in notes and parts; and opening words short enough to keep a conversation under 100,000 tokens.

## What is not built

- A line stated for a part of the company in a note only is found by the search, and is not in the list of every line. The parts of a liability a balance sheet prints by parts only are in the list (ADR 0140).
