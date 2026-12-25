# The second proof of concept

- Status: phase 1 is built, the blind readings are made, and the conversations were tried live on one company outside the sample. The runs on the sample are not recorded here yet. The decisions are in [ADR 0138](adr/0138-a-second-trial-the-agent-derives-every-figure.md) and [ADR 0139](adr/0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md); the phases and their status are kept in ADR 0139.
- This file is the record of what was built, run and found, as `docs/poc-agent.md` is for the first trial.

## What it does

For one company the code holds two conversations with a model.

| Conversation | The question | The answer | What code does with it |
|---|---|---|---|
| The kind of company | Does debt plus equity less cash say how much capital this business uses? | One of five kinds, whether the company is left out, a reason, and a line as evidence | Checks that the answer is consistent and that the evidence is where the agent says |
| Short-term debt | Which lines is it read from, on every balance-sheet day of ten fiscal years? | Lines, each read as a sum, as all together, or as "none"; numbers quoted from a page; days no report states; a reason for each doubt | Reads the amounts, raises its doubts, and keeps the answer where nothing refuses it and every doubt has a reason |

The agent types no amount (ADR 0070). A saved answer is judged again by code on every later run, with no request.

## What the agent is shown

| View | Where | What it answers |
|---|---|---|
| The reports | Opening words | Which reports there are, tagged or in pages only |
| The lines under current liabilities, on every wanted day | Opening words, `show_lines_over_time` | Where a tag starts and stops; whether two tags are one line under two names |
| Every line the company states a balance for | Opening words, `list_lines` | What there is at all, notes included |
| One search of every report | `search_all_reports` | Whether a figure is in any report, tagged, stated only for a part of the company, or only printed |
| What an answer gives | `try_lines` | Short-term debt on every wanted day, where each amount came from, and the doubts |
| What kind of business it is | Opening words, `show_company_profile` | The SEC's industry, the balance sheet by share of total assets, the parts the company reports by |

## The doubts

| Doubt | Key | Effect |
|---|---|---|
| A wanted day has no amount and nothing is said of it | `empty` | Refused |
| A day is said to be not stated, and a named line gives it | `stated` | Refused |
| A named line no report states | `unknown:<tag>` | Refused |
| A line written twice, or a sum named beside a line added into it | `twice:<tags>` | Refused |
| More short-term debt than current liabilities | `above` | Refused |
| A borrowing under current liabilities that is not named | `unnamed:<tag>` | A reason |
| A note's line that speaks of borrowing due within a year, and is neither named nor held by a named line | `note:<tag>` | A reason; at most eight, the largest first |
| A named line outside the current liabilities | `outside:<tag>` | A reason |
| A named line whose printed name speaks of something else too | `mixed:<tag>` | A reason |
| Days without debt between two days with debt | `hole:<day>` | A reason |

Which lines speak of borrowing is told by their printed names and the names of their tags, by word lists in `pyvalue.poc2.doubts`. The lists hold no tag, so they are not tied to one vocabulary. They are a first version, to be tuned on the eleven picked companies.

## What was seen while building it

Read from the saved reports on 2026-12-25, with no model asked:

| Company | What its reports show |
|---|---|
| Amazon | No borrowing under current liabilities. A note states `us-gaap:LongTermDebtCurrent` on all 44 wanted days, and `us-gaap:ShortTermBorrowings` beside it |
| Deere | A balance sheet without a current part: all its liabilities in one list. Its short-term borrowings change their tag, 26 days under `us-gaap:DebtCurrent` and 20 under a tag of its own. The year-end of 2016 is dated 31 October in one report and 30 October in the next: one wanted day |
| Airbnb | Its first yearly report is in pages only. The year-end of 2019 is wanted, and no tagged report shows its balance sheet |

## The blind readings

Read on 2026-12-25, before any run (`docs/readings/poc2-short-term-debt-75.csv`, `docs/readings/poc2-kinds-15.csv`; `docs/readings/README.md` says how). 15 blind readers, one a company, about 1.6 million tokens in all, not on the ledger.

| What | Count |
|---|---|
| Readings of short-term debt | 75: 60 amounts, 13 "none", 2 "not stated" |
| Kinds | 15: 12 ordinary, 2 with a lending arm (Deere, Ford) and 1 bank (Northern Trust), the three left out |
| Companies without a reading | Charles Schwab: no page of its reports is saved |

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

## What is not built

- A blind reading of Charles Schwab.
- A line stated only for a part of the company is found by the search, and is not in the list of every line.
