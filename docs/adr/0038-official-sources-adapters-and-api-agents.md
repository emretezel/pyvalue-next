# ADR 0038: Statements come from official sources through adapters, and Claude API agents do what code cannot

- Status: Accepted. Steps 1 to 4 of its order of work are done; nothing of the new design is built yet. The EODHD code was removed on 2026-12-06 (commit `531508e`), and the records this one supersedes with it, as was ADR 0005, an earlier record on filling listings that ADR 0019 had replaced. Code and records are in the repository's history at commit `7f8a640`. Two points were settled in the plan of that step. First, of "the checks and the findings report" the checks that judge a figure by itself stay as code, in `pyvalue.statements.checks`; the findings report was written by the load that went and returns with the load of the first source, as report B. Second, the corrections file is kept as `docs/readings/corrections.csv`: 977 rows, the 975 of ADR 0037's run and the file's first two. ADR 0039 settles the universe, and ADR 0040 how many years are collected first. ADR 0041 settles the tables of the three layers, and ADR 0042 that the migrations start again. ADR 0042 also supersedes one row of this record: `exchange` and `listing` do not stay in a simpler form; they go until prices are designed. One sentence under Consequences no longer holds: the saved payloads do not stay where they were. On 2026-12-06 the author had what the EODHD code and the Vanguard universe left under `data/` deleted; the lists, the payloads, Vanguard's files and the record of the corrections run are kept in two archives on the author's backup drive. Step 5, the SEC, is done in three parts (ADR 0045): save the filings, analyse them, then write the rules and the reports. Its first part, the download, was built on 2026-12-06.
- Date: 2026-12-06
- Supersedes: ADR 0002, ADR 0018, ADR 0019, ADR 0024 to ADR 0028, ADR 0032, ADR 0033 and ADR 0035 to ADR 0037. It also ends one point of ADR 0033 and ADR 0037 that no later record changed: that there is no agent code in the repository. The records on the database (ADR 0007, ADR 0008) and on loading a fund's holdings (ADR 0006, ADR 0009 to ADR 0015, ADR 0017, ADR 0020 to ADR 0023) stand. ADR 0016 stands until the record on the new universe. The statement tables and their checks (ADR 0029, ADR 0030, ADR 0031, ADR 0034) stand until the record on the new data model; what they say about a provider's payloads no longer applies.

## Decision

On 2026-12-06 the author decided to stop using EODHD. Its data is too poor to build on: 4 of 20 fiscal years checked against annual reports were wrong, the load needed nine rules for the provider's patterns, and after 975 corrections read from the companies' own reports 561 gaps were still open.

pyvalue takes a company's financial statements from official public sources instead, for a much smaller universe. Deterministic code does the work wherever a source can be read by machine. AI agents, written against the Claude API, do three bounded jobs that code cannot.

| # | Decision |
|---|---|
| 1 | No paid data vendor. EODHD is retired, and no further request is made to it |
| 2 | A company's statements come from the best official source that has them: the regulator's tagged data first, then the filed report in an official document store, then the company's own website. A higher source wins; a lower one fills what is missing |
| 3 | Every source is read through an adapter, one per source, behind one interface. Nothing outside an adapter knows a source's formats |
| 4 | The data is kept in three layers: the documents as downloaded, the figures as each document states them, and pyvalue's own statement tables. Each layer is rebuilt from the one before |
| 5 | Code first. Downloading, reading tagged data, turning reported figures into pyvalue's figures and every check are deterministic code |
| 6 | Two reports of data quality: one on what the sources gave (coverage and raw checks), one on the statement tables (findings) |
| 7 | Agents do three jobs: find a document, read an untagged document, and look into a finding. Each job is one prompt, one answer format and one named model |
| 8 | An agent proposes and code accepts. No agent writes a table. Every answer is kept with its evidence, and is taken only when checks hold. A different model, reading blind, audits a sample |
| 9 | The agents are code in this repository that calls the Claude API. Every call is written to a ledger with its cost, and a run refuses work that would pass the month's limit |
| 10 | The universe becomes the large and mid-sized companies of the developed markets, taken from one index fund, plus a short list the author keeps by hand |
| 11 | What does not depend on the data source stays: SQLite, repositories with a unit of work, numbered migrations, the decision files and the quality gate |

```mermaid
flowchart TD
    fund["Fund filing<br/>and the hand-kept list"]
    universe["Universe<br/>company, security"]
    adapters["Source adapters<br/>one per source"]
    documents["1. Documents<br/>files as downloaded"]
    facts["2. Reported facts<br/>figures as the document states them"]
    statements["3. Statements<br/>pyvalue's 28 figures"]
    report_a["Report A<br/>coverage and raw checks"]
    report_b["Report B<br/>findings"]
    finder(["Agent: find a document"])
    reader(["Agent: read an untagged document"])
    resolver(["Agent: look into a finding"])
    metrics["Metrics and the QARP screen"]

    fund --> universe --> adapters --> documents
    documents -- "parser, for tagged data" --> facts
    documents --> reader --> facts
    facts --> statements --> metrics
    facts --> report_a --> finder --> documents
    statements --> report_b --> resolver --> statements
```

