# ADR 0068: A proof of concept: a plain load, a check, and an agent that repairs what the check finds

- Status: Accepted. Decided by the author on 2026-12-17, in the planning of that day. The screen's document, the reader of labels, the plain load, the check and the agent were built the same day. The agent was run on three models on 2026-12-17, after the author signed in to the Claude API: against the answer key the plain load with the agent has 31 of 36 right on each model, where today's statements load has 17. The record is `docs/poc-agent.md`; go or no-go is still the author's. Three points were made more exact while building, and are listed under "Changed while it was built".
- Date: 2026-12-17
- Goes with: ADR 0038 (agents on the Claude API, the ledger, the limit), ADR 0040, ADR 0048, ADR 0050.
- Leaves as they are: ADR 0049 to ADR 0066. The statements load, its rules, its tables and `mapping.csv` are not changed by this record.
- ADR 0067 stays proposed. It is decided on the numbers this trial gives.
- Adds to ADR 0047: a second module that makes a request, for asking a model and for nothing else.

## Context

The SEC load gives 616,847 figures of 573 companies. Ten records in four days each settled one kind of irregularity with a question to the author, and many more were ahead. On 2026-12-11 the author said that this is not feasible for one person and that an agent should decide (ADR 0067, proposed).

On 2026-12-17 the author asked for a proof of concept of such an agent on a few US companies, in eight phases: the screen in plain words, tags to figures, a deterministic load, a deterministic check, an agent that writes an override, a tool that applies it, the check again, and human review for what is left.

Two numbers measured that day on `data/pyvalue.db` (the run of 2026-12-11):

| | |
|---|---|
| Companies with ten closed fiscal years | 497 of 573 |
| Of those, with every input the screen's gates read in all ten years | 246 (311 when gross profit and interest are left aside) |

No finding reports an absent figure. Microsoft has no depreciation in any of its ten years, Caterpillar no cash in four, Broadridge no pretax income in seven. A check of quality therefore starts from what the screen reads.

## Decision

| # | Point | Decided by |
|---|---|---|
| 1 | **The trial is a new, plain pipeline beside the load.** Today's load is not touched, so it can be gone back to | The author: "start again, simpler, but I do not want to lose previous rules on load in case we go back to it. Want proof of concept exercise simpler and see agent capability." |
| 2 | **Quarterly reports are read, and a figure is stored for the quarter, never for the year to date** | The author: "quarterly data is a must because we want to use often TTM figures. We are not going to store YTD figures but figures for the quarter so that they can simply be added up." |
| 3 | **Seven US companies**: Nvidia, Adobe, Microsoft, Apple, AT&T, Caterpillar, Broadridge | The author named Nvidia and Adobe and chose the mix of known companies and hard cases |
| 4 | **Code owns the order of work; the agent decides only inside a case.** A case is one company and one figure | The approved plan |
| 5 | **The agent's answer is a row in a file. It names lines of the company's own filings and holds no amount** | The approved plan |
| 6 | **Code keeps a row only when its check holds.** Nobody approves a row. A case not settled after two attempts is listed for a person | The approved plan |
| 7 | **The agent runs on the Claude API, with five tools of our own and a loop written here.** The model is a setting; the trial chooses it | The approved plan |
| 8 | **The run stops at USD 60** | The approved plan |

### Quarters

One row per quarter. A made-up company:

| Report | It prints | Stored |
|---|---|---|
| First quarter | 3 months: 100 | Q1 = 100 |
| Second quarter | 6 months: 210 | Q2 = 110 |
| Third quarter | 9 months: 300 | Q3 = 90 |
| The year | 12 months: 420 | Q4 = 120 |

- The year is 100 + 110 + 90 + 120 = 420. After the next first quarter of 130, the trailing twelve months are 110 + 90 + 120 + 130 = 450.
- A quarter is the difference of two years to date, as a cash-flow statement always needs. Where a report prints the quarter with the same amount, the row is marked as printed.
- Where a figure is stated only for the year, it is one row for the year. Rows never overlap, so every sum is a plain sum.
- A balance-sheet figure is stored on each quarter's last day. The newest report that states a period wins (ADR 0050).
- **This arithmetic is the load's own**, used as it is: `statements/periods.py` and `statements/load/years.py`. It is arithmetic, and it is tested. What the plain pipeline leaves out is the judgement: which line is the figure, signs, parts, a line in a note. That is what the agent is tried on.

### The eight phases

| # | Phase | In the trial |
|---|---|---|
| 1 | The screen in plain words | `docs/qarp-screen.md`: the 14 gates, each with what it asks, how it is worked out, which figures it reads, and over which periods. No ranking metric, no term of a source |
| 2 | Tags to figures | A plain file: a figure is read from one tag, or is the sum of several, in an order of preference. Seeded from the rows the author reviewed (ADR 0056), without their special columns. A figure worked out from other figures is a short list in code |
| 3 | Load | The yearly and quarterly reports of ten years, into quarter rows. No rule for a sign or a line |
| 4 | Check | Seven kinds of problem. Four say a figure is wrong or cannot be read: a figure a gate reads is absent in a fiscal year; the trailing twelve months cannot be formed; an amount cannot be true; the figures of a period do not add up. Three are doubts, where the figure is there and a reader has to look: a year far off both its neighbours; a figure that has an amount in some years and none in others; an amount read from a line its own statement does not show |
| 5 | The agent | The fixer, below |
| 6 | Apply | The loader reads the agent's rows before the plain file, for that company and figure, for every period |
| 7 | Check again | The same function as phase 4, on the figures with the row |
| 8 | Human review | A file of the cases not settled, each with the reason and the agent's reading |

