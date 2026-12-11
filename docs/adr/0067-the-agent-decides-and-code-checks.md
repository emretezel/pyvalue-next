# ADR 0067: The agent decides how a company's statements are read, and code checks it

- Status: **Proposed. Not accepted by the author.** Nothing is built on it. No other record, `CLAUDE.md` or `docs/architecture.md` is changed for it, and it is not in the table of decisions.
- Date: 2026-12-11
- Would change, if accepted: ADR 0038 (the order of work, and the job "look into a finding"), ADR 0049 (the author approves each row an agent proposes), ADR 0053 (which findings are for the author or for a person), and the working rules in `CLAUDE.md`. What it would change in each is listed under Consequences.
- Goes with: ADR 0040, ADR 0046, ADR 0048, ADR 0056 to ADR 0066.

## Context

The design so far has three ways to settle what is unclear in a company's statements (ADR 0038, ADR 0049, ADR 0053). Code settles what needs no judgement. A row of the mapping file settles what is about tags: an agent may propose the row, and the author approves it. What only a person can judge is reported for the author.

In practice every unclear case became a question to the author:

| | |
|---|---|
| The mapping file (ADR 0056) | 275 rows, reviewed one question at a time |
| The findings of the first full run (ADR 0057 to ADR 0066) | Ten records in four days, each a question with its own plan |
| Still ahead at the SEC, by my count | 15 to 25 more questions; 377 figures found only under a company's own tag, each a row to approve; 8,022 unplaced lines under 3,203 tags to sort |
| Still ahead elsewhere | The SEC gives 573 of the 1,078 companies. Japan's, Europe's and Korea's stores would each bring their own findings |

On 2026-12-11 the author said:

> "Our current approach is not feasibile. It involves too much human interaction and as a sole developer I do not have the capacity. I want AI autonomously to come up with best possible decisions to sort out the inconsistencies in financial statements and load them as normalised figures. It doesn't need to be 100% accurate, remember the main goal, to shortlist companies that are candidates for quality companies at a reasonable price."

The author then asked whether the rules made so far should be reversed, so that an agent decides every irregularity. This record answers that too.

## Decision (proposed)

| # | Point |
|---|---|
| 1 | **The author is not asked how a report is read.** No finding, no row and no rule of the load is put to the author as a question |
| 2 | **The load stays as the base.** The mapping file and the rules are the default reading of every company |
| 3 | **One agent goes through each company after the load.** It sees the statements as the company prints them, beside what the load made of them, and writes down what has to be read differently |
| 4 | **The agent chooses lines; code computes the amounts.** Where a report is tagged, the agent never types an amount |
| 5 | **Code checks every row the agent writes, and keeps it only if the checks hold.** Nobody approves a row |
| 6 | **What is not settled is kept and marked uncertain.** It is never a list for the author. The metrics and the screen carry the mark |
| 7 | **A second agent, run on a different model, answers a sample of the same cases again, without seeing the first agent's answers.** How often the two differ is the error rate the author sees. A fixed set of known answers is scored on every run as well |
| 8 | **Ten fiscal years and the newest twelve months are made right.** Older quarters stay as loaded |
| 9 | **The rules that exist stay.** The agent may overrule a rule's result for one company. A rule that is overruled often is taken out |
| 10 | **The companies on the shortlist, and just below it, get a second, deeper check** against the pages the company filed |
| 11 | **The SEC's companies go end to end first**: agent, metrics, screen. The other sources follow, with the same agent |

### Who decides what

| Decision | Today | Proposed |
|---|---|---|
| The design, the tables, the 43 figures and what each means | The author | The author |
| Who is in the universe | The author | The author |
| The money | The author | The author |
| What the screen asks, and what to do with the shortlist | The author | The author |
| How one company's report is read: which line is a figure, which sign is right, whether a line is the figure at all | The author approves each row | The agent. Code checks it |
| A rule of the load, for every company | The author, one question at a time | The session that builds it, with a measurement. The author reads it in the summary |
| A figure nothing can settle | It waits for the author | It is kept and marked uncertain |

### The agent's job

It replaces "look into a finding" in the table of ADR 0038. The other jobs there (find a document, read an untagged document, audit) stay as they are.

| | |
|---|---|
| **It is given** | The company's three main statements as printed in each yearly report of ten years and in the reports of the newest twelve months: the label, the tag, the amounts and the report's own sums. The figures the load made, each with the line it rests on. The company's findings |
| **It returns** | For each figure the screen reads, one of three answers. "Right as loaded." Or "read it differently", as a row for this company in the mapping file's own form: this line states the figure, this line is a part of it, this line is not the figure, this line carries the wrong sign. Or "cannot tell". Each answer names the line and the label it rests on |
| **Code keeps a row when** | The line is on the company's statement, and the load, run again for the company with the row, has checks that are no worse: the report's own sums, assets against liabilities and equity, the same period stated by two reports, the arithmetic of ADR 0059 |
| **A row code refuses** | Goes back to the agent once, with the check that failed. Refused again, the figure is marked uncertain |

Three figures of one made-up company:

