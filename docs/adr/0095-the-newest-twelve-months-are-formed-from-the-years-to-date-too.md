# ADR 0095: The newest twelve months are formed from the years to date too

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Adds a second way to form the trailing twelve months to the plain load of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md). The rows, and the period arithmetic of [ADR 0050](0050-in-period-rows-and-the-newer-report-wins.md) that makes them, are unchanged.
- Comes before the fallback of [ADR 0092](0092-a-gate-reads-the-newest-fiscal-year-where-twelve-months-cannot-be-formed.md): a gate reads the newest fiscal year only where neither way gives twelve months.
- One of seven records, ADR 0095 to ADR 0101, for the 72 gates that were open at 25 US companies that are not young: `docs/poc-agent.md`, "The 72 open gates of the companies that are not young".

## Context

The author's goal of 2026-12-23:

> "we need to fix all the issues 72 gates clear on non-young companies. Always remember the main goal of shortlisting quality companies and don't get distracted by unimportant details. These are largest US companies and the sec filings should include all data for us to calculate the figures, make resaonable assumptions if needed. If a line cannot be told, see whether it can be derived from other lines in a sensible way."

The load makes the newest twelve months out of four quarters, and a year's last quarter as the yearly report's amount less the first nine months. That quarter has to exist as a row of its own. At five of the 25 companies it does not, though every report states the figure:

| Company | Figure | Why the quarter has no row | Gates |
|---|---|---|---|
| AutoZone | Operating profit | The third quarter's report gives a first half that is 0.07 million off the half the second quarter's report printed. The load takes that as a stretch stated again and keeps it as one row of two quarters (ADR 0050) | 8 |
| ResMed | Gross profit | The same, by 0.002 million; and the newest report states the first quarter again, 817.7 where it was 820.8 | 2 |
| West Pharmaceutical | Interest expense | 0.5 million for 2025 and 0.7 for its first nine months: the fourth quarter would be negative, and has no row (ADR 0064) | 1 |
| Neurocrine | Capital expenditure | 34.0 for 2025 and 36.4 for nine months | 2 |
| MongoDB | Interest expense | 3.1 for the year and 3.3 for nine months | 1 |

A reader does not need that quarter. The twelve months to the newest quarter are the fiscal year, plus this year to date, less the same stretch of the year before. Every yearly and quarterly report prints those three.

## Decision

| # | Decision |
|---|---|
| 1 | **Where a flow's four newest quarters cannot be formed, its newest twelve months are the newest fiscal year, plus this year to date, less the same stretch of the year before** |
| 2 | **The fiscal year and this year to date are read from the figure's rows.** The stretch of the year before is read as the newest report that states it gives it: nearly always the newest quarterly report, in the column beside this year's. Both years to date are then on one basis |
| 3 | **The four quarters come first.** The sum is formed only where they cannot be, so no amount that was there moves |
| 4 | **A figure that cannot be negative gets no twelve months from a negative stretch or as a negative sum** |
| 5 | **A figure no tag states is worked out for the twelve months from the figures of the twelve months**, as the second pass works it out for any period: gross profit from revenue and a cost of revenue formed this way |
| 6 | **Nothing is added to a figure's rows.** The twelve months so formed are kept beside them (`Loaded.twelve_months`) and read by `Loaded.trailing` alone; `years.csv` shows them as one row |
| 7 | **The agent is told**: the prompt says how the twelve months are formed the second way, and the history of a figure says which way gave them |

On a small example, a company whose year 2025 is stated below its first nine months:

| Period | Printed | Row |
|---|---|---|
| Nine months of 2025 | 110 | |
| Year 2025 | 100 | the second half is one row; no fourth quarter of -10 |
| Nine months of 2026 | 90 | three quarters |
| Twelve months to September 2026, by quarters | | cannot be formed |
| Twelve months to September 2026, from the years to date | 100 + 90 - 110 | **80** |

## Why

- **It is the sum every analyst makes**, and the four quarters give the same amount wherever they can be formed. A property test holds that.
- **It needs less than the quarters do.** A quarter cut out of two years to date fails on a rounding of a thousand dollars between two reports. The three stretches are each printed.
- **One basis for the two years to date.** Where a newer report restates last year's stretch, it restates it beside this year's: the difference of the two is on the new basis, which is the best there is before the next yearly report.
- **Not a change of the period arithmetic.** The row of two quarters at AutoZone comes from a rule the statements load shares, that a stretch a newer report states again loses the cuts inside it. Changing it would change the rows of every company. A second reading of the twelve months changes none.

## What it costs

**A wrong fiscal year no longer leaves the twelve months absent.** Before, a year that contradicted its quarters often left no four quarters, and the open gate was an alarm nobody had built. Comfort Systems' wrong year 2025 (ADR 0096) showed it: with this rule alone its twelve months of revenue would have been 5,273 million, wrong, with every gate ready. Two things answer that. The quarter a year's amount and its nine months make negative is asked about, as a doubt (ADR 0099), for every figure that cannot be negative. And each amount this rule formed on the 407 companies was looked at beside its fiscal year when it was built. For a figure that can be negative, such as a profit, nothing raises a year below its nine months: that is as before.

## Consequences

- **14 of the 72 gates can be worked out by this rule alone**: AutoZone's 8 and ResMed's 2 with no request, and the twelve months of West, Neurocrine and MongoDB, whose doubt about the negative quarter the agent then settled (ADR 0099).
- **25 twelve-month amounts are formed this way on the 407 US companies**, at 18 companies; none that was there moved. 14 of them are an EBIT worked out from twelve months of pretax income and a net interest line, at companies whose EBIT had a row for each fiscal year and for the quarters since, and so no four quarters.
- **A gate that read the newest fiscal year (ADR 0092) reads the twelve months where they can now be formed.**
- **Tests**: `tests/regression/test_poc_open_gates_of_the_us_companies.py`, and a property test in `tests/unit/poc/test_poc_load.py`.
