# ADR 0138: A second trial: the agent derives every figure

- **Status**: Accepted as a direction. Nothing is built. The phases below were replaced on 2026-12-25 by those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md), which starts with one figure; the decisions stand.
- **Date**: 2026-12-25
- **Decided by**: The author, on 2026-12-25, in the conversation and the planning of that day: decisions 1 to 5. Decision 6 restates ADR 0070, which the author approved on 2026-12-18. Decisions 7 and 8, the outline of how it is built and the phases are Claude's proposal, approved with the plan and not yet looked at one by one.
- Goes with: ADR 0068 (the first trial), ADR 0070 (the agent names where a number is, code reads it), ADR 0038 (agents on the Claude API, the ledger, the limit).
- Leaves as they are: the first trial (`pyvalue.poc`), its figures and its records ADR 0068 to ADR 0137; the statements load; the database.

## Context

The first trial reads a company's figures with one plain mapping, a list of tags that is the same for every company. A check then looks at what the screen's gates read, and an agent is asked only about what the check raises. From 2026-12-17 to 2026-12-25 that took 70 records (ADR 0068 to ADR 0137) and gave 4,942 of the 5,278 gates of 406 US companies.

On 2026-12-25 the author questioned the design:

> "It took us several days to get us into current state, which makes me question our archictecture. Wouldn't it have been much more simpler, efficient and more correct that instead of doing deterministic load -> check -> raise -> agent fix, for each company we use agent to produce the final historical figures directly from all filings. We would provide agent the principal meaning of each figure (what we are trying to achieve big picture or capture), provide the tools to search and querty and tags/facts/amounts from any type of filing, and agent would derive the figures. Since every companies filings can be very different from each other, i.e. tags used could be very different, breakdowns could be different, accounting different, it is very hard to come up with deterministic loads."

What the conversation of that day established:

| Point | Evidence |
|---|---|
| Most of the days went on what a figure means and on figures that were plausible, wrong and raised by nothing | The prompt is at version 38; working capital alone has ADR 0118 to ADR 0137. Both are needed whoever makes the first reading |
| The meanings are now written down | `MEANINGS` and the rules of the first trial's prompt, and the code rules of ADR 0119 to ADR 0137 |
| A plain mapping per market does not scale | 406 of the universe's 1,055 companies are the US companies the trial reads; the others file under other vocabularies |
| An agent's answer is not the same twice | Three of 131 cases ended otherwise on a run with nothing changed (finding 27 of `docs/poc-agent.md`) |
| What is checked by a blind reader is a small part | 1,352 of about 73,000 amounts the gates read (1.8%); of 610 read at random, 6 were wrong |

Claude first advised against making the US figures again, since they are made and sampled. The author decided otherwise:

> "I am not worried spending more API credits and redo the US market with the new approach because eventually every quarter we will receive new data which we need to load for US and we should use the same design for all markets."

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The agent works out every figure of every company.** No plain mapping makes a first reading | The author |
| 2 | **One design for all markets, and the US is made again with it** | The author, in the words above |
| 3 | **A new package, `pyvalue.poc2`, which is still a proof of concept** until the author is happy with it and it is merged into the production part of the source tree | The author: "this new package would still be a proof of concept package until we are happy and merge into the production part of the source tree." The name is Claude's |
| 4 | **One figure of one company per conversation** | The author, asked in the planning between that, a whole company in one conversation, and both on seven companies |
| 5 | **The new trial has a ledger of its own, with a limit of USD 55** | The author: "55 usd" |
| 6 | **The agent names lines and types no amount.** Code reads the amounts for every year and quarter, works out what follows from them, runs the checks, and keeps and replays the answers | ADR 0070, restated |
| 7 | **The first trial stays as it is and is the yardstick**: its figures in `data/poc/all-us-adr-0137/` and the blind readings in `docs/readings/poc-*.csv` | Claude's proposal |
| 8 | **Claude Haiku 5.5 at high effort first**, with the first trial's limits of a case | Claude's proposal |

### On a small example

A made-up company prints "Sales 100" and "Cost of goods 60".

| Step | First trial | Second trial |
|---|---|---|
| Revenue | The plain mapping names the tag `us-gaap:Revenues`: 100 | The agent names the line "Sales": code reads 100 |
| Cost of revenue | The plain mapping names the tag `us-gaap:CostOfGoodsSold`: 60 | The agent names the line "Cost of goods": code reads 60 |
| Gross profit | Code: 100 - 60 = 40 | The same |
| The check | Asks the agent only where something looks wrong | The same checks, after the agent's answers |

### What the code already allows

Read on 2026-12-25, and the ground of the phases below:

- The first trial's load takes the plain mapping as an argument (`pyvalue.poc.load.load`), and a row of the agent is read in the mapping's place. The run holds the mapping as a setting (`Run.mapping` in `pyvalue.poc.agent.company`).
- With an empty mapping every input a gate reads has no amount, the check raises it (`checks._absent`), and each figure becomes a case for the agent.
- So the second trial needs a prompt of its own and an order of the figures. It needs no load, check, acceptance or tool of its own.