| Figure | What the load made | What the agent says | Stored |
|---|---|---|---|
| Cost of revenue | 300, from a line the company labels "Cost of equipment" | "This line is not the cost of revenue. The report prints none." | No cost of revenue and no gross profit |
| Interest expense | Left out: the report types -40, and the figure cannot be negative | "The company types it with a minus. Turn it." Pretax income holds with 40 in every year | 40 |
| Net interest expense of 2019 | -12 in one report, 12 in the next | "Cannot tell." | 12, from the newer report, marked uncertain |

Two points of the earlier records hold as they are:

- **Never from memory** (ADR 0038). An answer rests on a line of a report.
- **A load never asks an agent** (ADR 0049). The agent's rows are saved, and the load reads them. The same files give the same tables. What changes is who approves a row, not when a tag is mapped.

### What replaces the author's review

1. **The amounts come from the tagged data.** The agent can choose a wrong line; it cannot invent a number.
2. **Code keeps a row only if its checks hold**, as above.
3. **The audit: a second opinion on a sample.** The author's review was the way to know how often a row is wrong. The audit measures that without the author:
   - A sample of the agent's cases is drawn at random, for example 60.
   - A second agent is given each case as the first agent got it: the statements and the question. It is not shown the first agent's answer, because a checker who sees an answer tends to agree with it.
   - It is the same job, run on a different model (for example Sonnet where the first agent ran on Opus), because the same model tends to repeat its own mistake.
   - Its answers are only compared. They are never stored as figures.
   - Code compares the two. Where they agree, the answer is very likely right. Where they differ, one of them is wrong.
   - The two agree on 57 of 60 and differ on 3: the author sees "they differ on 5%".
   - It is an estimate. Two models can make the same mistake, which is why the known answers are scored as well.
4. **Known answers.** The readings kept in `docs/readings/` for the companies still in the universe, the figures checked by hand in step 5, and every audited answer are scored on each run. A run that gets a known answer wrong says so.
5. **The mark "uncertain"** reaches the screen, so a company is never shortlisted or dropped on a figure nobody stands behind without that being visible.

There is a precedent in this project. On 1 December an unattended run wrote 975 corrections that code accepted; a second reader, who was not shown the answers, read 33 of them again and found no error (`docs/readings/README.md`).

### The rules and the mapping file that exist

The author asked whether to reverse them. They stay.

| Kind of rule | Example | Proposed |
|---|---|---|
| Arithmetic | Buybacks are 2,013 for nine months and 2,012 for the year: the fourth quarter is zero, not -1 (ADR 0063) | Stays for good. The answer is the same for every company, and an agent cannot redo it over 616,847 figures |
| A default reading | Net interest expense is read only from the income statement's own line (ADR 0060) | Stays as the default. Where a company's note line is in fact right, the agent puts it back for that company |
| A reading only a label can tell | A "cost of revenue" tag on a line labelled "Cost of equipment" | No rule. The agent |

- The time the rules cost is spent. From here they ask the author nothing and cost nothing to run.
- Without them the agent would have to find each again, company by company, for money and with some error.
- They are much of the code the agent's answers are checked against.
- The trial counts how often the agent overrules each rule. A rule overruled often is taken out, on that number.
- The 281 rows of the mapping file stay as the author approved them. The agent's rows are kept apart from them and say that an agent wrote them.
- No new rule is made by question. Where the agent makes the same fix in many companies, the session adds a rule, with the measurement, and reports it.

### What is made right, and where the effort goes

- **Ten fiscal years and the newest twelve months.** That is what the screen reads (ADR 0040, ADR 0050). Of the 7,222 findings on a period shorter than a year, 7,046 are on quarters older than the newest four. They are not worked on.
- **Every company is gone through once.** The pass is bounded: about 40,000 tokens of statements per company (see Evidence).
- **The deeper check is for the shortlist and the companies just below it.** There the agent reads the key figures in the pages the company filed. Those pages are saved today only for a report without tagged statements (ADR 0046), so they are downloaded for these companies only.
- **If the first pass does not fit the money**, the 273 companies with a finding on a yearly figure go first.

### How the agent is run

As ADR 0038 says: in code in this repository, on the Claude API, through the batch service where nothing waits, with saved answers, a ledger and the limit of about USD 100 a month. A company is asked again only when a new report shows a line no saved row covers, or when a check that held fails.

### The order of work

| Step | What |
|---|---|
| 1 | **A trial on 30 companies**, as a one-off: scripts and the agents of a session, no API code, no change to the package, the tables or the mapping file. It measures the numbers under Evidence that are still unknown |
| 2 | The agent as code, and how the mark "uncertain" is stored |
| 3 | The metrics and the screen, on the SEC's companies. Prices are designed here |
| 4 | The other tagged sources, each with its adapter. For a source's own tags (Japan) an agent drafts the default rows and code checks them on the data. The same agent then goes through each company |
| 5 | The reports without tagged statements, and the finder of documents |

Steps 6 to 8 of ADR 0038 are the same work in another order: the agent comes before the other sources, and the screen before them too.

### What the author gets

One page after each run: how many figures were changed, how many are marked uncertain, the audit's error rate, the score on the known answers, and what was spent.

