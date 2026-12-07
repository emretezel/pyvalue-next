# ADR 0049: A committed mapping file turns tags into figures, and a second pass works out the rest from the figures

- Status: Accepted. Built on 2026-12-07 in part 3 of step 5: the mapping file, its reader and the two passes. ADR 0056 adds a seventh rule, the group's total equity, and records the file's first rows. ADR 0055 settles where the file lives and its columns (`src/pyvalue/statements/decisions/mapping.csv`), and adds a direction for a tag whose sign is the figure's reverse.
- Date: 2026-12-07
- Settles: the point ADR 0041 left to steps 5 and 6, the rules that turn tags into figures and how a company's own tag is recognised.
- Differs from ADR 0041 in one line: that record said the mapping rule of each source knows the sign of a cash-flow item. The sign is the tag's (see **Signs**), and a sign typed wrong is settled by a row of this file.
- Goes with: ADR 0048 (the figures), ADR 0051 (the parts kept as facts), ADR 0053 (what the load reports). The census behind it is `docs/sec-tags.md`.

## Decision

Before the analysis began, the author asked:

> "Is it worth first to create a complete set of tags used in all SEC reports and then map them into normalised facts which the metrics can consume? If in the future a brand new tag arrives, we either change the code or have the agent map it. Probably former better."

The census answered yes (see Evidence), and on 2026-12-07 the author decided the form, changing my proposal in two points:

| # | Decision |
|---|---|
| 1 | **The mapping is a committed file**, reviewed by the author like a decisions file. A row names a tag of a vocabulary and the figure it states, or the figure it is a part of, in an order of preference |
| 2 | **A company's own tag is a row of the same file**, naming the company. The author: "For C why don't we include non standard company tags in the mapping as well?" |
| 3 | **Where a report shows two listed lines for one figure, the filing's own sums choose the total;** the order in the file decides only after that |
| 4 | **The load runs in two passes.** The first turns tags, and the parts of a line shown only split up, into figures. The second works out what no tag states, from the normalised figures of the same period and never from a tag. The author: "does it make sense the missing facts after a load is tried to be derived from loaded normalised facts for that row, as opposed to companies tags preload. This way the derivation code could be simpler." |
| 5 | **A new tag is a new row.** The load reports every main-statement line it cannot place (ADR 0053), so a new tag cannot pass unseen. An agent may propose a row; it never maps a tag at run time |
| 6 | **A sign typed wrong is settled by a row** for one company and one tag, never by the load on its own (see **Signs**) |

### The file

| Part of a row | Meaning |
|---|---|
| Vocabulary and tag | `us-gaap:Revenues`, `ifrs-full:PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities`, or a company's own tag |
| Figure, and whether the tag states it or is a part of it | `revenue`, states; `cost_of_revenue`, part |
| Order | Among the rows of one figure and vocabulary, which is read first |
| Company | Empty for a standard tag. For a company's own tag: the company as its source knows it (ADR 0041's `company_source`), because an own tag's name means something only inside one company |
| Sign | Empty, or "a negative is a sign error" (see **Signs**) |
| Note | What kind of line it is where that matters, such as a cost line that leaves out depreciation |
| Date and evidence | When the row was added, and why: the census count for a standard row, the filing and its printed label for a company's row |

The file starts from the draft of 231 rows for 41 inputs (`data/reports/analysis/sec/mapping_draft.csv`), reviewed by the author before it is committed. The mapping is kept by vocabulary, not by source: EDINET's and the European store's filings under international standards use the same tags as the SEC's 20-F filers. Where the file lives, and its exact columns, are decided with the code, in part 3's plan and its review of the package structure.

### The first pass: tags into figures

- A tag with a row is read as its figure, in the report's own currency (ADR 0050).
- Where a report shows two listed lines for one figure on a main statement, the filing's own sums say which is the total. Only where they say nothing does the order in the file decide.
- A line a main statement shows only split up is added up from its parts, which are kept as facts with their breakdown (ADR 0051). Only the parts of one breakdown are added, the ones the statement itself shows.
- A company's own tag is read only through a row that names that company.
- A figure found so is marked `stated`, `sum_of_parts` or `sign_corrected` (ADR 0052), and the facts it rests on are traced.

