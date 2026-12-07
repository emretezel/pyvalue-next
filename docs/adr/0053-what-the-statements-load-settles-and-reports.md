# ADR 0053: What the statements load settles itself, what it reports, and the checks that stay

- Status: Accepted. Nothing of it is built yet: the load and its report come with part 3 of step 5 (ADR 0045). ADR 0055 adds three findings: `year_differs`, `fact_stated_twice` and `report_not_read`.
- Date: 2026-12-07
- Supersedes: ADR 0030 as a whole. Its checks were written for EODHD's payloads; most of them went with that code (ADR 0038), and of the ones that judge a figure by itself four stay and two go.
- Goes with: ADR 0049 (the mapping rows that settle a finding), ADR 0050 (the newer report wins), ADR 0052 (the tables and their constraints).

## Decision

On 2026-12-07 the author agreed what the load of a source's facts into the table of figures settles itself, what it reports, and who settles each finding. The checks are plain code: the same files give the same report.

| # | Decision |
|---|---|
| 1 | **What code can settle without a judgement, it settles, and does not report** |
| 2 | **What a row of the mapping file settles is reported** for the author, and an agent may propose the row |
| 3 | **What only a person can judge is reported** and stored as it is, unless it is impossible |
| 4 | **A figure the company does not print is not a finding.** Each metric decides what an absent figure means (ADR 0048) |
| 5 | **Where and how the findings are written** is decided with the agents' work lists, which the author deferred. As with the download, the load writes them as files under `data/reports/` and prints its counts once at the end |

### Settled by code, not reported

| Case | How often | How |
|---|---|---|
| The cover data gives a wrong period end | 3 reports | The dates of the figures are read (ADR 0050) |
| A second currency in a report | 20 reports of 6 companies | It is not read (ADR 0050) |
| A main-statement line shown only split up | 2.0% of the lines | The parts are added (ADR 0049, ADR 0051) |
| A figure missing from a quarterly report | Interest income missing from 20 of 58 quarterly reports | A longer row (ADR 0050) |
| A newer report states a period again, by any amount | Revenue changed in 10.7% of the periods stated twice | The newer report wins (ADR 0050) |

### Reported, settled by a row of the mapping file

| Finding | How often | Who settles it |
|---|---|---|
| `unplaced_line`: a main-statement line that no row places and no sum of the filing explains | Counted by the load | The author adds a row; an agent may propose it |
| `own_tag_only`: a figure found only under a company's own tag | About 170 pairs of a company and a figure, in 131 companies | An agent proposes the row, code checks it against the filing's sums and label, the author approves it (ADR 0049) |

### Reported, for a person to look at

| Finding | How often | What happens |
|---|---|---|
| `filing_sum_differs`: one of the filing's own sums does not hold | At most 3.2% of the sums (2,954 in 1,569 reports), an upper limit | Only a sum that touches a mapped figure matters |
| `restated`: a later report changes a figure by more than 5% | 1% to 7% of the figures stated twice, by figure | Nothing: it shows where a history has a step (ADR 0050) |
| `subtracted_negative`: a row made by subtraction is negative where the figure cannot be | Not measured | Stored, so the year still adds up (ADR 0052); a person looks at it |
| `short_history`: a company with fewer than ten fiscal years | 84 of 566 | Where it filed earlier reports under a former SEC number, a row of `identifier.csv` |

### Left to an agent, in its own plan

| Case | How often |
|---|---|
| A yearly report without tagged statements | 391 at the SEC. An agent reads the pages saved for it (ADR 0046) |

### The checks of a figure

