# ADR 0132: A tax line that names another balance counts, and two gaps of the section check are closed

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. Decision 1 carries the author's rule of ADR 0123 from a page's name to a tag's name.
- Refines decision 2 of ADR 0123 and decision 6 of ADR 0121.

## Context

The years ADR 0127 and ADR 0130 made were read by blind readers, 59 figures at five companies. One differed for a reason of the load: Corteva's 2017, 845 million where the page gives 1,105. Following it led to four faults.

**A tag that names income taxes was left out whatever else it names.** The author's rule leaves out a line that names income taxes and nothing else (ADR 0123). A page's name was read so (decision 3), a tag's name was not (decision 2): any tag with "IncomeTax" in it was left out, and the check did not ask for a line of that kind either.

| Company and year | The line | Was | Is |
|---|---|---|---|
| Take-Two, fiscal 2026 | "Accounts payable, accrued expenses, income taxes payable and other liabilities" | 642 | 1,007 |
| Cencora, fiscal 2022 | "Income taxes payable and other liabilities" | -141 | 189 |
| AMETEK, 2017 | "Payables, accruals and income taxes" | 28 | -97 |
| Vulcan Materials, 2015 | "Accrued interest and income taxes" | 50 | 23 |
| Texas Pacific Land, 2022 | "Ad valorem and other taxes payable", under a tag for taxes other than income taxes | 1.9 | -6.4 |

**A report without a sum of operating cash flow was never asked about a line of its section.** The check asked only for a line the report's own sum adds. 33 yearly reports state no such sum; their figure is read from the standard tags of the mapping, which cannot name a company's own. Rollins' "Accrued insurance" is such a line: 2.9 million of a figure of 4.2 in 2016.

**A year one report prints in two parts was not held against the page at all.** Corteva's first yearly report prints 2017 as its predecessor's eight months and its own four. The predecessor's column alone prints "Accrued interest and income taxes" of 260 million, under a tag of its own.

**The agent saw a deep statement as flat.** Its page tool showed a line's indent with sixteen spaces at the most, 64 points. AMETEK sets the heading of its changes in at 62 points and their lines at 74, then "Pension contributions" and "Other, net" back out at 62. All of them were shown alike, and the agent took "Other, net" for a line of the section in three years.

## Decision

| # | Decision |
|---|---|
| 1 | **A tag that names income taxes together with another balance is a line of working capital**, as a page's name of that kind is. A name joins balances with "and": it names another balance where one of the stretches "and" parts it into speaks of no tax and is more than the words of a tax line. "Income taxes payable and receivable" is one balance and stays out, as does a name without "and" |
| 2 | **Taxes other than income taxes are no income taxes**: a tag that says so is counted |
| 3 | **A report that states no sum of operating cash flow is asked about every line of its section** that the figure does not read, by the page's layout as elsewhere |
| 4 | **A year one yearly report prints in parts is held against the page part by part**, each part with its own amount. A year made of quarterly reports is not |
| 5 | **The agent's page tool shows up to forty spaces of indent**, 160 points, in place of sixteen |

## Alternatives considered

- **A row in the mapping for Corteva's and Rollins' tags.** Tried and taken back: the file holds standard tags only, since a row holds for every company (ADR 0071). A row of the agent names a company's own tag.
- **Read every change line of the statement where a report states no sum.** Rejected: without the sum nothing says with which sign a company's own tag counts, and Freeport's net charge for its retirement obligations, 383 million in 2017, stands on the statement under such a tag outside the section.
- **Split a tag's name into words at its capitals.** Rejected: Corteva's is written `Increasedecreaseinaccruedinterestandincometaxes`.

## Consequences

- **58 amounts of working capital added moved at seven companies, 53 yearly and five of the newest twelve months** (`data/poc/all-us-adr-0132/` against `all-us-adr-0131/`): AMETEK 14, Vulcan Materials 14, Take-Two 12, Cencora 8, Texas Pacific Land 6, Rollins 3, Corteva 1. No gate's readiness changed: 4,942 of 5,278, and 18 doubts asked, as before.
- **Six doubts were raised and settled by the agent** (run `issue-4-af`: three cases, three kept, nine rows, USD 0.06): Corteva's 2017 is 1,105 million, Rollins' 2016 is 4.2 million and its 2017 is 40.8, Texas Pacific Land's 2022 to 2024 count its taxes other than income taxes.
- **Sixteen of the moved years were read by blind readers**, two or three at each of six companies (`docs/readings/poc-working-capital-mixed-tax-lines-16.csv`): 14 agree outright. The two others are AMETEK's 2017 and 2025, where the reader counted "Other, net" and gave the loaded amount as the second reading: the reader's copy of the page had the same sixteen spaces at the most.
- **Of the 59 figures of the joined and shell years, 56 agree outright and two by the second reading** (`docs/readings/poc-joined-and-shell-years-59.csv`). One differs: Tradeweb's 2018, -14.8 million where the reader has -11.4 with the line "Receivable from/payable to brokers and dealers and clearing organizations, net", which ADR 0086 leaves out as a broker's receivables and payables. The reader's brief did not name that kind.
- **Three rows at AMETEK count "Other, net" still**, for 2020, 2021 and 2023: 3% of the figure or less, which the check does not ask about.
- **Rollins' "Financing receivables" are counted**, under a standard tag for other receivables: about 6 million a year. Whether they are lending in the sense of ADR 0119 is not decided; no gate's verdict turns on it.
