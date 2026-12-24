# ADR 0122: A year whose page shows no layout is held against the nearest report's page

- **Status**: Accepted
- **Date**: 2026-12-24
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. It adds to ADR 0121 and changes none of the author's rule (ADR 0119).

## Context

ADR 0121 reads where a cash-flow statement's section of changes ends off the page of the report that states a year. It left two gaps, and the check fell back on the tagged outline for both:

- **Fiscal 2016.** The newest report that states it is the yearly report of 2018, filed before the tags were in the page. Its page shows no layout to code.
- **A section's own heading that ends with "adjustments".** Howmet prints "Changes in assets and liabilities, excluding effects of acquisitions, divestitures, and foreign currency translation adjustments". The reader of sections took every heading that speaks of adjustments for the heading over the whole reconciliation, and found no section there.
- **A statement with no heading over its changes**, at about one company in twelve. Nothing says where a section ends, so no check asked anything. Arthur J. Gallagher prints "Net change in accrued compensation and other accrued liabilities" under a tag of its own, which the load does not read: 363 million in 2024, beside a working capital added of 322 million that is -41 with it.
- **"Right as loaded" given before the layout could be seen.** 29 rows at 19 companies said so while the page reader missed the padding (ADR 0121), and went on settling the doubts they were given for.

A blind reading of one year at each of the 46 companies that no page's layout held found 33 that agree outright, nine with the reader's second reading and four that differ. Most of the thirteen were years of 2016 with one of these causes.

The first gap showed in the figures. Where the agent had mended 2017 to 2025 by the page, 2016 kept its old lines. A small made-up example:

| Fiscal year | Lines read | Held against | Working capital added |
|---|---|---|---|
| 2016 | Receivables, inventories, "other, net" | The outline, which has "other, net" in the section | 110 |
| 2017 | Receivables, inventories | The page of the report of 2019: "other, net" stands outside | 90 |
| 2018 | Receivables, inventories | The page of the report of 2020 | 100 |

One figure read two ways in neighbouring years, which a growth over ten years then reads as a change.

## Decision

| # | Decision |
|---|---|
| 1 | **A year whose own report's page shows no layout is held against the page of the nearest yearly report that shows one**, a newer one before an older one as far away. A company sets its statement the same way from year to year |
| 2 | **Only the lines the other page prints are judged.** A line the figure reads is doubted where that page prints it outside the section or names it a pension or benefit plan's; a line of that page's section is asked for where the year's report states it. A line the other page does not print at all was dropped since or added, and says nothing |
| 3 | **"Right as loaded" settles such a doubt**, as it settles one from the outline: the layout is another report's, and the agent opens the year's own page. It does not settle a doubt from the year's own page (ADR 0121) |
| 4 | **The outline is gone by only where no yearly report of the company shows a layout** |
| 5 | **The heading over the whole reconciliation is one that begins with the adjustments or speaks of reconciling.** A heading that only ends with adjustments is a section's own |
| 6 | **A page without tags is read by its rows' words.** A row is the tagged statement's line where its label is, letter for letter, that line's label and no other line's. Such a page is gone by only where it knows every line the figure reads; else decision 1 holds |
| 7 | **The statement is the first table that holds the total of operating cash flow and a heading of changes.** A table of the discussion with the total alone is passed by, and where the statement sets nothing in, no later table is asked |
| 8 | **A statement without a section is asked about a line it calls a change**: a line the figure does not read whose printed name begins as a change does and names no value, tax, allowance, investment or benefit plan. "Right as loaded" settles it |
| 9 | **Borrowing against loans held for sale is left out** by the tag's words, with the loans (ADR 0085): CBRE's "Warehouse lines of credit" |
| 10 | **The rows "right as loaded" for working capital that were given before ADR 0121 are dropped**, so that each of those years is asked about again with the layout shown |

## Alternatives considered

- **Match a page's rows to the tagged lines loosely**, by most of their words. Not taken: a label on a page of 2018 differs from the tagged label by a note's number or a line break, and a loose match that is wrong would move a figure. Decision 6 takes only a match letter for letter with one line, and says nothing of the rest.
- **Ask a statement without a section about every line whose tag is not read.** Tried on all companies: most such lines are changes in a fair value or a deferred tax. Decision 8 goes by the statement's own name for the line, and only where there is no section.
- **Leave 2016 to the outline.** Rejected: the outline differs from the page at about one company in ten, and those are the companies whose other years were mended.

## Consequences

- **What each of the 3,918 company-years of working capital added is held against** (`data/poc/all-us-adr-0122/`, ten fiscal years of 406 companies):

| Held against | Company-years |
|---|---|
| The page of the report that states the year | 3,474 |
| The page of the nearest yearly report that shows a layout | 153 |
| The tagged outline: 30 companies whose statements print no heading over their changes or set nothing in | 286 |
| The agent's word, "right as loaded", given with the layout shown | 5 |

- **Two runs asked what the new checks raised** (`issue-4-s`, 21 companies for a year held against a neighbouring page; `issue-4-t`, 15 companies after decisions 6 to 10: 36 cases, 35 kept, USD 0.89, prompt 32). The one "cannot tell", Equifax, was a fault of this record's own code: it had read a note's table for the statement, which is decision 7.
- **No doubt about working capital is left asked**, and 4,941 of 5,278 gates can be worked out, as before. 411 yearly amounts moved at 56 companies against the state before ADR 0121 (`all-us-adr-0120/`), 32 of them at 11 companies by this record.
- **The 46 readings, held against the final state**: 41 agree outright, four with the reader's second reading, one differs (`docs/readings/poc-working-capital-no-layout-46.csv`). The 53 of ADR 0121 stand as they were: 51 and two.

| Company and year | Before | After | The reader |
|---|---|---|---|
| Arthur J. Gallagher 2024 | 322.4 | -40.9 | -41 |
| Altria 2016 | 145 | 270 | 270 |
| Humana 2016 | -870 | -708 | -708 |
| CBRE 2024 | 21 | -93 | -93 |
| IDEX 2021 | 14 | 18 | 18 |

- **The five that are not outright are statements without a section**, where the figure is the lines by their tags and a reader goes by the kind of line: Home Depot's "Other operating activities" under a tag for other operating capital (-786 with it, -679 without), Procter & Gamble's "Other", Chevron's long-term receivables and deferred charges, Carlyle's consolidated funds (left out by ADR 0086), and Abbott's "Income taxes" of 8,028 million in 2024, most of it a deferred tax (9,217 with it, 1,189 without). Abbott's is finding 54 of `docs/poc-agent.md`.
- **The folder `data/poc/all-us-adr-0121/` was written again** with the rows of `issue-4-s` while this record was built; `all-us-adr-0122/` is the state to read.
