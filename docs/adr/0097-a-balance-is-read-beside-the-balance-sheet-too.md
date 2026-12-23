# ADR 0097: A balance is read beside the balance sheet too

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Widens which days a report states a balance for, in the plain load of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md), and which days an amount read from a page may be for ([ADR 0070](0070-the-agent-decides-a-figures-amount-from-a-tag-a-part-or-a-page.md)). Settles finding 12 of `docs/poc-agent.md` for the balances the reports print.
- One of seven records, ADR 0095 to ADR 0101, for the 72 gates that were open at 25 US companies that are not young.

## Context

A yearly report shows three years of income and cash flows and two balance sheets. A company's first yearly report is the only one that has its oldest year, so no balance sheet anywhere shows that year's last day. The gates that read ten years then lack cash, debt or equity for the first of them: 15 gates at Bloom Energy, Evergy and Fox, and 63 at 34 young companies.

The reports print those balances all the same, beside the balance sheet. Read in the pages and the tagged data:

| Where | What it gives | Tagged |
|---|---|---|
| The statement of equity | The equity on the day each year began | Yes |
| The cash-flow statement | The cash at the beginning and end of each year, often together with restricted cash | Yes |
| The selected financial data, a table of five years | Cash, total assets, debt, equity | Seldom |

The load read a balance only on the days a balance sheet has a column for, and the agent could quote a page only for such a day. It found the amounts in all three companies and was refused each time. The author's goal says:

> "if data is in a later report, implement tools that agent can use to handle this cases."

## Decision

| # | Decision |
|---|---|
| 1 | **A report states balances for the days beside its balance sheet**: the days that open or close a period its income or cash-flow statement shows, and that its balance sheet has no column for |
| 2 | **For such a day the plain mapping reads the lines the report's balance sheet shows, and nothing else.** Equity, which a statement of equity opens with, is such a line. A total of cash with restricted cash is not, at most companies |
| 3 | **Such an amount fills a day the figure has no amount for, stated or worked out, and never replaces one.** What a balance sheet prints stands |
| 4 | **A row of the agent reads any tag on such a day**, as it reads any tag anywhere: it may decide that cash with restricted cash serves, or take the restricted part away |
| 5 | **An amount read from a page may be for such a day**: the selected data's line, or a balance of the statement of equity that the page gives no tag |
| 6 | **A dash is quoted as nothing.** A table prints a dash where an amount is none. Quoted as the cell prints it, it is zero. It has to be a cell by itself: a hyphen in a label is no amount |
| 7 | **The prompt says where the oldest year's balances are printed**, under "A balance of the oldest year" |

On a small example, a first yearly report with the years 2016 to 2018:

| Day | The balance sheet | The statement of equity | Read |
|---|---|---|---|
| 31 December 2018 | equity 110 | 110 | 110, from the balance sheet |
| 31 December 2017 | equity 100 | 100 | 100, from the balance sheet |
| 31 December 2016 | no column | opens 2017 with 90 | **90**, from beside it |

## Why

- **The amount is the company's own, for that day, in the report.** Nothing is assumed.
- **The balance sheet's lines only, because a note's amount for such a day is too often a part.** Bloom Energy's cash-flow statement gives 217.9 million of cash with restricted cash at the end of 2016; its selected data gives 156.6 of cash. The agent chose the second, from the page.
- **Never in a balance sheet's place.** A statement of equity opens a year with the balance a new accounting rule adjusted. Fortinet's opens 2019 with 1,025.5 million where the balance sheet of 2018 printed 1,010.2. The first form of the rule let the later amount in where the figure was only worked out, and moved 30 amounts at ten companies; the comparison of every amount found it.
- **A dash is the company's statement.** Fox prints "Borrowings" of 6,751 for 2019 and a dash for each year before: it had no debt before January 2019. "Not printed" would be untrue, and a number could not be quoted.

## What it costs

A total of debt is worked out from short-term and long-term debt where at least one is there (ADR 0049). On a day beside the balance sheet a note can give one of the two. On the 407 companies that happens twice, at Clorox and TJX for 2014, a year no gate reads.

## Consequences

- **1,227 balances are new on the 407 US companies**, at 396 of them; 97 are in the ten years the screen reads, at 36 companies. None that was there moved.
- **41 gates of young companies can be worked out with no request**, and the 15 of Bloom Energy, Evergy and Fox after the agent's answers: Evergy's equity and Fox's equity and cash by this rule, the rest from pages.
- **Not mended**: a debt total the agent had answered "not printed" for a year no balance sheet shows counts as zero (ADR 0079), at Bloom Energy and Evergy for 2016. The answer was kept before this rule, and nothing asks again. No gate's verdict turns on it at either company; it is listed for the author in `docs/poc-agent.md`.
- **Tests**: `tests/regression/test_poc_open_gates_of_the_us_companies.py`, `tests/unit/poc/test_poc_accept.py`, `tests/unit/poc/test_poc_page_amounts.py`.
