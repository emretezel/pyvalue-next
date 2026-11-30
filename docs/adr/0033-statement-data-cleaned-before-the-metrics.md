# ADR 0033: The statement data is cleaned before the metrics, by rules first and corrections after

- Status: Accepted. On 2026-11-29 the author decided that build step 8, the interim rows, comes before step 1. The patterns are then sampled over fiscal-year and interim rows together, and step 3 reads a company's annual and interim gaps in one visit. The order is: step 8, steps 1 and 2, the refresh, step 3, the metrics. ADR 0034 keeps an interim figure that does not add up to its year, with the warning `interim_does_not_add_up`: step 1 samples the patterns among those warnings too, the explained ones become rules in step 2, and the rest go to the corrections of step 3. Step 1 was done on 2026-11-30 for tiers 1 and 2 of the reading list the author approved (170 cases; tier 3, the yearly checks, was not read): see `docs/statements.md`, "The big patterns, sampled against the companies' reports". It names eight rule candidates. Two of them, yearly operating income and Chinese interest, rest on three and six readings so far. It also proposes, for the author to decide with step 2, that step 3 not read interim gaps company by company: the rules and the agreed fallback to the fiscal year would cover them, and the screen's passers and near misses would be read before buying. A second round of 195 readings on the same day, which the author asked for to help make rules, tested each candidate as a rule over both rounds: see `docs/statements.md`, "The rule candidates, read again". Eight candidates gave the report's figure in every case read (Korea with 19 changes, the others with 7 to 13). Chinese interest from 2019 did so in 18 of 19 cases. Yearly operating income and four other candidates failed. The zero of `zero_interest_with_debt` was the report's figure in 7 of 11 cases. Step 2's rules are decided in ADR 0035 (2026-11-30): seven that held, Chinese interest from 2019 and the first year twelve months, the last two each with one known miss, as exceptions to the rule of this record that a rule gives the report's figure in every sampled case it changes. The corrections file, the other half of step 2, is decided in ADR 0036 (2026-11-30): a row is applied after the rules and before the checks, an interim value once its length is known, and `replaces` is compared with the value the load reads after the rules; a row that is not applied is reported as `correction_not_applied`, of which "out of date" is one reason. ADR 0036 also records step 3's first work list, decided by the author the same day: the yearly core, the companies relevant to QARP with a year left out or a figure emptied since 2016 for a reason other than a negative cash or short-term investment (795 on that day); interim gaps are not read company by company. ADR 0037 (2026-11-30) changes how step 3 is run on that list: it starts before the refresh, on the payloads saved on 2026-11-27, and a reader's answer is accepted by code checks that refuse an error of an order of magnitude, with a 5% audit, instead of by the author batch by batch; there is no pilot for the author to size the batches from.
- Date: 2026-11-29
- Settles: the open point of ADR 0030, the file an approved correction is kept in and how the load applies it.

## Decision

The statement data is cleaned as well as it can be before the QARP metrics are built, so that the metrics start from the cleanest data. The decision was the author's, on 2026-11-29. It is done in three steps, in this order. The work list is the statements load's findings report (ADR 0030).

| Step | What | When |
|---|---|---|
| 1. Sample the big patterns | For each large kind of finding, read the companies' own reports for a sample of about 20 cases, to learn which figure is right and why | Not started. It needs no EODHD request, so it can run before or after the refresh |
| 2. Rules, and the corrections file | Each pattern the sample explains becomes a rule in the load, which fixes it for every company at once. The corrections file and the load's support for it are built in the same step | After step 1 |
| 3. Company by company | After the refresh, every company relevant to QARP that still has a gap gets a reading of its own reports, and the corrections the author approves go into the file | After the fundamentals are downloaded again, just before the subscription ends on 2026-12-27 |

The QARP metrics are built after step 3. The interim rows (build step 8) do not wait for it: the corrections file covers their rows too.

### Step 1: sample the big patterns