- **Phases 4 and 7 are one function.** It gives the starting state, it is the agent's tool for trying a row, and it decides whether a row is kept. The agent is judged by the code that found the problem.
- **A case is a company and a figure.** One wrong line shows as the same problem in forty quarters. The agent sees them together, and one row mends them all.
- **The agent is asked about what the screen reads**: the ten fiscal years and the newest four quarters. Every quarter is stored. A problem only in an older quarter is counted and not sent to the agent.

### The fixer

```mermaid
flowchart LR
    files[("Saved 10-K<br/>and 10-Q files")]
    load["Load<br/>code"]
    check["Check<br/>code"]
    fixer(["Fixer<br/>model, five tools"])
    accept["Accept<br/>code"]
    rows[("The agent's rows")]
    review[("Review list<br/>for a person")]

    files --> load --> check -- "cases" --> fixer --> accept
    accept -- "kept" --> rows --> load
    accept -- "refused twice,<br/>or cannot tell" --> review
```

A box with square corners is code or data. The box with round corners is the agent.

| | |
|---|---|
| **A case gives it** | The company, the figure and its one meaning, the problems, and the figure by year and by quarter with the tag each amount rests on |
| **Its answers** | A row, or "cannot tell" |
| **A row** | One of three kinds. "Read it as these tags, each added or taken away, for these fiscal years." "Not printed": the company states no such line. "Right as loaded": the agent looked, and nothing is to change; the row is kept so that a doubt is not raised again |
| **Code keeps a row when** | Every tag is in the company's filings; the case's problems are gone; no new problem appears anywhere in the company; no other figure loses an amount. "Not printed" settles an absent figure and "right as loaded" settles a doubt, each on the agent's word; neither settles a figure that is wrong |
| **A row code refuses** | Goes back once, with the check that failed. Refused again, the case goes to review |
| **Limits** | 12 turns a case, two attempts, and the money limit of the run |

Its five tools:

| Tool | Gives |
|---|---|
| `show_statement` | One statement of one report as printed: label, tag, amounts by column, which lines add up to which |
| `search_lines` | Lines of the company's reports, notes included, by label or tag |
| `show_history` | A figure by year and by quarter: amount, the tag it rests on, the report |
| `try_row` | The check with a candidate row: which amounts change, which problems go, which appear |
| `submit` | The answer in a fixed form, with the label and the report it rests on |

Two limits, stated plainly:

- **Code can show that a row is wrong more often than that it is right.** A row that fills a gap with a plausible wrong line passes the check. So the trial's main measure is an answer key, and every "not printed" answer is listed for reading.
- **A row chooses lines.** It cannot mend a quarter that two reports' years to date make wrong. Such a case goes to review, and the trial counts them.

Two points of earlier records hold as they are: an answer rests on a line of a report, never on memory (ADR 0038), and a load never asks a model (ADR 0049). The agent's rows are saved, and the loader reads them, so the same files give the same figures.

### How the agent is run

- **The Claude API's Messages interface, with tools defined here.** The agent can do five things and nothing else. The check runs in this process, on the saved files.
- **The loop is written here**, about forty lines. The ledger, the limits and the stop at `submit` are what the SDK's documentation gives a hand-written loop for. The SDK's own retries and typed errors are used.
- **A stand-in for the model in every test.** The loop takes the model as a parameter, so no test makes a request.
- **Saved answers and a ledger** (ADR 0038). Every call is recorded with its tokens and cost. A case already answered, for the same inputs, prompt and model, is not asked again.
- **No other model answers in a model's place.** The API can pass a request that a model declines to another model. The trial compares models, so a reply from another one would spoil the measure: a declined request ends its case as not settled, and is counted.
- **A run has a folder of its own**, `data/poc/runs/<name>`, with its rows, its saved answers, every case and the figures after. The ledger is one file for all runs, so the limit cannot be spent twice. A run of the same name goes on where it stopped.
- **The model is a setting.** Built on Claude Opus 5.5 as the reference, so that a failure is the design's. Then the same cases on Claude Sonnet 5.5 and Claude Haiku 5.5. Prices of 2026-12-17 per million tokens, in and out: $4 and $20, $2 and $10, $0.10 and $0.50.

### What the trial measures

