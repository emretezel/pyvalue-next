# ADR 0126: What a reading of every year no page holds found

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. Decision 3 carries the author's rule on income taxes (ADR 0123) into a place the author was not asked about.

## Context

Working capital added is held against a page's layout by code for 3,627 of 3,918 company-years (ADR 0121, ADR 0122). The other 291, at 31 companies whose statements show no section, rest on the tagged outline or on the lines' tags. Each of them was read by a blind reader: 67 under ADR 0124 after the author's rule on taxes moved them, and the other 224 here.

Of the 224, 183 agreed outright, 27 with the reader's second reading and 15 differed. The causes:

| Cause | Example | With | Without |
|---|---|---|---|
| A company's own total of its working capital under a name the load did not know for one, so the lines beside it were added | Chevron 2017: long-term receivables and deferred charges beside "Net decrease (increase) in operating working capital" | 102 | -520 |
| A change in the value of life insurance the company owns, counted as a change in an asset | Darden 2018 | 8 | -43 |
| What a car maker lends its dealers, counted in one year of ten | Ford 2016 | -1,488 | -2,937 |
| A remainder named only "other" in a statement that has a section in the outline and a page that sets nothing in | GE Vernova 2022: "All other operating activities" | -881 | -579 |
| Income taxes inside the one line a statement prints for all its changes, which its note gives as a part | Coca-Cola 2016: accrued income taxes of 750 | 225 | 975 |
| "Right as loaded" for a year whose own page sets nothing in, against the page of another year that does | Halliburton 2017: "Other operating activities" | 1 | 626 |

## Decision

| # | Decision |
|---|---|
| 1 | **A company's own total of its working-capital changes is told by its tag or by the statement's words for it.** A tag that begins as a change does and ends "working capital", with "net", "total" or "operating" between; or a line the statement names the change in working capital or in current assets and liabilities, whatever its tag. It is the figure, and the lines beside it are not added (ADR 0108) |
| 2 | **Two more kinds are left out by the tag's words**: lending to dealers ("wholesale receivables") and the value of life insurance a company owns |
| 3 | **Income taxes inside one line are taken out.** Where the figure rests on one line that stands for every change, a company's own total or a standard tag for the whole, and the report states a standard income-tax change for the same period that its cash-flow statement does not print, that amount is taken out of the line. A tax line the statement prints stands beside the one line and is no part of it. Only where the company's page names the note's line income taxes and nothing else: the newest yearly report whose page carries the tag says so for every year, and a line no page names stays inside |
| 4 | **A remainder named only "other" is doubted wherever no page's layout holds the year**, and not only in a statement without a section (ADR 0125). So is a line the statement calls a change that the figure does not read, unless the figure is a company's own total |
| 5 | **A page that sets no line in says nothing.** The agent does not answer "right as loaded" on its strength against the page of another year, and the rows that did so are dropped |

## Alternatives considered

- **Leave income taxes inside one line.** The author's rule speaks of a line the page names income taxes, and a note's line is one. Left inside, Coca-Cola's figure would hold a tax swing that Abbott's no longer does. Not put to the author: it is the same rule in another place, and the readers asked it of four companies on their own.
- **Take out of one line every kind the meaning leaves out**: a pension contribution, lending. Not taken: only the income-tax changes have standard tags whose sign is known. General Motors' "Wholesale receivables funded by GM Financial" stays inside its one line.
- **Count Chevron's two lines beside its total.** They are changes in assets by their names. Rejected by ADR 0108: where a company prints its own total of working capital, what it keeps beside the total is what it keeps out.

- **Take the tax line out by its tag alone.** Tried: the tagged data gives a note's line the tag's standard label, and Chevron's "income and other taxes payable", which holds its excise taxes, stands under the standard tag for income taxes payable. Its figure of 2023 went from 3,185 million to 384. Decision 3 reads the page's own words for the line.
- **An own total by any name that ends "working capital".** Tried: it took a line of "other working capital" for a total at three companies.

## Consequences

- **Three small runs asked what the checks raised** (`issue-4-x`, `issue-4-y`, `issue-4-z`: seven cases kept, USD 0.13, prompts 35 and 36). The rest moved with no request. On the 406 companies 4,941 of 5,278 gates can be worked out, as before, and 46 problems are asked where 56 were (`data/poc/all-us-adr-0126/`, the rows of `issue-4-z`).

| Company and year | Before | After | The reader |
|---|---|---|---|
| Chevron 2017 | 102 | -520 | -520 |
| Ford 2016 | -1,488 | -2,937 | -2,937 |
| Halliburton 2017 | 1 | 626 | 626 |
| GE Vernova 2022 | -881 | -579 | -579 |
| Coca-Cola 2024 | 6,234 | 5,411 | 6,234, and 5,411 without the tax line |
| Devon 2019 | 82 | 60 | 60 |
| Teva 2016 | 130 | 116 | 116 |

- **The 224 readings, and Yum! Brands' 2016 read in the year's own report, held against the final state**: 191 agree outright, 27 with the reader's second reading, seven differ (`docs/readings/poc-working-capital-outline-years-225.csv`). The 67 of ADR 0123 stand at 66 and one.

| Not outright | Readings | Why |
|---|---|---|
| General Motors | 10, second reading | Its one line holds "Wholesale receivables funded by GM Financial", lending under a tag of its own, which stays inside (2024: 1,241 with it, -5,100 without) |
| Cigna | 9, second reading | "Other, net" is counted: the agent found it set in under the section's heading in the company's reports, and the reader left it out where the page sets nothing in |
| Coca-Cola | 7, second reading | The reader's first reading is the one line whole; the figure is without its income taxes (decision 3) |
| Expand Energy 2021 | 1, second reading | The year of its fresh start is printed as two periods, and the figure is the second alone (37, and -814 with both) |
| Darden | 7, differ | The figure is its "Change in current assets and liabilities"; the reader added "Change in other assets and liabilities" and "Change in deferred rent" beside it (2018: 8 and -43). Decision 1 and ADR 0108 |

- **Yum! Brands' 2016 is settled**: read in the year's own report it is 23 million, as loaded. The report of 2018 recasts the year to other first and last days, which the trial does not take for the same year.
- **PACCAR's ten years moved with decision 2**: its "wholesale receivables on new trucks" are lending to dealers (2024: -59 where it was 420). Its years are held against the page, which sets the line in the section; the meaning leaves it out by its kind.
- **What is still held by no page**: 265 company-years on the tagged outline and 21 on the agent's word, at 30 companies whose statements show no section. Every one of them has now been read by a blind reader.
- **Open, for the author** (finding 55 of `docs/poc-agent.md`): whether lines beside a company's own total count (Darden, Chevron), whether lending inside one line is taken out by the note (General Motors), and whether decision 3 stands.