## The phases and their status

Each phase gets its own plan when the author asks for it, and ends with its own commit. This table is kept up to date; the decisions above are not edited.

On 2026-12-25 the author set a narrower first phase, and ADR 0139 holds the phases since. None of the phases below was started.

| # | Phase | Ends with | Status |
|---|---|---|---|
| 1 | The first trial's run takes its prompt and the order of its cases from the run, with no change of behaviour | Tests that hold the first trial unchanged | Replaced by ADR 0139 |
| 2 | The package `pyvalue.poc2`: the prompt, the order of the figures, the pipeline, the commands | A run on a scripted model in tests, with no request | Replaced by ADR 0139 |
| 3 | The comparison of the new figures with the first trial's and with the blind readings | A command and its file | Replaced by ADR 0139 |
| 4 | A run on the seven companies of ADR 0068, twice. The prompt is tuned here | The figures against the answer key, and the rows that differ between the two runs | Replaced by ADR 0139 |
| 5 | A run on the first trial's 36 companies | Gates, amounts, and the measured cost of a case | Replaced by ADR 0139 |
| 6 | A run on all 406 US companies | The comparison on every company | Replaced by ADR 0139 |
| 7 | A blind sample of the differences, and the verdict | Which trial is right where the two differ; go or no-go; what moves to the production tree | Replaced by ADR 0139 |

## How it is measured

| Measure | Against |
|---|---|
| Gates that can be worked out | The first trial: 4,942 of 5,278 |
| Each amount the gates read, by figure: the same within 5%, different, or in one trial only | `data/poc/all-us-adr-0137/years.csv` |
| Agreement with the blind readings that the first trial's figures agree with | `docs/readings/poc-*.csv` |
| Where the two trials differ and no reading exists | A random sample read by blind readers who see neither amount |
| Rows that differ between two runs of the same companies | The seven, run twice |
| Cost, time, how the cases ended, requests a case | The first trial's run on every US company: 1,598 cases, USD 14.86, 79 minutes with 16 agents |

## Estimates

Not measured. They rest on the first trial's cost of a case, about one US cent, and on about 15 cases a company.

| Run | Cases | Cost | Time |
|---|---|---|---|
| The seven, once | About 105 | About USD 2 | About 15 minutes with 8 agents |
| The 36 | About 540 | USD 5 to 10 | About an hour with 8 agents |
| All 406 US companies | About 6,100 | USD 60 to 100 | About 5 hours with 16 agents |

By these the limit of USD 55 covers the seven and the 36, and stops the run on all US companies before its end. A run that the limit stops keeps what its finished companies gave and goes on under the same name.

## Why

- **The meanings are the lasting part.** They were the cost of the first trial, and they hold in any design and any market. The plain mapping and the rules of the load hold for one vocabulary.
- **Naming lines keeps what code is good at.** A saved answer is replayed, so a figure does not move without a new report, a new quarter is read by the answers there are, and a rule the author changes is applied to every company by code.
- **The checks stay because an agent's wrong figure is as silent as a mapping's.** What the first trial's samples found was found by checks and blind readers, not by the reading that made the figure.
- **A package beside the first trial keeps the yardstick still.** Built inside `pyvalue.poc`, the new work could move the figures it is measured against.

## Consequences

- **Two trials exist for a while**, and `pyvalue.poc2` calls into `pyvalue.poc`: a new arrow between packages, which phase 2 adds to the architecture test.
- **Three checks read the plain mapping and may raise less with an empty one**: a line left out (`_line_left_out`), a figure read from off its statement (`_off_statement`), and a last resort stated only by a part (`_last_resort_by_part`). How much less was not measured; the comparison shows what it costs.
- **Working capital added becomes the agent's reading too.** The first trial reads it from the report's own sum (ADR 0086). The rules the author decided still apply to an agent's row: tax, pension and lending lines are taken out, and the figure is held against the page's section.
- **Nothing is stored in the database**, and no command of the first trial changes.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The agent types the amounts itself | No answer could be replayed: a figure could move with no new report, and every amount would need a second reading (ADR 0068, ADR 0070) |
| Build it inside `pyvalue.poc` | The first trial is the yardstick, and its figures could move under the work |
| A whole company in one conversation | Never measured; a company has about 42 reports, and one hard figure could use up the conversation. The author chose one figure at a time |
| Keep the US as the first trial made it and use the new design for other markets only | Claude's first advice. The author wants one design for all markets, and new US reports arrive every quarter |

## Not decided here

- The limit for the run on all US companies.
- A stronger model, if Haiku falls short on the 36.
- Whether working capital added keeps the first trial's reading from the report's own sum.
- Whether the plain mapping stays as a hint for the checks that lean on it.
- Sources other than the SEC, and reports other than the yearly and quarterly ones.
- What is merged into the production part of the source tree, and when.