| Measure | Good when |
|---|---|
| An answer key of about 25 cases, read in the pages the companies filed, not in the tagged data: yearly figures, single quarters and the trailing twelve months | No kept row contradicts it. "Cannot tell" is a safe miss |
| Three states against that key: today's load, the plain load, the plain load with the agent | It says whether plain with the agent matches the rules or beats them |
| Gates with every input ready, before and after | It rises |
| Apple, and figures that are right | No row is written for them |
| Cost and turns per case, and cases sent to review, by model | It fits USD 100 a month and one person's time for 573 companies |

### Where it lives

| | |
|---|---|
| The code | One new package, `pyvalue.poc`. It calls `pyvalue.sources` (the readers of a saved report) and `pyvalue.statements` (the figures' names, the quarter arithmetic, the pure checks). The command line calls it. Of `pyvalue.db` it uses the name of how a row was found, which the quarter arithmetic takes, and it opens no database |
| The agent | `pyvalue.poc.agent`: the conversation in records no library owns, the one module that asks a model, the ledger, the bounded loop, what the agent is shown, its five tools, its prompt, one case from start to finish, the saved answers, the run and its files |
| The second door to the network | `pyvalue.poc.agent.model` is the only module that imports Anthropic's library. It asks a model and downloads nothing. `pyvalue.sources.http` stays the only module that downloads (ADR 0047). A test holds both |
| What it writes | Only under `data/poc/`: the figures, the cases, the agent's rows, the review list, the saved answers and the ledger. No table, no migration |
| What it adds elsewhere | A reader of the printed labels in `pyvalue.sources.xbrl`, which the load does not call |

## Changed while it was built

The record was written before the code. Three points came out differently, and each was decided by what the trial's companies showed.

| Point | As first written | As built | Why |
|---|---|---|---|
| A quarter a report prints | Taken as printed | The difference of two years to date, like every quarter | It is the load's own arithmetic (ADR 0055), and it is what makes quarters add up to the year. Nvidia prints 96,221 million for a quarter whose two years to date differ by 96,222: the amounts are rounded to millions. The row holds 96,222, and the four rows add up to the year exactly |
| The kinds of problem | Five | Seven: two doubts were added | The first run found figures that were there, plausible and wrong, which no check of the five saw. Microsoft's depreciation and amortisation was 20,000 million, read from two amounts of a note; the cash-flow statement prints its own line. Adobe's long-term debt has no amount from 2022, and the debt total went on with the short-term part alone |
| The kinds of row | Two, and "right as loaded" as an answer | Three: "right as loaded" is a row | A doubt the agent has looked into has to stay settled. Kept as a row, the answer is in the same file as every other, and the check reads it |

The first run, on 2026-12-17: 308 reports of the seven companies read in 24 seconds, 7,399 rows, 21 cases for the agent, and 63 of 91 gates that can be worked out. Against the answer key of 36 figures read in the filed pages, the plain load has 11 right, 7 wrong and 18 absent, and today's statements load 17, 4 and 15. The record of the trial is `docs/poc-agent.md`.

## Why

- **A plain pipeline shows what the agent can do.** On top of ten rules, a good result could be the rules'. Beside them, the three states can be compared on the same key.
- **A fixed workflow is easier to trust than a free agent.** Which case is worked on, when it stops and what is kept are code. The model's judgement is used where a rule cannot reach: the printed label.
- **A row is data.** It can be read, compared, replayed and taken out. A figure changed in place could not.
- **No typed amount.** The tagged amounts are exact. An agent that can only choose among them cannot invent a figure.
- **One check for three jobs** keeps the agent honest: it cannot pass by a looser standard than the one that raised the case.
- **Quarter rows that add up** make the trailing twelve months a sum of four rows, which is what the screen reads most often.

## Consequences

- **Two pipelines exist for a while.** The plain mapping repeats, in a simpler form, rows of `mapping.csv`. That is accepted for the length of the trial; step 8 decides which stays.
- **A new dependency**, Anthropic's Python library, arrives with the agent (ADR 0038 foresaw it).
- **A sign-in for the Claude API is needed** before the agent can run. The key is never written into a file of this repository.
- **Some answers cannot be checked by code**: "not printed", and a row that fills a gap. They are listed, and the answer key measures them.
- **Nothing is stored in the database.** If the trial is taken further, how its figures and the agent's rows are kept gets its own record.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The agent on top of today's load (the first plan of 2026-12-17) | The author chose the plain pipeline, to see the agent's capability by itself |
| Yearly reports only, the fiscal year standing in for the trailing twelve months | The author: quarterly data is a must |
| The Claude Agent SDK | Claude Code as a library, with files, a shell and the web: far more freedom than five tools, and no way to hold "no typed amount". Worth a second look for finding documents on the web |
| Managed Agents | Anthropic hosts the loop and a sandbox. The check and the filings are local, so nothing is gained |
| One case per problem | One wrong line gives the same problem in many periods; the agent would be asked the same question many times |
| The agent types the corrected amount | It could then invent one, and every amount would need a second reading |

## Not decided here

- Which model does the job. The trial's score decides.
- Whether the plain load replaces today's, or the agent moves on top of today's. Step 8, with the author.
- The full run on 573 companies, the blind second reader, and a mark for a figure nobody stands behind.
- Share counts with their splits, prices, untagged reports and finding documents on the web.
