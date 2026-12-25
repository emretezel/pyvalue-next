# ADR 0129: A tax line the report's own sums put under the one line is inside it

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: Claude, without a question to the author. It carries out the author's answer of 2026-12-25 that income taxes inside a one-line total of working capital are taken out (ADR 0126, ADR 0128), in a place ADR 0126 had left out. The author has not read this record.

## Context

ADR 0126 takes the income taxes out of working capital that a statement prints as one line, by the tax line a note states inside it. It took only a tax line the cash-flow statement does not print: one the statement prints was held to stand beside the line.

Darden prints "Change in current assets and liabilities" and, under the statement, the parts of that line, "Prepaid/accrued income taxes" among them. The parts are lines of the statement, so the taxes stayed inside. A blind reader, given the author's answers, took them out:

| Darden | The one line | Its income-tax part | Without it |
|---|---|---|---|
| Fiscal 2021 | 25.9 | 289.1 | -263.2 |
| Fiscal 2023 | -175.7 | 143.3 | -32.4 |

## Decision

**A standard income-tax line is inside the one line where a note states it, or where the report's own sums make it a part of the line**, at any depth. A tax line the statement prints that is no part of the line by the report's own sums stands beside it, as before. The page's name for the line still has to be income taxes and nothing else.

## Alternatives considered

- **Leave a part the statement prints inside.** Rejected: the same line of working capital would hold its taxes at Darden and not at Coca-Cola, by where the company prints the parts.

## Consequences

- **42 yearly amounts moved at five companies**, and no gate (`data/poc/all-us-adr-0129/` against `all-us-adr-0128/`): Darden, Intuit, Vertiv, Church & Dwight and W.W. Grainger.
- **Every moved year the gates read was read by a blind reader**, as ADR 0124 asks: Darden's ten in the confirming read of its years, and the other 22 in `docs/readings/poc-working-capital-tax-part-22.csv`. All agree outright.
- **The readings of every company-year no page holds now all agree**: Darden, Cigna and Coca-Cola were read a second time with the author's answers of 2026-12-25 in the readers' brief, and `poc-working-capital-outline-years-225.csv` holds those readings: 225 of 225 outright.