A box with square corners is code or data. A box with round corners is an agent; what leaves it passes checks in code before it is stored.

### The sources, in order

| Order | Source | Examples | How it is read |
|---|---|---|---|
| 1 | The regulator's tagged data | The SEC for the United States and for foreign companies that file there; EDINET for Japan; the European single electronic format filings for the European Union and the United Kingdom; Korea's DART | Code downloads and parses it |
| 2 | The filed report in an official document store: a regulator's, an exchange's or a national one | France's store of regulated information; the United Kingdom's Companies House; an exchange's announcements | Code lists and downloads the document; the reader agent reads it |
| 3 | The company's own website | The annual report under investor relations | The finder agent gives its address; code downloads it; the reader agent reads it |

An aggregator is never a source. Where two sources give the same figure for the same period, the one higher in this order is used and the other is kept for the comparison.

### The adapter

An adapter does four things for one source, and hands the rest of pyvalue the same shapes whatever the source:

| Task | What it means |
|---|---|
| Find the company | Turn a company of the universe into the source's own identifier for it: the SEC's company number, EDINET's code, the legal-entity identifier the European filings are kept under |
| List its filings | Which reports the source holds for the company, of which kind and for which period |
| Download | Fetch a filing and keep it as a file, whole or not at all, through `pyvalue.http` |
| Read tagged facts | For a source with tagged data: each fact with the source's tag, its period, its unit and its value. A source without tagged data has no reader; its documents go to the reader agent |

The interface that `pyvalue.providers.statements` defines today, for one provider, is where this one starts.

### The three layers

| Layer | What it holds | How it is kept | Where it comes from |
|---|---|---|---|
| 1. Documents | Each filing exactly as it was downloaded | A file under `data/`, with a catalogue row: source, company, period, kind of report, address, day fetched, checksum | The source. It is the only layer that costs a request |
| 2. Reported facts | Each figure exactly as its document states it: the source's tag or the printed line, the period's start and end, the unit and scale, the place in the document, and what read it (a parser and its version, or a model and its prompt) | To be designed | Layer 1, by a parser or by the reader agent's saved answer |
| 3. Statements | The statement tables of ADR 0029: 28 figures under pyvalue's names, in whole units of the reporting currency | Tables, replaced as a whole by a load | Layer 2, by rules that say which reported fact is which figure. Each figure can be traced to the facts it came from |

Nothing is changed in place. A layer that is wrong is corrected in the layer before it, or by a decision that the load applies, and built again.

### The two reports

| Report | It lists | Who works through it |
|---|---|---|
| A. Coverage and raw checks | A fiscal year for which no document was found; a document that could not be parsed; a statement that does not hold together as reported, such as a balance sheet whose sides differ | The finder and the reader agents, for the missing documents |
| B. Findings | What the checks of ADR 0030 find in the statement tables: a row that cannot be used, an impossible figure, an odd one | The agent that looks into a finding |

Both are written by deterministic code, and both come out the same on a second run.

### The agents

| Job | It is given | It returns | Code takes the answer when |
|---|---|---|---|
| Find a document | A company, a fiscal year, the kind of report, and where to look | The address of the document, and why it is the right one | The file it downloads from that address names the company and the period |
| Read an untagged document | The pages of one document that hold the statements; code picks the pages | Each figure as printed, with its unit, its period, its line and its page | The statement's own sums hold, and the figures agree with a tagged year or a neighbouring report where the periods overlap |
| Look into a finding | One finding, with the reported facts and the pages behind it | A correction with its evidence, or that the document does say so | Checks of the kind ADR 0037 used hold: an anchor figure, bounds, the neighbouring years |
| Audit | A sample of accepted answers, without the answer | The same figures, read again by a different model | It agrees; a difference of an order of magnitude stops the run |

How they are run:

- **In code, in this repository.** A job is a call to the Claude API from pyvalue: the pages, the question and a fixed answer format. Where nothing is waiting for the answer, the calls go through the batch service at half the price.
- **Saved answers.** An answer is kept as a file, named by the document's checksum, the job, the prompt's version and the model. A second run reads the file and asks nothing, so a load is deterministic given the saved answers.
- **A ledger and a limit.** Every call is recorded with its tokens and its cost. The author's budget is about USD 100 a month; a run works out what the work ahead costs and does not start what would pass the limit.
- **Never from memory.** An agent reports what a document prints, with the page. A figure with no document behind it is not an answer.

### What stays and what goes