| Pattern | Check (ADR 0030) | Findings on 2026-11-29 |
|---|---|---|
| A year whose length is not proven, because the year before is missing | `length_not_proven` | 3,819 rows on 1,876 securities |
| Interest expense of zero in a year with debt | `zero_interest_with_debt` | 3,157 rows on 1,187 securities |
| Short-term investments below zero | `impossible_negative` | 2,874 rows |
| Gross profit is not revenue minus cost of revenue | `gross_profit_mismatch` | 2,739 rows on 1,298 securities |
| Short-term debt below zero | `impossible_negative` | 843 rows |
| The two sides of the balance sheet differ | `balance_sides_differ` | 700 rows on 341 securities |

- **The sample.** About 20 cases per pattern, from companies relevant to QARP (below) and years since 2016, picked by a fixed rule and not by hand: the first by a hash of exchange code, symbol and date, spread over the regions. The same rule was used for the check against annual reports in `docs/statements.md`.
- **Reading blind.** The reader is given the company, the year and the figure, never the stored value. It returns the reported value, its unit and the page it is on. Code compares the answer with what EODHD gives, so the reader cannot simply confirm the stored figure.
- **What the step answers, for each pattern:** which value is right (EODHD's, another field of the same payload, or neither); whether the payload alone shows which case a row is; and whether a check should leave rows out where it now only warns. That last question is open for `gross_profit_mismatch` and `balance_sides_differ`.
- **The result** is recorded in `docs/statements.md`, case by case, and the author sees it before any rule is written.

### Step 2: rules, and the corrections file

**A rule** is code in the statements load that fixes a pattern on every row it finds, with its sample as evidence.
- A pattern becomes a rule only when the sample shows a cause that the payload itself reveals, and the rule gives the report's figure in every sampled case it changes.
- A case the rule cannot settle stays as the checks leave it, for step 3.
- The rules are recorded in an ADR, approved by the author, before the code.
- Every figure a rule changes is listed in the findings report, as the checks' outcomes are.
- A rule needs no row per company, and it still applies after the payloads are downloaded again.

**The corrections file** is `src/pyvalue/fundamentals/decisions/correction.csv`. It is committed, one row per correction, like the decision files of the universe and the listings. It is not a database table: the database is rebuilt from files and is not committed, so a correction kept only in a table would be lost at the next rebuild and would have no history.

| Column | Content |
|---|---|
| `isin` | The security whose payload the company's statements are read from, as the findings report names it |
| `statement` | `income_statement`, `cash_flow_statement` or `balance_sheet` |
| `period_end` | The period's date |
| `months` | 12 for a fiscal year; 3, 6 or 9 for the interim rows of step 8. Empty for a balance sheet |
| `action` | `set` a figure, `empty` a figure, `leave_out` the statement's row, or `keep` a row a check left out |
| `figure` | The figure, by its column name in the statement table, for `set` and `empty` |
| `value` | The new value, in whole units of the period's currency, for `set` |
| `replaces` | The value the payload gives, as reported, for `set` and `empty`. Empty when the payload gives none |
| `company` | The company's name, for the reader of the file |
| `decided_on`, `decided_by`, `evidence` | The day, `agent` or `author`, and the source: the report, its page and what it says |

- **How the load applies it:**
  - The load applies the file to the figures as reported, before its checks.
  - A check never undoes a correction: a corrected figure is not emptied, and a row kept by a correction is not left out.
  - Every applied row is listed in the findings report.
- **Out of date:**
  - When a `set` or `empty` row's `replaces` no longer equals what the payload gives, the row is not applied and is reported as out of date.
  - The same holds for a `keep` or `leave_out` row whose period the payload no longer has.
  - So when EODHD revises a figure after a refresh, it is looked at again, not overwritten.
- **One row per figure.** A company's correction names the security whose payload the load chose for it (ADR 0029), so the payloads of a company's other securities are never corrected.

### Step 3: company by company

- **The work list.** The findings report after the refresh, the step 2 rules, and the load.
  - It holds every company relevant to QARP with a year left out, or a figure emptied, since 2016.
  - "Relevant to QARP" means not a lender or insurer by ADR 0031.
  - On 2026-11-29, before any rule, that was 3,450 of the 4,809 securities with a finding: 2,060 with ten or more years of income statements, 1,390 with fewer.
- **One reader per company.** It reads the company's own reports blind, as in step 1, and answers every gap of that company at once.
- **Batches, approved one at a time.** The main session compares the answers with the payload and proposes correction rows with their evidence. The author approves each batch before it is committed, as in the listing pass (ADR 0027).
- **A pilot first.** The first batch is 10 companies, and its token use is reported. The author sets the size of the later batches from it.

### How the passes are run

| Topic | Decision |
|---|---|
| Where | In a Claude Code session, as the listing pass (ADR 0027). There is no agent code in the repository. The repository holds the deterministic parts: the rules, the corrections file and its reader, the load, and the findings report. The procedure is written into `CLAUDE.md` when step 2 is built |
| The reading | Sonnet subagents, one per company: they read the statement pages and pick the right line, which takes judgement about units, the period, and the group's against the shareholders' figure |
| The planning and the judging | The main session: it plans the batches, settles a disagreement and writes the rows |
| Mechanical lookups | Haiku, only where code checks the answer, such as finding a report's address |
| Pages, not whole reports | Code finds the statement pages where it can (for a US company, the SEC's per-statement pages of the filing on `www.sec.gov`), and a reader reads only those. A whole annual report is 100,000 to 300,000 tokens; its statements are a few thousand |
| Answers | Short and structured: figure, year, value, unit, page. No report text comes back to the main session |

## Why

- **The metrics should start from clean data.** A wrong figure gives a wrong gate, and a figure the checks emptied gives no metric at all.
- **Most findings are patterns.** A negative short-term investment or an interest expense of zero beside debt has the same cause across hundreds of companies. Twenty readings show the cause; a rule then fixes every company at no cost per run. A reading per company would learn the same fact a thousand times.
- **A rule survives a refresh, a correction row may not.** EODHD revises past years. A correction is tied to the value it replaces, so a revised figure makes it out of date.
- **Step 3 comes after the refresh,** so that its corrections are made against the payloads the metrics will read.
- **The author reviews a few rules instead of thousands of rows.**
- **A file, not a table,** for the reasons above. It follows the decision files of ADR 0010, ADR 0013 and ADR 0019.
- **No agent code yet.** A session uses the author's plan and needs no API key, no dependency and no prompt code to test. The approvals already happen in the session.

## Evidence

Measured on 2026-11-29 on the findings report of the load after VTI's move to its September filing:

| Fact | Count |
|---|---|
| Findings | 16,099, on 4,809 securities |
| Securities with informational findings only | 70 |
| Securities with warnings only, or nothing missing since 2016 | 928 |
| Securities with a year left out or a figure emptied since 2016 | 3,811 |
| Of those, lenders and insurers kept out of QARP (ADR 0031) | 361 |
| Of those, relevant to QARP | 3,450 |

A Sonnet reading of all 3,450 was estimated at 10 to 30 cents a company at the API's list prices. That would be several days of the author's plan, tens of hours of running, and 5,000 to 10,000 rows to approve. These are estimates; the pilot measures them.

## Consequences

- **The metrics wait for step 3,** so the QARP screen cannot run before the end of December.
- **The load gets a second source besides the payloads:** the corrections file. It is read on every run, like the decision files of the universe load.
- **Each rule is a decision with its own record,** and a rule that fixes a figure wrongly is wrong for every company. The sample is its test, and the regression tests hold the sampled cases.
- **Errors that no check finds stay unfound.** In the check against annual reports in `docs/statements.md`, 4 of 20 years had one. This decision does not look for them.

## Not decided here

- Which patterns become rules: step 1 decides.
- Comparing US companies with the SEC's own XBRL figures, by code. It would find errors no check finds. It needs the author's permission to send the SEC contact string to `data.sec.gov`, which is not `www.sec.gov`.
- Moving the reading into code with the Claude API's batch service. Worth it only if the passes become large and repeat after every refresh.
- The cash figure each metric reads: still decided with the QARP screen (`docs/statements.md`).

## Alternatives considered

| Alternative | Why not |
|---|---|
| A Sonnet reading for every company with a finding, now | The cost and the review above, the same fact learned a thousand times, and corrections made against payloads the refresh replaces |
| A table for corrections | Lost at a rebuild, no history, and the database is changed only by the loads |
| Leave the cleaning until the screen shows which companies pass | Rejected by the author: the metrics should start from the cleanest data |
| Agent code in the repository now | An API key, a dependency and prompt code to test, for passes a session already runs |
