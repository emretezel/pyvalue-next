# ADR 0063: A negative difference within the rounding of its amounts is zero

- Status: Accepted. Built on 2026-12-10, in the commit that adds this record.
- Date: 2026-12-10
- Adds to ADR 0055: a rule for the rows the load makes by subtraction.
- Goes with: ADR 0050, ADR 0053, ADR 0062.

## Context

The load makes a quarter by subtracting one year-to-date amount from the next (ADR 0055). Both amounts are rounded, each to half its rounding either way, so their difference can be off by one rounding. Where nothing happened in the quarter that gives a small negative. CVS's share buybacks of 2023, in millions:

| | Amount |
|---|---|
| Nine months | 2,013 |
| The year | 2,012 |
| Fourth quarter, by subtraction | −1 |

For a figure that cannot be negative, the load stores such a row and reports it as `subtracted_negative` (ADR 0053). After ADR 0062 the first full run had 317 of them. Sorted by cause, 57 were of this kind: one tag, and a difference no larger than the rounding of its two amounts. They say only that about nothing happened in the period.

## Decision

Decided by the author on 2026-12-10, on the example and the trial below.

**Where a figure cannot be negative, a negative difference no larger than the rounding of the two amounts it is made from is zero.** In millions, both amounts rounded to a million:

| Nine months | The year | Fourth quarter before | With the rule |
|---|---|---|---|
| 2,013 | 2,012 | −1, reported | 0 |
| 2,013 | 2,010 | −3, reported | −3, reported: more than the rounding |
| 2,013 | 2,014 | 1 | 1 |

What follows:

1. The rounding is the coarser of the two amounts'. It is the test the load already uses to say that two reports state the same figure (ADR 0055).
2. A figure that can be negative, such as income tax, is not touched: a small negative there can be true.
3. A small positive difference stays: it can be true as well.
4. The row stays marked `subtracted`, and rests on the same facts. Nothing is reported for it.
5. The same holds for a year's first row where one report gives it as a difference. Logitech's six months of dividends, 113.971 million, less its second quarter, printed as 114.0 million, is a first quarter of zero.
6. The rows of such a year add up to a little more than the year's own amount: CVS's four quarters of 2023 add up to 2,013, where the yearly report says 2,012. The difference is never more than the rounding.

## The trial

The rule was run in memory, through the load's own code, on every company.

| | Before | With the rule |
|---|---|---|
| Rows set to zero | | 60, in 46 companies |
| `subtracted_negative` findings | 317 | 257 |
| Other stored rows that change | | 2 |

The 60 are share issuance 32, buybacks 15, dividends 6, purchases of intangibles 4 and interest expense 3; the largest is one million. Three of them rest on two different tags and were not among the 57: one each of Dell, Diamondback and Otis. Two rows of EBIT change, because EBIT is worked out from interest expense: State Street's fourth quarter of 2021 by one million and Toast's by 0.4 million. No other figure, no fiscal year and no share count changes, and no finding comes: one `scale_outlier` finding, on State Street's interest expense of 2021, names a year's amount one million higher.

## What else was considered

| Option | Why not |
|---|---|
| Leave them | 60 rows are stored as small negatives where the figure cannot be negative, and their findings hide the ones that need a look |
| Set every negative difference of such a figure to zero | The other 257 are larger than the rounding. They point at something real: two reports that read a line differently, a net line, a tag that changed |
| The same for a small positive difference | It can be true, and nothing is wrong with it |

## Consequences

- **The full run after the change** (2026-12-10), compared with the run before it, gave what the trial gave: 60 rows are zero, in 46 companies, and the two rows of EBIT differ. There are 613,054 figures, as before, and the fiscal years and the share counts are the same.
- **The findings** fall from 21,636 to 21,576: 60 `subtracted_negative` go and 257 stay.
- **A first run set 56 rows to zero, not 60.** The code then covered the difference of two years to date, and not a year's first row that one report gives as a difference: Logitech's four. The trial had covered both, and the code was brought in line with it before the commit.
- **What stays open.** The other causes of the 257 negative subtracted rows: one tag whose two amounts come from two reports (97), two amounts that rest on different tags (81), share issuance under a net line (74), and five inside one report.
- No table changes.
- **The code.** `statements/periods.py`, which makes a year's rows, is told whether the figure can be negative; `statements/load/company.py` tells it, from the list in `statements/figures.py`.
