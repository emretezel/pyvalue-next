# ADR 0064: A period that would be negative is joined with its neighbour

- Status: Accepted. Built on 2026-12-10, in the commit that adds this record.
- Date: 2026-12-10
- Adds to ADR 0055: a rule for the rows the load makes by subtraction.
- Changes ADR 0053: a row made by subtraction that is negative where the figure cannot be is no longer stored. It is still reported.
- Goes with: ADR 0050, ADR 0062, ADR 0063.

## Context

The load makes a quarter by subtracting one year-to-date amount from the next (ADR 0055). Where the later amount is the lower one, the row is negative. For a figure that cannot be negative, such as interest expense or capital expenditure, the load stored that row and reported it as `subtracted_negative` (ADR 0053): stored, so that the year's rows still added up.

After ADR 0063 took the differences within rounding, 257 such rows stayed. Their causes differ:

| Cause | Rows |
|---|---|
| One tag, and the two amounts come from two reports | 97 |
| The two amounts rest on different tags | 81 |
| Share issuance under one tag, a net line | 74 |
| One tag, one report | 5 |

Whatever the cause, the stored amount cannot be true. A metric that reads the quarter reads an impossible number, and so does every figure worked out from it.

## Decision

Decided by the author on 2026-12-10, on the example and the measurements below.

**Where a figure cannot be negative, a period whose amount would be negative gets no row of its own: it is joined with its neighbour into one longer row. The finding is written as before.** A made-up year:

| | Year to date | Row before | With the rule |
|---|---|---|---|
| First quarter | 30 | 30 | 30 |
| Half year | 60 | 30 | 30 |
| Nine months | 100 | 40 | not used |
| Year | 90 | −10, reported | second half: 30, and the −10 is still reported |

A real one, CF Industries' interest expense of 2022, in millions: the quarters were 241, 82, 46 and −25. They are 241, 82, and 21 for the second half.

What follows:

1. **The period joins the one before it.** A year-to-date amount that a later one falls below is not used. The later amount stays: the rest of the year is built on it, it is nearly always the newer report's, and the year's total must stay.
2. **A year's first period joins the one after it.** It is negative where a report gives it as a difference, six months less a second quarter that is larger. A year-to-date amount below zero is impossible in itself, and is not used.
3. **If the longer row would still be negative, it grows further back**, to the year's first day if need be.
4. **Within the rounding nothing changes.** A negative difference no larger than the rounding of its two amounts is zero (ADR 0063), and its two amounts are both used.
5. **The finding is the same.** `subtracted_negative` names the period the plain subtraction would have cut, and the negative amount it would have given. The period is now inside a longer row.
6. A figure that can be negative, such as income tax, is not touched.
7. The load already makes one longer row where a quarterly report leaves a line out (ADR 0055), and where a newer report restates a stretch without splitting it (ADR 0050). This is a third case of the same answer.

## The trial

The rule was run in memory, through the load's own code, on every company.

| | Before | With the rule |
|---|---|---|
| Negative rows in these figures | 257 | 0 |
| `subtracted_negative` findings | 257 | 257, the same periods and amounts |
| Years of a company and figure touched | | 248, in 126 companies |
| Rows of those figures | | 578 go, 250 longer ones come |
| All figures | 613,054 | 612,720 |

- 233 of the 257 periods join the one before, and 24 are a year's first period.
- Of the 248 years, 116 go from four rows to three, 43 from four to two, 43 from three to two, and 46 end as a single row.
- The rows that go: share issuance 193, depreciation and amortization 133, capital expenditure 104, purchases of intangibles 68, buybacks 32, interest expense 22, dividends 22, cost of revenue 4.
- No other finding changes. No fiscal year and no share count changes.

Three effects the trial showed:

1. **Three yearly amounts can no longer be formed.** EBIT and gross profit are worked out period by period, from rows of the same period (ADR 0049). Where interest expense is a half-year row and pretax income is two quarters, no EBIT is made for that half. Six worked-out rows go, four of EBIT and two of gross profit, and with them CF Industries' EBIT of 2022 (5,374 million), Vistra's EBIT of 2018 (453 million) and XPO's gross profit of 2022 (2,773 million). The cure is a second pass that adds up quarters over a longer row. It would act across the whole database, and is left as a question of its own.
2. **Four yearly sums are one rounding unit higher**: the share issuance of Exelon (2020), IQVIA (2019) and Sempra (2020), and West Pharmaceutical's interest expense of 2024. The joined row there is a difference within the rounding, so it is zero by ADR 0063. Exelon's rows add up to 46 million where the year says 45.
3. **Which neighbour is a choice in 48 years.** There, joining with the period after would also leave no negative row.

## What else was considered

| Option | Why not |
|---|---|
| Leave the rows stored and reported | 257 impossible amounts stay in the table, and feed the figures worked out from them |
| Leave the period out | The year has a hole, and its total cannot be formed from its rows |
| Keep as many rows as possible | It would save 4 rows in 4 years, at the price of a second mechanism that chooses among the year's amounts |
| Join with the period after, where that also works | The earlier year-to-date amount would stand against the later one, which the year's total rests on |

## Consequences

- **The full run after the change** (2026-12-10), compared with the run before it, gave what the trial gave. 584 rows go and 250 come, in 126 companies, and no row changes its amount in place: 612,720 figures. No row of a figure that cannot be negative is negative. The three yearly amounts are absent and the four yearly sums are one unit higher. The fiscal years and the share counts are the same.
- **The findings file is the same, byte for byte**: 21,576 findings, 257 of them `subtracted_negative`. The period of each of the 257 is inside one longer stored row.
- **What a stored row means.** A row of a figure that cannot be negative is never negative. A year of such a figure can have fewer rows than it has quarters, and a `subtracted_negative` finding names the period that has no row of its own.
- **The table's check** still allows a negative amount made by subtraction in these figures. No such amount is stored now. The check is to be tightened in one migration when the causes of these findings are settled.
- **What stays open.** The causes of the 257: the two amounts from two reports (97), the different tags (81), share issuance under a net line (74). And the second pass over a longer row.
- No table changes.
- **The code.** `statements/periods.py` makes the longer row and returns the periods it joined; `statements/load/company.py` writes the finding from them, and no longer looks for a stored negative row.