| Part | What happens to it |
|---|---|
| `pyvalue.db`, `pyvalue.cli`, `pyvalue.http`, `pyvalue.csv_file`, `pyvalue.saved_file`, `pyvalue.decision_file`, `pyvalue.identifiers`, `pyvalue.errors` | Stay |
| `pyvalue.universe`: the filing reader, the loading rules, the decision files | Stays. It gains the adapter of the new fund's sponsor and a file of securities added by hand |
| The tables `company`, `instrument`, `fund`, `holding` | Stay |
| The statement tables, the 28 figures, the checks and the findings report | Stay |
| The tables `exchange` and `listing` | Stay in a simpler form: where a security trades, as the fund's sponsor states it |
| The tables `provider`, `provider_exchange`, `provider_symbol`, `provider_listing` | Go. A source, and the company's identifier at that source, take their place |
| The EODHD client, the symbol lists, the listing rule with its decisions, the download of payloads | Go |
| The nine rules of ADR 0035 and the proofs of a period's length (ADR 0034) | Go. An official filing states the start and the end of every period |
| The 975 rows of the corrections file and the 365 blind readings of ADR 0033's step 1 | Kept as test cases. Each is a figure read in a company's own report, so the new sources must give the same |

## Why

- **The vendor's figures could be neither trusted nor traced.** A wrong figure looked like a right one, and nothing in a payload said which line of which report it came from. Every correction had to be read in the company's own report: the primary source was already being read, one figure at a time, to repair a secondary one.
- **An official filing states what the vendor left to be guessed.** A tagged fact carries its period's start and end, its unit and the company's own line. Much of the statements load exists only to work those out.
- **A smaller universe makes reading documents affordable.** For about 1,300 companies, the reports that no machine can read are a few thousand documents, not tens of thousands.
- **Layers make every step repeatable.** A document is fetched once. A better parser, a new mapping rule or a stricter check is then a rebuild, with no request and no cost.
- **Bounded agents with checks worked.** In ADR 0037's run, code accepted a median of 63% of the readers' answers by batch, and the audit confirmed 32 of 33 rows with no error. Open-ended readers were the costly part of that run; a job that is given its pages and asked for figures is far cheaper.
- **Agents in code can be tested, repeated and costed.** A session of Claude Code cannot run unattended on a schedule, has no test suite, and does not say what one answer cost.

## Consequences

- **The mapping is pyvalue's own work.** Three accounting vocabularies (US GAAP, IFRS, Japanese GAAP) and companies' own tags have to be turned into 28 figures. Official data is not clean data: tagged filings have errors of their own. What changes is that the mapping is visible and every figure points at a document.
- **History is uneven.** The European tagged filings start with fiscal 2021. Older years there come from documents, which is where the agents' budget goes.
- **Two things EODHD supplied need a new source:** the industry class behind ADR 0031, and prices.
- **The legal-entity identifier gets a reader.** ADR 0011 rested on nothing reading it after the load. The European filings are kept under it, so that record is looked at again with the data model.
- **The database is rebuilt** once the new tables exist, as before.
- **The subscription that runs to 2026-12-27 is not used again.** The refresh planned before its end is dropped. The saved payloads stay where they are, as files.
- **A new dependency,** Anthropic's Python library, arrives with the first agent.
- **Cost, as an estimate only.** Reading the statement pages of one report is about 30,000 tokens in and 5,000 out: about USD 0.01 on Claude Haiku 5.5, 0.11 on Claude Sonnet 5.5 and 0.22 on Claude Opus 5.5 at the prices of December 2026, and half of that through the batch service. A pilot measures it before any large run.

## The order of work

Each step has its own plan, and a record where it decides something.

| Step | What |
|---|---|
| 1 | This record |
| 2 | The universe: the fund, the hand-kept list, and the companies counted by country and by source |
| 3 | The data model: a source, the company's identifier at a source, the catalogue of documents, the reported facts, how a figure is traced, and the simpler `listing` |
| 4 | The EODHD code is removed, together with the records that describe it |
| 5 | The first source from end to end: the SEC. It needs no agent and proves the three layers and both reports |
| 6 | The other tagged sources: EDINET, the European filings, DART |
| 7 | The agents: the reader first, with a pilot that measures its cost, then the finder, then the one that looks into findings |
| 8 | Metrics, the QARP screen, prices |

## Not decided here

- Which fund, and which securities are added by hand.
- The tables of the three layers, and whether the migrations start again from the first.
- How many fiscal years of history are wanted, and when interim periods are read.
- Where the industry class and the prices come from.
- Which model does which job. The pilot decides it, against figures already known to be right.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep EODHD and clean it by rules and corrections (ADR 0033) | Tried. Each fix was read from a primary source anyway, and what was not checked stayed unknown |
| Another paid vendor | The same blindness: the vendor's mapping is hidden, and a figure cannot be traced to a document |
| Keep the all-cap universe of 11,473 companies | Reading documents for that many companies is not affordable, and most are never candidates |
| Let agents read every report, tagged or not | Tagged data is exact and free to parse; a model is slower, costs money and can misread |
| Agents as sessions of Claude Code, as in ADR 0037 | Not repeatable without a person, not testable, and the cost of one answer is not known |
| Agents hosted by Anthropic and set up in its Console | Made for long, open-ended work, billed for running time as well as tokens. These jobs are single questions about files that are on this machine. It can be looked at again for the finder |