| Check | Found on the mapped figures | Outcome |
|---|---|---|
| `impossible_negative`: a negative where the figure cannot be (the list of ADR 0052) | 34 figure-years in 14 companies | The figure is left out and reported; the fact stays as filed. A sign row of the mapping file can settle a company's tag (ADR 0049) |
| `absurd_value`: an amount of 10^17 or more, either way | 0 | Kept as a cheap guard: the figure is left out and reported |
| `scale_outlier`: a year 50 times larger or smaller than both its neighbours, while they are within 50 times of each other | 5; and share counts a thousand or a million times off between two reports in about 10 companies | Stored and reported |
| `gross_profit_mismatch`: gross profit is not revenue less cost of revenue, within 1% of revenue | 91 | Stored and reported. Mostly the cost line the mapping chose leaves out depreciation, so the fix is a mapping row |
| The two sides of the balance sheet differ | 0 of 5,527 | Dropped: it is one of the filing's own sums, which `filing_sum_differs` checks |
| A zero interest expense beside debt | 4 | Dropped: when such cases were read in the first design, the zero was usually real |

The check `scale_outlier` reads share counts too, which ADR 0030's did not.

## Why

- **A missing value is safer than a wrong one** (ADR 0030), so an impossible figure is left out. But a figure that may be right is kept: the filings are the companies' own, and the checks find almost nothing on them.
- **A finding goes to whoever can settle it.** Code settles what needs no judgement. A mapping row settles what is about tags. A person looks at what only a person can judge.
- **The vendor's checks found the vendor's defects.** On official filings the two sides of the balance sheet never differed, and a zero interest beside debt was usually real.
- **The filing's own sums are the better check.** Each filing says which lines add up to which total; 95.4% hold exactly.

## Evidence

Measured on 2026-12-07 on the figures the draft mapping found in the 5,638 original yearly reports with tagged statements. Details in `docs/sec-tags.md`.

| Point | Measurement |
|---|---|
| The filings' own sums | 92,005 checked in 5,637 reports: 95.4% hold exactly, 1.4% within the rounding, 3.2% do not; the last is an upper limit, because where a filing gives two breakdowns of one total the script added both |
| Negatives where a figure cannot be | Interest expense 12, capital expenditure 3, depreciation 2, dividends 10, repurchases 6, cash 1. 31 of the 34 are a sign typed wrong with the right size, as in Disney's interest expense of 2023 to 2026; Rogers' cash of -6 is an overdraft, KKR's line includes accretion, Con Ed's is -1 |
| Real negatives | Equity in 285 reports, minority interest in 111. Not checked |
| Stated zeros | Common, and not the same as no figure: 354 reports state zero repurchases, 270 zero short-term debt |
| The checks of ADR 0030 on the mapped figures | The two sides differ in 0 of 5,527 reports; impossible values 28 (the 34 negatives less the 6 repurchases, which the old list did not cover); gross profit mismatch 91; zero interest beside debt 4; scale outlier 5 |
| Share counts off in scale | In about 10 companies one report states a count a thousand or a million times off from another report's count for the same period |

## Consequences

- **`pyvalue.statements.checks` changes in part 3:** `is_zero_interest_with_debt` and `balance_sides_differ` go; the lists of figures follow ADR 0052; `is_scale_outlier` also reads share counts.
- **The load reports by name,** with the company, the report, the figure, the period and the amounts, so that an agent's work list can be built from the report when its form is decided.
- **No check corrects a figure.** A correction is a mapping row the author approved.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep every check of ADR 0030 | Two of them check what the filing's own sums already check, or what was found to be real |
| Leave out a row on a scale outlier, as ADR 0030 did | A missing year breaks every ten-year measure, and the check found only 5 on official filings: few enough for a person to look at each |
| Turn the sign of an impossible negative in the load | Wrong for 3 of 34; a sign row approved by the author does it where it is right |
| Report every absent figure | A quarter of the reports print no cost of sales; that is a fact about the company, for the metric |

## Not decided here

- **The form of the report and of the agents' work lists.** Deferred by the author.
- **What an agent does with a sum that does not hold.** With the agents' work lists.
- **The checks of a figure across two sources,** for a company the SEC and the European store both have. With the comparison of the two, in part 2.
