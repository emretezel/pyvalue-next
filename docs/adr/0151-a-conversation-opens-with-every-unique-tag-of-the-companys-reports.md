# ADR 0151: A conversation opens with every unique tag of the company's reports

- **Status**: Accepted. Only this record is written. Its phases and their status are in the table below.
- **Date**: 2026-12-30
- **Decided by**: The author, on 2026-12-30: decisions 1, 2 and 3. Decisions 4 to 7 and the phases are Claude's proposal, approved with the plan and not looked at one by one.
- Supersedes decision 5 of [ADR 0141](0141-the-second-trial-reads-total-debt-asked-directly-on-a-shorter-exchange.md) (the opening lists the figure's part of the lines and counts the rest), and with it what ADR 0143 changed after its first runs: that the opening says its two tables are every line there is. The words on equity say the same. Until phase 2 is built the code does what those records say.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: ADR 0138 (the agent names lines, and no list of tags tells it which), ADR 0140 (a line a statement prints by parts of the company).

## Context

A conversation of the second trial opens with the lines that can be the figure. Which lines those are is told by words in their names: "cash", "marketable securit", "borrow". The opening says how many lines it leaves out, and a tool lists them.

Nothing proves that the lines picked are all there are, and once they were not. Northern Trust prints its deposits with the central bank apart from its cash. Their name does not say "cash", so the opening did not show them, and the blind reading found it (ADR 0143). The fix was one more word in the filter. A name the sample does not use is not found that way.

The author asked on 2026-12-30:

> "what if before the very first prompt, code runs a tool to build a uniqe set of all tags in all filings (10 years) and passes them to agent as candidates?"

> "I rather send some more tokens but avoid a figure not being found."

Claude's first plan picked the tags by the statement a figure stands on, with the notes below. The author refused it:

> "To simply just return all unique tags, on all statements types and all notes, don't make statement type dependend on figure,"

Asked whether today's small table of amounts by day should stay above that list, the author chose to keep it.

### Measured that day, with no request

Where the tags stand that agents named in every saved, kept answer of every run:

| Figure | Tags named | Stated only for a part of the company, in no list today | Not in the opening the agent was given, as today's filter picks it |
|---|---|---|---|
| Total debt | 157 | up to 45 | 2, in notes |
| Short-term debt | 67 | up to 14 | 0 |
| Cash | 107 | up to 9 | 9: 4 on a balance sheet, 5 in notes |
| Equity | 38 | 0 | 0 |
| Operating profit | 57 | up to 4 | 2, in notes |
| Pretax income | 36 | 0 | 0 |
| Income tax | 27 | 0 | 0 |

"Up to" because some of those tags are named with an older spelling of a part that a list does show. The others the agents found with a search: Amazon's commercial paper is stated by instrument only, and so are lines the agents named at PayPal, Monster Beverage and McDonald's.

One list of every unique tag, one row a tag, on five companies:

| Company | Reports | Unique tags | Of them in notes only | The list, in characters | Tags stated for parts only | Their rows, in characters |
|---|---|---|---|---|---|---|
| Airbnb | 24 | 382 | 278 | 64,900 | 70 | 11,000 |
| Ford | 44 | 521 | 365 | 85,500 | 516 | 85,600 |
| PayPal | 44 | 561 | 407 | 99,500 | 172 | 29,100 |
| Caterpillar | 44 | 595 | 468 | 103,600 | 277 | 46,100 |
| Sempra | 44 | 965 | 649 | 167,300 | 860 | 132,900 |

An opening is 4,000 characters (Airbnb, cash) to 31,000 (Sempra, total debt) today. By the ledger a token is about 2.4 characters: the first request of Airbnb's conversation on cash was 8,026 tokens for about 19,000 characters of instructions, tools and opening. So the first request of a conversation on cash becomes about:

| Company | Today | With the list, without the tags stated for parts only | With them |
|---|---|---|---|
| Airbnb | 8,000 tokens | 35,000 | 40,000 |
| Ford | 9,000 | 44,000 | 80,000 |
| PayPal | 10,000 | 51,000 | 63,000 |
| Caterpillar | 9,000 | 52,000 | 71,000 |
| Sempra | 9,000 | 79,000 | 134,000 |

These are worked out from the characters, and no request was made.

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The opening lists every unique tag of every yearly and quarterly report the company has saved**: the balance sheet, the income statement, the cash-flow statement and every note. One row a tag | The author |
| 2 | **The list is the same for every figure.** No figure names a statement, and no name leaves a tag out | The author, in place of Claude's plan, which picked the tags by the figure's statement |
| 3 | **Above the list the opening keeps today's table of amounts by day**, for the lines whose name speaks of the figure. A name picks which amounts are printed, never which tags are candidates | The author, asked between this, the list alone, and amounts for every tag |
| 4 | **A tag stated only for a part of the company is a row too**, marked "by parts" with the number of its parts. The agent sees the parts with `show_lines_over_time` | Claude's reading of "all unique tags" |
| 5 | **The doubts are unchanged.** They go by a line's name and by where it stands, not by what the opening shows, so every saved answer is judged as before | Claude's proposal |
| 6 | **The words of each figure say what the opening shows**, and no longer say that its tables are every line there is. The version of each goes up, so every company is asked again at the figure's next run | Follows from decision 1 |
| 7 | **It is measured against the blind readings already made.** Agreement that falls at a figure is put to the author | Claude's proposal |

### On a small example

A made-up company, in the conversation on cash:

| Line | Where it stands | In the opening today | In the opening after |
|---|---|---|---|
| Cash 100 | Balance sheet | Yes, with its amount on every day | The same, and a row of the list |
| Deposits with the central bank 40 | Balance sheet | No | A row of the list |
| Revenue 500 | Income statement | No | A row of the list |
| Marketable securities inside other assets 30 | Note | Yes, with its amount on every day | The same, and a row of the list |
| Fair value of level 2 assets 70 | Note | No | A row of the list |
| Commercial paper 20, stated by instrument only | Note, by parts | No, and no tool lists it | A row of the list, marked "by parts" |

### A row of the list

| It says | For example |
|---|---|
| The printed name, as the newest report that states the tag prints it | Cash and cash equivalents |
| The tag | `us-gaap:CashAndCashEquivalentsAtCarryingValue` |
| Where it stands | Balance sheet, income statement, cash-flow statement, or a note only |
| What it states | A balance on a day, or an amount for a period |
| The first and the last date it is stated for | 2019-12-31 to 2026-09-30 |
| Its newest amount | 7,272 million |

A tag two reports write under two names of the company's own is one row, as it is one line today (`mapping.tag_key`). A tag that states an amount for a period is listed in a conversation on a balance too, and the other way round: code refuses a tag that states nothing for the figure, as it does today.

## The phases and their status

Each phase gets its own plan when the author asks for it. Nothing is committed without the author's word.

| # | Phase | Ends with | Status |
|---|---|---|---|
| 1 | This record | The decisions, the measures and the phases written down | Done on 2026-12-30 |
| 2 | The code | One function that gathers every unique tag of a company's reports, and its text; both openings end with it; the words of `list_lines`; the words and the version of each figure; what the opening no longer uses deleted. Tested on a scripted model, with no request | Done on 2026-12-30: `pyvalue.poc2.tags`, `views.tags_text`, `Desk.tags`. A tag of the list is an amount of money for a day or a period a statement of its report shows, which is what an answer can be read from: share counts and amounts per share are not in it. A tag that states a balance in some reports and a period's amount in others is two rows (Sempra has six). The count of the lines left out is all the opening lost. Total debt is version 3, short-term debt 6, cash 4, equity 5, operating profit 5, pretax income 3, income tax 2. The openings as built are in `docs/poc2.md`, "Every tag in the opening". 2,820 tests |
| 3 | Checked with no request | Every opening of every company and figure built and measured in tokens, the largest held against the model's window; every tag a saved answer names found in the list; the saved answers judged again, byte for byte the same | Done on 2026-12-30, with no request. The 3,876 tags of 757 kept answers are all in their company's list. All 762 saved answers are judged as before phase 2. 434 openings were built, 62 companies by 7 figures: a first request is 61,000 to 67,500 tokens at the median and 155,000 to 187,000 at Sempra, and three companies start above 100,000 on every figure. A token is 1.94 characters of the list, measured on the ledger, and not the 2.4 this record reckoned with: its table of first requests is about a quarter too low. The largest request priced is 339,463 tokens, in a window of 1,000,000. One pass of the six figures is priced at USD 10.62, against 4.18 as held. The tables are in `docs/poc2.md`, "Checked with no request" |
| 4 | The runs | Cash first, then total debt, equity and the three figures of a period, each against its blind readings and its last run; recorded in `docs/poc2.md` | Done on 2026-12-30: one pass, 144 conversations on 28 companies, USD 9.62. Equity, pretax income and income tax are the same on every day and period as in their last runs; operating profit agrees with the blind readings as before; cash with 91 of 100 where it was 92, for a day now read like its neighbours; total debt with 89 of 90 where it was 88. None of the 66 gate verdicts of 22 companies changed. As the run first ended McDonald's three had, to not worked out: its kept answer on total debt was replaced by an empty second `submit` of the same reply, a fault of the conversation's code. It was mended the same day, so that the first answer code can keep is the conversation's answer, and McDonald's was asked again for 12 cents. The list was used for the cash of a business held for sale at four companies. The pass cost 2.4 times what the same conversations cost before. The tables are in `docs/poc2.md`, "The runs with the list" |

Claude's estimate for phase 4, not measured: USD 8 to 15 for one pass of the six figures. The saved conversations of the newest run of each (`debt-2`, `cash-3`, `equity-4`, `op-4`, `pt-3`, `tax-2`) took USD 3.74. The ledger stands at USD 29.01 of 55.

## How it is measured

| Measure | Against |
|---|---|
| Every tag named in a saved, kept answer | The list of its company: none may be missing |
| Each figure on the days and periods read blind | The blind readings in `docs/readings/`, within 5%, and the figure's last run |
| The first request of every conversation, in tokens | 100,000, above which a request costs five times as much on Claude Haiku 5.5, and the model's window |
| What a run costs | The figure's last run |

## Consequences

- **A tagged line can no longer be missing from what the agent is shown.** That is what the author asked for.
- **Sempra's conversations start above 100,000 tokens**, and Ford's close to it. Every request of such a conversation costs five times as much.
- **Whether the largest opening leaves room in the model's window to read pages is not known.** Sempra's conversation on cash took eleven requests and 37 tool calls on today's opening. Phase 3 measures it before any run.
- **Every saved answer is asked again** at the next run of its figure, since the words change.
- **The agent reads far more that is not the figure.** At Caterpillar 468 of 595 tags stand in notes only: fair values, maturities, costs. Whether that makes it pick worse is what phase 4 measures.

## Not fixed by this

- A number only a page prints. Airbnb's securities at the end of 2019 have no tag in any report, and one run of two left them out.
- A judgement on what a line holds: an insurance arm's securities, stakes counted as cash.

## Not known

When the list of every line was cut from the opening on debt (ADR 0141), agreement with the blind readings did not fall: 69 and 67 of 80 before, 69 after, and the shorter list held every line of the company as a whole that the agents had named. So on the present sample the gain may be small. The list is insurance for names the sample does not use.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The tags of the statement the figure stands on, with notes picked by name: Claude's first plan | The author wants one list for every figure, and nothing that depends on the figure |
| The statement's tags and no notes | The agents named tags that only a note states for five of the seven figures |
| The list alone, with no amounts by day | Most conversations would ask for the amounts first. The first openings on cash listed the notes' lines without their amounts, and that is what most conversations did (ADR 0143) |
| Every tag with its amount on every day and period | About 115,000 characters at Airbnb and 235,000 at Caterpillar, before the tags stated for parts only |
| Leaving the tags stated for parts only to the search, as today | They are unique tags, and up to 45 of the 157 tags named on total debt are of this kind |
| More words in the filters of names | It mends the name that was found missing and not the next one |
