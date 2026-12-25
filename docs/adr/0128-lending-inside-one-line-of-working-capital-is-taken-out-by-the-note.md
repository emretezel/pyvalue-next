# ADR 0128: Lending inside one line of working capital is taken out by the note

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: The author chose decision 1 on 2026-12-25, from two choices put to them ("Take it out"). The same day the author confirmed two things ADR 0126 had decided without them: a company's own total of working capital is the figure and the lines beside it are not added ("Total alone"), and income taxes inside a one-line total are taken out ("Take them out"). How decision 1 is carried out, decisions 2 and 3, is Claude's.
- Settles finding 55 of `docs/poc-agent.md`.

## Context

General Motors prints one line for all its changes in operating assets and liabilities, and gives the parts in a note. One part is "Wholesale receivables funded by GM Financial", what it lends its dealers. Lending is left out of working capital elsewhere: at Ford and PACCAR, which print such a line on the statement (ADR 0126).

| General Motors 2024 | Working capital added |
|---|---|
| The one line, without its income taxes | 1,241 |
| Without the wholesale receivables too | -5,100 |

The note's line stands under a tag of the company's own. Its sign inside the line is not known to code, as an income-tax line's is.

## Decision

| # | Decision |
|---|---|
| 1 | **Lending inside one line of working capital is taken out**, as it is where a statement prints it |
| 2 | **The check asks.** Where the figure rests on one line that stands for every change, and the report states for the same period a change in lending that its cash-flow statement does not print, the figure is doubted |
| 3 | **The agent gives a row that names the one line and the lending beside it**, the lending with the sign that takes it out, one row for each fiscal year's last day. Such a row keeps its lending term, where everywhere else a line the meaning leaves out is passed over (ADR 0123), and code goes on taking the income taxes out of the line (ADR 0126). "Right as loaded" settles the doubt where the note does not give the lending as a part of the line |

## Alternatives considered

- **Leave it inside.** Put to the author and not chosen.
- **Take it out in the load**, as income taxes are. Not possible: a company's own tag says nothing of the sign.

- **Read the note's other parts in the line's place.** Tried first: the agent could not, because the one line is a line of the statement that the check then asks for, and it said so ("cannot tell", run `issue-4-aa`).

## Consequences

- **The check raises General Motors alone**, for its ten fiscal years. Asked of every kind the meaning leaves out, it had raised Chevron, Devon and Expand Energy for tags of notes that have nothing to do with the line, an oil company's measure of its reserves among them; it asks about lending only.
- **General Motors' ten years are read without the lending** (run `issue-4-ab`, ten rows, USD 0.02): 2024 is -5,100 million. All ten agree outright with the blind reader's first reading.
- **Its quarters keep the lending.** A quarterly report prints the one line and no note, so the twelve months to a quarter are the last fiscal year without the lending and the quarters since with it.
- **With the author's two confirmations, every reading that is not outright is one the author has decided**, or the company's own layout:

| The 225 readings, held against `data/poc/all-us-adr-0128/` | Readings |
|---|---|
| Agree outright | 202 |
| Second reading: Coca-Cola, whose reader kept the income taxes inside the one line ("Take them out") | 7 |
| Second reading: Cigna, whose "Other, net" its own reports set in the section | 9 |
| Differ: Darden, whose reader added the lines beside its own total ("Total alone") | 7 |