## Why

- **The goal is a shortlist.** A wrong figure matters where it moves a company across the screen's line. The author reads a shortlisted company's reports anyway, so a company wrongly on the list is caught there. A company wrongly left off is the real cost, and the mark and the check of the near misses are there for it.
- **The author's time is the scarcest thing in the project.** A design that needs a decision per finding cannot finish with one person.
- **The questions were mostly about one company.** The author's own rule of 2026-11-30 is that a pattern in the warnings becomes a rule of the load and the rest goes to an agent. The last records drifted from it: company cases were brought to the author as rules.
- **An agent reads what a rule cannot**: the printed label. That is what tells "cost of equipment" from the cost of revenue.
- **The same agent serves every source.** It is given figures, lines and labels, whatever store they came from. The loop of questions would otherwise start again with each source.
- **The tagged amounts are exact, free and repeatable.** So the agent sits on top of the load, not in place of it.

## Evidence

Measured on 2026-12-11, on the run of that day: 616,847 figures of 573 companies, 21,576 findings.

| | |
|---|---|
| Findings that say a stored yearly figure or balance may be wrong | 958, in 273 companies (`filing_sum_differs` 635, `scale_outlier` 118, `impossible_negative` 89, `gross_profit_mismatch` 85, `year_differs` 16, `fact_stated_twice` 11, `sign_differs` 4) |
| The other findings | 10,818 notices of a restated amount, 8,022 unplaced lines, 377 own tags, 1,319 on a shorter period, 82 without a period |
| Lines on the three main statements of a company's newest yearly report | Median 114, nine in ten at or below 141 (39 companies drawn at random) |
| Those statements written out with labels and amounts | About 12,700 characters, so about 3,500 tokens |
| Reports saved per company | Median 11 yearly and 33 quarterly |
| A first pass over the 573 companies | 25 to 60 million tokens, once. An estimate: the trial measures it, and it is priced from the current list, not from memory |
| The printed labels | In every saved zip (`_lab.xml`). The reader does not read them yet |

Not known yet, and what the trial is for:

| Number | What it tells |
|---|---|
| The share of the yearly figures the load already has right | How much there is to fix at all |
| How many the agent fixes, and how many it cannot settle | Whether the design works |
| The audit's error rate | Whether it can run without the author |
| Tokens per company | Whether it fits USD 100 a month |
| Which fixes repeat, and which rules are overruled | Rules to add, rules to take out |
| Whether a cheaper model gives the same answers | Which model does the job |

## Consequences

- **Some wrong figures will be stored that nobody has looked at.** That is accepted. Their share is measured by the audit, not assumed.
- **The author's review is no longer the gate for a row.** The checks, the audit and the known answers are.
- **The open questions are withdrawn**: what interest expense is under international standards, whether "net finance costs" is net interest, AT&T's cost-of-revenue line, the causes of the 257 `subtracted_negative` findings, and the other findings of step 5. They stay in the findings file, for the agent.
- **What it would change in other records:**

  | Record | Today | Proposed |
  |---|---|---|
  | ADR 0038, the agents | "Look into a finding": one finding, a correction | "Go through a company": its statements, rows for that company |
  | ADR 0038, the order of work | The other sources (step 6), then the agents (step 7), then the screen (step 8) | The agent, then the screen, then the other sources |
  | ADR 0049 | An agent may propose a row; the author approves it | Code checks it and keeps it if the checks hold. The load still never asks an agent |
  | ADR 0053 | Findings for the author and for a person; "a correction is a mapping row the author approved" | Findings are for the agent. What it does not settle becomes a mark |
  | `CLAUDE.md` | "A decision is agreed with the author before its record is written"; rows of the mapping file are reviewed by the author | Both hold for the design. A company's reading and a rule of the load are decided without the author, and reported |

- **Step 5 is not finished by this record.** Its regression cases, the record of the run and the tighter check on the table are still to do.
- **The money is not known.** Nothing is built before the trial has measured it.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Go on one question at a time | 15 to 25 more questions at the SEC alone, 377 rows, and the same again for each source. The author has said it is not feasible |
| Take the rules out and let the agent decide every irregularity | See "The rules and the mapping file that exist": the cost is spent, arithmetic is not a judgement, and the rules are what the agent is checked against |
| An agent reads every figure from the filed pages, with no load | The tagged amounts are exact and free. A typed amount needs the same checks, costs money for every report of every quarter, and the pages of the 20,001 tagged reports the load reads are not saved. It stays the way for a report without tags |
| No agent: load, mark what a finding touches, and go to the screen | The smallest design, and the trial's first number says how far it would carry. But a company with a marked figure would be left unsettled, and no rule reads a label |
| The agent proposes, the author approves in batches | My first proposal, earlier on 2026-12-11. It still needs the author for 377 rows and more with each source |

## Not decided here

- How the mark "uncertain" is stored, and where the agent's rows are kept.
- Which kinds of row the agent needs beyond those the mapping file has.
- Which model does which job, the size of the audit's sample, and the prompt.
- Where the screen's line is, and how near to it a company gets the deeper check.
- Prices.
