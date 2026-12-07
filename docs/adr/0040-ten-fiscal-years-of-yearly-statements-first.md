# ADR 0040: The first collection is ten fiscal years of yearly statements, tagged sources first

- Status: Accepted. Nothing of it is built yet. Three things were measured on 2026-12-06 with the author's EDINET key (ADR 0041). First, EDINET does keep ten years, to the day: a report leaves it ten years after it was filed, so the reports for fiscal 2016 leave from mid-March 2027 (years ending in December) and from June 2027 (years ending in March), and for three companies whose year ends in June or August they have left already. Second, the EDINET row of the Evidence table is too low. EDINET tags the group statements in full under Japanese rules (94 of the 147 reports of 2017 that were found), under international standards only from the reports filed in 2019, or 2020 for a year ending in December, and under US rules not at all. So about 65 to 80 Japanese reports go to the reader agent, not 0. Third, one point of the count is open: it takes every second report for the untagged years, which leaves out the balance sheet at the end of fiscal 2015 that the ten-year return gate reads. That is one more report for each of roughly 370 to 480 companies, or the oldest year's return taken on year-end capital. The author has not decided it. On 2026-12-07 ADR 0048 kept the window of ten fiscal years for every metric, and ADR 0050 decided how interim periods are stored when they are read: in-period, made from the year to date. On 2026-12-07 ADR 0054 changed the order for the SEC: its quarterly reports of ten years are downloaded before the load is built, and before the other sources' yearly reports.
- Date: 2026-12-06
- Settles: the open point of ADR 0038 on how many fiscal years are wanted and when interim periods are read. The window of 13 fiscal years that ADR 0034 set for the provider's payloads does not carry over to the new sources.

## Decision

On 2026-12-06 the author settled what is collected first for the universe of ADR 0039.

| # | Decision |
|---|---|
| 1 | Ten fiscal years of each company: today, fiscal 2016 to 2025. The oldest report also prints the balance sheet of the year before, and that is kept |
| 2 | Yearly statements first. Interim periods are read later, source by source |
| 3 | The companies whose regulator publishes no tagged data stay in the universe. Their reports are read last, by the reader agent |

The order follows the steps of ADR 0038:

| Order | Source | Companies | Read by |
|---|---|---|---|
| 1 | The SEC | 567 | Code |
| 2 | EDINET | 146 | Code. It needs a key the author has to register for |
| 3 | The European store of tagged filings | 200, from about fiscal 2020 | Code |
| 4 | Korea's DART | 1, SK hynix | Code |
| 5 | Europe's years before the tagged ones | The same 200 | The reader agent |
| 6 | Companies with no tagged source, and the 47 European ones outside the store | 164 | The reader agent. Germany's own register is looked at first |

### What "tagged" means here

A tagged source publishes each figure with a label a program can read: revenue, the amount, the currency, the period. Code reads it with no judgement and at no cost per report. An untagged source is a document made for people, usually a PDF: the statement pages have to be found and the numbers read off them. That is the reader agent's job, and it is what the monthly budget of ADR 0038 pays for.

## Why

- **The author decided it** on 2026-12-06. Asked for the history, the author asked how many years the QARP screen needs at the least; the answer below is ten. On the interim periods: "6 yes". On the markets without tagged data: "8 yes they stay read last".
- **Ten years is the least the screen can run on.** Its gates, as the legacy project wrote them (`screeners/quality_reasonable_price_primary.yml`), read this much history:

| Gate | History it reads |
|---|---|
| Return on invested capital above 12% in 7 of the last 10 years; the worst return of those 10 | 10 years of income statements and 11 year-end balance sheets, because the return is taken on the average capital of a year |
| Stability of the gross margin; no loss year; the median of cash conversion | 10 years |
| The worst operating margin | 7 years |
| Growth of the share count; return on added capital | 5 years, 6 balance sheets |
| Growth of owner earnings | 7 to 10 yearly points. Each point needs the three balance sheets before it |

