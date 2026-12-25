# ADR 0127: The year of a fresh start is its two periods together

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: The author chose decision 1 on 2026-12-25, from three choices put to them ("Add the two periods"). How it is carried out, decisions 2 and 3, is Claude's and has not been read by the author.
- Settles finding 56 of `docs/poc-agent.md`.

## Context

A company that comes out of bankruptcy with new books prints the year in two periods: the old company's up to the day, and the new company's from the next. Expand Energy, then Chesapeake, did so in 2021:

| Period | Working capital added |
|---|---|
| 1 January to 9 February 2021, the predecessor | -851 |
| 10 February to 31 December 2021, the successor | 37 |
| The year | -814 |

The trial took the latest period that ends on the year's last day for the year, so every flow of 2021 was the successor's ten and a half months.

## Decision

| # | Decision |
|---|---|
| 1 | **The year's flows are the two periods together**, so that the year has twelve months like every other |
| 2 | **Two periods of a yearly report are one year where the second begins the day after the first ends, the two together are a year long, and the report shows no period over both.** The trial's view of the report then holds, for each line, the sum of its two amounts for the joined period, and that period is the report's own year |
| 3 | **A line printed for one of the two periods only counts with that amount.** A balance is not touched: it is the new company's |

## Alternatives considered

- **The second period only**, as it was. Put to the author and not chosen.
- **Leave the year out.** Put to the author and not chosen: the two periods are on different accounting bases, and still the year's cash flows are the sum.

## Consequences

- **Three companies print a year so within the years the trial reads**: Expand Energy 2021, Corteva 2017 and Tradeweb 2018. The last two are not bankruptcies: a merger and a change of owner put new books in place in the middle of the year, and the report prints the year the same way.
- **Expand Energy's 2021**: working capital added -814 million where it was 37, revenue 5,809 where it was 5,549. The blind reader's -814 agrees.
- **Corteva gets a fiscal year 2017 it did not have**: its second period alone, four months, was no year. The year has flows and no balance sheet in any report the trial reads, so its cash and debt at the end of 2017 are absent; the agent settled nine of the ten cases this raised as not printed, and one is asked still (run `issue-4-aa`).
- **No gate's readiness changed**: 4,941 of 5,278 (`data/poc/all-us-adr-0128/`).
- **The quarters of such a year are not joined.** They are older than the twelve months any gate reads.
