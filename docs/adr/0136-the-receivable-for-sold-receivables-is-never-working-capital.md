# ADR 0136: The receivable booked for sold receivables is never working capital added

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: The author, on 2026-12-25, from three questions put to them with the figures below. The author chose "Take it out" for the first, "Stay out" for the second and "Count it whole" for the third. How decision 1 is carried out is Claude's.
- Confirms decision 2 of ADR 0123 and decision 3 of ADR 0135.

## Context

Reading every counted line's name (ADR 0135) left three questions that were the author's.

**A receivable for receivables a company sold.** Archer-Daniels-Midland sells its trade receivables and books what it has not been paid as a new receivable. Its cash-flow statement counts that line among its changes in operating assets and liabilities and shows the collection under investing, in each year from 2016 to 2020. The cash was collected, and the figure read it as tied up:

| Archer-Daniels-Midland | With the line | Without it |
|---|---|---|
| 2016 | 8,910 | 847 |
| 2018 | 8,632 | 794 |
| 2020 | 5,923 | 1,320 |

**A tax line the page names widely.** About sixteen companies print "Accrued taxes" or "Taxes payable", without the word income, and file the line as income taxes: Dover, FirstEnergy, Mettler-Toledo, Entergy, Expedia among them. The load leaves such a line out by its tag (ADR 0123, decision 2); a reader of the page alone would count it.

**Lending inside a receivables line.** IBM prints "Receivables (including financing receivables)". The lending inside it, about 4.3 billion in 2020, is given only by the report's discussion, rounded to a tenth of a billion.

## Decision

| # | Decision |
|---|---|
| 1 | **The receivable a company books for receivables it sold is never working capital added**: the author's choice. The load leaves it out by its tag's words, `ReceivableFromSecuritization` and `DeferredPurchasePrice`, and the mapping's row for the standard tag is removed |
| 2 | **A tax line the company files as income taxes stays out, whatever the page calls it**: the author's choice |
| 3 | **A line that joins lending with trade receivables is counted whole**: the author's choice for IBM |

## Alternatives considered

- **Leave the line as printed.** Put to the author and not chosen: Archer-Daniels-Midland's owner earnings would stay about 8 billion a year too low for 2016 to 2020.
- **Count a tax line the page does not call income taxes.** Put to the author and not chosen.
- **Take IBM's lending out by the discussion's rounded amounts, or leave IBM out.** Put to the author and not chosen.

## Consequences

- **Nine yearly amounts of working capital added moved at four companies** (`data/poc/all-us-adr-0136/` against `all-us-adr-0135/`): Archer-Daniels-Midland's five, 2016 to 2020, which a gate reads; Dow's and DuPont's 2015 and T-Mobile's 2014 and 2015, which are older than the ten years. No gate's readiness changed: 4,942 of 5,278, and 18 doubts asked.
- **Archer-Daniels-Midland's 2018 and 2020 were read by a reader** (`docs/readings/poc-working-capital-sold-receivables-2.csv`): 794 and 1,320 million, as loaded. The reader said that the amount for 2018 with and without the line had reached it with its task, so only 2020 is a blind reading.
- **Operating cash flow stays as printed, and that is open.** Archer-Daniels-Midland's is -4,784 million for 2018, with 7.8 billion of collections under investing. The two cash-conversion gates and the price gate read it, so the same sale of receivables still weighs on those three gates for 2016 to 2020. Adding the collections back is a change to a total the statement prints, and was not put to the author.
- **Exelon's 2020 keeps the same kind inside "Other assets and liabilities"**: its statement prints no line for it, so nothing can be taken out.