- **Ten reports give eleven balance sheets.** A yearly report prints the year before beside its own. So fiscal 2016 to 2025 hold every balance sheet the ten-year gates need.
- **Thirteen years would nearly double the reading for one gate.** It gives the owner-earnings gate ten points where ten years give eight, and changes no other gate. The untagged reports to read go from about 1,200 to about 2,200 (see Evidence).
- **Yearly first, because the tagged sources differ most in their interim data.** Europe has no tagged interim statements at all. A yearly history for every company comes sooner than a full one for some.
- **Read last, not left out.** The 164 companies without a usable tagged source are 15% of the universe. Leaving them out would make the screen blind to Australia, Switzerland and a third of the Canadian companies; reading them last costs nothing until the tagged sources are done.

## Evidence

Measured on 2026-12-06 with the counts of ADR 0039. A report here is one yearly report that an agent has to read; since a report prints two years, every second one is counted.

| Group | Companies | Untagged reports, ten years | Thirteen years |
|---|---|---|---|
| The SEC, form 10-K | 468 | 0 | 0 |
| The SEC, form 20-F or 40-F | 99 | 0 | 99 |
| EDINET | 146 | 0 | 292 |
| The European store | 200 | 439 | 766 |
| Europe, not in the store | 47 | 94 to 235 | 141 to 329 |
| No tagged source | 117 | 585 | 819 |
| **Total** | **1,077** | **1,118 to 1,259** | **2,117 to 2,305** |

The lower figure for the 47 assumes their tagged filings can be fetched from their national register; the higher one that every year is read from a document.

**What the reading would cost,** at the estimate per report of ADR 0038, for ten years:

| Model | All at once | Through the batch service |
|---|---|---|
| Claude Haiku 5.5 | USD 11 to 13 | USD 6 |
| Claude Sonnet 5.5 | USD 123 to 138 | USD 62 to 69 |
| Claude Opus 5.5 | USD 246 to 277 | USD 123 to 139 |

**What these numbers rest on.** None of it is tested yet.

| Assumption | Where it comes from |
|---|---|
| A report costs what ADR 0038 estimates | An estimate. The pilot of ADR 0038 measures it on 20 reports |
| A foreign company's filings at the SEC are tagged from fiscal 2017, and that report carries the two years before | The SEC's rule for filers under international standards; not measured |
| EDINET serves ten years of yearly reports | The law asks for five. In September 2022 the regulator announced that its renewed website would show them for ten. Whether it does, and whether the service for programs does the same, is not confirmed |
| The first year a company has in the European store is the first tagged year that exists | The store has gaps: Generali and Sodexo lack 2023 there. A gap after the first year is fetched from the national store, not read from a PDF |
| The first tagged European year | 2020 for 43 of the 200, 2021 for 122, 2022 or later for 35 |

## Consequences

- **The owner-earnings gate runs on eight points, not ten.** That is inside what the gate allows.
- **A company with fewer than ten years of statements fails the ten-year gates,** as it did before.
- **Europe's older years are the largest single block of reading:** 439 reports for 200 companies whose tagged years start around 2020.
- **Japan depends on the key, and on time.** If EDINET keeps ten years, the report for the year to March 2017 leaves it in mid-2027. The Japanese reports should be downloaded soon after the key works.
- **Germany needs its own look.** 42 German companies have tagged filings at their national register and none in the free store.
- **At the budget of ADR 0038** the reading for ten years is one to two months of it on Claude Sonnet 5.5, less through the batch service.
- **The interim tables stay empty for the new sources at first.** A metric over the trailing twelve months falls back to the fiscal year until interim periods are read.

## Not decided here

- Whether three more years are read later, and for which companies. One way is to read them only for the companies that pass every other gate.
- When interim periods are read, and for which sources.
- Which model reads the reports. The pilot of ADR 0038 decides it.
- How the German register is reached.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Thirteen fiscal years, as under ADR 0034 | About 1,000 more reports for two more points of one gate |
| Fewer than ten years | The ten-year gates could not be computed for any company |
| Leave out the companies without a tagged source | 164 companies, 15% of the universe, and whole markets |
| Interim periods together with the yearly ones | It delays a yearly history for every company, and Europe has no tagged interim data |
