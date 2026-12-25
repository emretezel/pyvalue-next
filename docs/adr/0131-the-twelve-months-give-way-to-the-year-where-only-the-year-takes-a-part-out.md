# ADR 0131: The twelve months give way to the year where only the year takes a part out

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. It follows from the author's choice to take lending out of a one-line total (ADR 0128).
- Settles finding 57 of `docs/poc-agent.md`.

## Context

General Motors prints one line for all its changes in working capital, and a note in its yearly report gives the parts. The author chose to take the lending among them out (ADR 0128), which a row does for each fiscal year. A quarterly report prints the one line and no note, so a quarter holds the lending.

The newest twelve months are the newest fiscal year, plus this year to date, less the same stretch of the year before. For General Motors that sum would be the year without the lending and two stretches with it: neither basis.

## Decision

**Where the newest closed fiscal year of working capital added is read by a row that takes a part out of one line, the figure has no trailing twelve months.** The screen then reads the newest closed fiscal year in their place, as it does for any figure whose twelve months cannot be formed (ADR 0092), and the check does not ask for the twelve months.

## Alternatives considered

- **Leave the twelve months as they are.** Rejected: they mix the two bases, and the difference is the size of the figure.
- **Take the lending out of the quarters by an estimate.** Rejected: no report states it for a quarter.

## Consequences

- General Motors' working capital for the newest period is its fiscal 2025 amount, at most three quarters old.
- No other company has such a row.
