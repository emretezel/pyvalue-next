# ADR 0130: A first stub year gives way to the year a newer report prints

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. It applies ADR 0050, the newer report always wins, to what a fiscal year is.
- Settles finding 51 of `docs/poc-agent.md` where a newer report prints the year.

## Context

A company that went public by merging into a blank-check shell files under the shell's number. The shell's first yearly report covers the months from its founding to the year's end, with no revenue. The next yearly report is the operating company's and prints the same year whole, as the comparative column.

| Rocket Lab's reports | The year 2020 they print | Revenue |
|---|---|---|
| The shell's report for 2020 | 28 July to 31 December 2020 | none |
| The report for 2021 | 1 January to 31 December 2020 | 35 million |

A company's fiscal years are worked out from each yearly report's own year, the newest first, and a period that overlaps a year already found is set aside. The shell's five months became the year 2020, the whole year in the newer report was set aside, and the year had no revenue, no cost of revenue and no capital expenditure.

## Decision

**Where a company's first yearly report covers less than a year, and a newer yearly report prints a period of a year's length that ends on the same day, that period is the year.** The newer report's amounts are then read for it, as for any year a newer report states again (ADR 0050). A report the shell filed again for the same months, an amended one, is treated with the first.

Only the first yearly report is so treated. A later short year is a change of the fiscal year's end, which a report for the transition period states, and is left as it is.

## Alternatives considered

- **Leave the shell's stub as the year.** Rejected: the figures of the year are then the shell's, of a company with no business.
- **Any short year gives way.** Rejected: after a change of its year's end a company may print twelve months to the new end beside the transition period, and that period overlaps the year before.

## Consequences

- **Rocket Lab's 2020 and IonQ's 2020 are the operating companies' years.** Rocket Lab's has revenue, cost of revenue and capital expenditure, and its return on added capital can be worked out: 4,942 of 5,278 gates (`data/poc/all-us-adr-0130/`), one more.
- **Ten rows the agent had given for the shells' months were dropped** at the two companies, "not printed" for revenue and income tax among them: they answered a year that is no longer the year. The three cases that left were asked again and kept (run `issue-4-ae`).
- **AST SpaceMobile's 2019 stays the shell's.** No yearly report prints the operating company's 2019, so the year has no revenue and its gate on the operating margin stays open.