### The second pass: rules over figures

A short, fixed set of rules in code, kept with the figures in `pyvalue.statements`, so the same for every source. Each reads only figures of the same company and period, applies only where its own figure is absent, and marks its result `worked_out`. The trace of a worked-out figure names the facts of the figures it was worked out from.

| Figure | Rule |
|---|---|
| `gross_profit` | `revenue` less `cost_of_revenue` |
| `ebit` | `pretax_income` plus `interest_expense` less `interest_income`, where all three are stated |
| `total_liabilities` | `liabilities_and_equity` less `total_equity` less `temporary_equity`; an absent `temporary_equity` counts as none |
| `equity` (the parent's) | `total_equity` less `minority_interest`; an absent `minority_interest` counts as none |
| `total_debt` | `short_term_debt` plus `long_term_debt`, where at least one is stated; the absent one counts as none |
| `net_income`, `net_income_to_parent` | Where a report states only one of the two, the company has no minority shareholders, and the other is the same amount |

An absent line counts as none in a rule only on the balance sheet, because a balance sheet's lines add up to its totals. **Pretax income gets no rule:** net income plus tax is wrong for a company with a discontinued business. Where pretax income is not found, the first thing to look for is a missing row.

### A company's own tag

Most own tags need no row: 85% of the own-tag lines on the main statements are parts of a standard total, which is read anyway. A row is needed where a figure exists only under an own tag: about 170 pairs of a company and a figure, in 131 companies. Diageo's capital expenditure, for example, is under `PurchaseOfPropertyPlantAndEquipmentAndComputerSoftware` in all five reports of 2022 to 2026, so one row serves them all.

An agent may propose such a row. Code checks it before the author sees it: the tag is a line of the right statement, the filing's sums put it where the figure belongs, its label says what the figure means, and no standard tag of the figure is on the statement. The author approves it.

### Signs

A tagged amount carries the sign its tag's name says: a payment is a positive number under a tag called "payments". Among the figures that cannot be negative (ADR 0052), 34 figure-years of 14 companies are negative anyway, and 31 of them are a sign typed wrong with the right size, as in Disney's interest expense:

| Disney, interest expense, million dollars | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| As tagged | 1,549 | -1,973 | -2,070 | -1,812 |

| Point | Rule |
|---|---|
| The load never turns a sign by itself | A negative where the figure cannot be negative is left out and reported (ADR 0053). The fact stays as filed |
| A sign row | A row for one company and one tag can say that a negative figure under that tag is a sign error. The load then takes every negative under it as positive, marked `sign_corrected`, and leaves positive figures as they are |
| No date in the row | It holds whenever the company typed the sign wrong. A company that goes back to the right sign needs no change |
| Where it is allowed | Only on a figure that cannot be negative by its meaning: an amount paid or charged. Money going the other way has its own tag and figure. A figure that can have either sign, such as income tax, gets no sign row: a wrong sign there shows in the filing's own sums, which are reported |
| How it is made | An agent may propose it; code checks that the turned figures fit the years around them; the author approves it |

## Why

- **The complete list is long, the part to map is short.** 410,216 tags, but 61 US tags make up 80% of the balance-sheet lines, 52 of the income-statement lines and 130 of the cash-flow lines.
- **A file the author reviews is the author's "change the code"**: it is in the repository, versioned and reviewed, without a programmer's edit for each new tag.
- **Rules over figures are simpler and shared.** A rule written over tags would be written again for every vocabulary and source. Written over figures, it is written once, and the Japanese and European sources get it for free.
- **Own tags in the same file.** One file, one reader, one review. Nothing sets an own-tag row apart except the company it names.
- **The order alone picks the wrong line in a few percent.** The filing's own sums know which line is the total.
- **A sign is never guessed.** The old project learnt that a vendor's negative depreciation could be a different item, not a sign error; taking the absolute value would have been wrong. Here the filing is the company's own, but the turn is still a decision, so it is a reviewed row.

## Evidence

Measured on 2026-12-07 on the 5,718 tagged reports saved by part 1. Details in `docs/sec-tags.md`.

| Point | Measurement |
|---|---|
| Tags | 410,216: 391,015 a company's own, 12,975 US, 5,229 international, 997 other |
| Lines of the three main statements, for the report's year | 544,146, median 92 a report. Own-tag lines 42,325 (7.8%): 85% a part of a sum only, 4% both a part and a total, 215 a total only, 10% in no sum. The total above an own-tag part is a standard tag in 97% |
| Own-tag names | 12,189 on the main statements; 11,597 used by a single company, 553 by two to four, 39 by five or more |
| Figures only under an own tag | About 170 pairs in 131 companies, counted by a name pattern, so a lower bound: buybacks 53 companies, capital expenditure 26, depreciation 19, short-term debt 17, interest 15, dividends 12, cost of revenue 11, long-term debt 11 |
| Two listed lines, and the order picks a part | Revenue 59 of 839 reports, depreciation 205 of 1,183, capital expenditure 58 of 244, long-term debt 73 of 214, interest 137 of 242 |
| Labels against the figures | 380 of 92,946 printed labels lack an expected word, about 350 of them short forms such as "Total". Companies use the standard tags as defined |
| A worked-out total of liabilities | Amazon on 31 December 2025: 818,042 million of liabilities and equity less 411,065 of equity is 406,977; its four liability lines add up to the same. A third of US reports print no total of liabilities; 185 of 1,420 such reports carry a line between liabilities and equity |
| A worked-out EBIT | IBM 2025: pretax income 10,328 million, interest expense 1,935, interest income 645, so 11,618 |
| Known figures read through the draft | Apple's revenue of the year to September 2026 is 478,834 million dollars and its total assets 404,548 million; Toyota's revenue of the year to March 2025 is 48,036,704 million yen, as ADR 0041 recorded |

## Consequences

- **The draft of 231 rows is reviewed by the author** before part 3 commits it, and own-tag rows are added as the load reports figures found only under own tags.
- **The load reports** every main-statement line it cannot place, every figure found only under an own tag, and every negative where a figure cannot be (ADR 0053).
- **A new source brings its vocabulary's rows,** not new rules: EDINET's Japanese tags need rows; its tags under international standards are already there.
- **The checks of a figure run after both passes,** on what is stored.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The mapping as program code | The author's own first thought ("change the code"). A reviewed file is the same in the repository, and is read like a decisions file |
| An agent maps a new tag at run time | The author preferred it settled in the repository. An agent may still propose rows |
| Rules over tags, worked out before the figures are loaded | My first proposal. The author's question showed rules over figures are simpler and shared by every source |
| Own tags in a separate decisions file | My first proposal, out of habit. One file is simpler; the company column sets the rows apart |
| Map an own tag by its name across companies | Nobody defines an own tag's name; 11,597 of 12,189 are used by one company only |
| The order in the file alone | Picks a part in 59 of 839 reports with two revenue lines, and more for depreciation and interest |
| Turn a negative into a positive wherever a figure cannot be negative | Right for 31 of 34, wrong for the rest: Rogers' cash of -6 is an overdraft, KKR's line includes accretion |
| A sign row that names the years it holds for | Someone would have to find the years; a company that goes back to the right sign needs a second date. A negative under a figure that cannot be negative can only be a sign error, so no date is needed |

## Not decided here

- **Where the file lives and its exact columns.** Part 3's plan, with the review of the package structure.
- **EBIT where a company prints only net interest,** and EBIT's two weak spots (ADR 0048).
- **Whether an absent line in a quarterly report means zero** for the period, figure by figure. With the load of quarterly reports.
