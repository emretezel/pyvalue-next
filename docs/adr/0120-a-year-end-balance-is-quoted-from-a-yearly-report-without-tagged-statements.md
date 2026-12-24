# ADR 0120: A year-end balance is quoted from a yearly report without tagged statements

- Status: Accepted. The author chose it on 2026-12-24, asked whether the agent should be able to quote a year-end balance from such a report's pages: "Build it".
- Date: 2026-12-24
- Extends [ADR 0070](0070-the-agent-reads-the-pages-and-decides-the-amount.md), which takes a number from a page where the tagged data of that report gives none, and [ADR 0097](0097-a-balance-is-read-beside-the-balance-sheet-too.md).
- Answers finding 50 of `docs/poc-agent.md`.

## Context

A company's first yearly report after it goes public need not carry tagged statements. The download saves its pages (ADR 0046), and the trial left it out: it read reports with tagged statements only. Six yearly reports of the 406 US companies are such: Airbnb's of 2020, Block's of 2015, GE HealthCare's of 2022, HP's of 2017, Revolution Medicines' of 2019 and Samsara's of 2022.

That report prints the balance sheet of the company's oldest year, which the next report no longer shows. Samsara's cash at the end of fiscal 2021 stands nowhere else, and its return on added capital was open for it.

## Decision

| # | Decision |
|---|---|
| 1 | **A saved yearly report without tagged statements is one of the company's reports**, with no amount, no period and no line. A quarterly or an amended report without tags is still left out |
| 2 | **The agent may quote a balance from its pages for the last day of a fiscal year**, which the company's tagged yearly reports tell: the last day of a year they show, or the day before it began |
| 3 | **Code takes it only where no tagged report gives the figure for that day**, and each number stands in the line quoted, as for every page amount. It stands like a balance beside a balance sheet (ADR 0097) |
| 4 | **Nothing else is read from such a report**: no flow, no other day |

## Why

- **The figure is printed, in a filing the company made**, and the trial already holds the page.
- **A balance on a year's last day is the one thing only that report has.** Its flows are printed again in the two reports after it.
- **The tagged data wins wherever it has the figure.**

## What it costs

- **The report is in the list of the company's reports**, so every piece of code that goes through them meets a report that states nothing. The load, the check of the reports' basis and the agent's list say what they do with it.
- **The year the report is for is not known to code**: the page says it, and the agent names the day.

## Consequences

The run `issue-4-l` asked the open cases of Samsara and GE HealthCare again; the other four companies with such a report had no case open. Samsara's cash, current liabilities and total assets at the end of fiscal 2021 are read from its first yearly report (cash 399.9 million), and its return on added capital can be worked out. GE HealthCare's debt at the end of 2021 is 37 million, from the statement of financial position its first yearly report prints. On the 406 companies 4,941 of 5,278 gates can be worked out (`data/poc/all-us-adr-0120/`), one more than before.
