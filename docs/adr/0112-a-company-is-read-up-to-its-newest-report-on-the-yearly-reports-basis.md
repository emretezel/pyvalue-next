# ADR 0112: A company is read up to its newest report on the yearly report's basis

- Status: Accepted. Decided by Claude on 2026-12-24, under the goal the author set on 2026-12-23 and without a question to the author; the author has not read this record.
- Date: 2026-12-24
- Its consequence for the gates is replaced by [ADR 0114](0114-no-gate-is-worked-out-for-a-company-on-two-bases.md), the author's choice of the same day: no gate of such a company is worked out. How its figures are made stands.
- Narrows [ADR 0050](0050-in-period-figures-and-the-newer-report-wins.md) for one case: a quarterly report that prints the company without a business its newest yearly report still holds is not read until a yearly report is on its basis.
- Answers finding 45 of `docs/poc-agent.md` without the author.

## Context

A company that spins off or sells a business states its figures again without it. The quarterly reports after the event print last year's quarters for the businesses it keeps. Its newest yearly report still prints the year for the whole company, and no filed report gives that year on the new basis before the next yearly report does.

The load made twelve months from both:

| Honeywell, revenue in millions | Amount | Basis |
|---|---|---|
| The year 2025, yearly report | 37,442 | With the aerospace business |
| Plus nine months of 2026, report of September | about 15,000 | Without it |
| Less nine months of 2025, the same report | 14,703 | Without it |
| Twelve months as loaded | 37,743 | The old company's year plus the new company's growth |

The businesses Honeywell kept make about half of that. Beside it stood September's balance sheet, without the business that left: debt of 16,593 where it was 33,988 in June. Net debt was 0.8 times operating profit plus depreciation, and operating profit 31% of debt and equity. Both are flattered, and it is the direction that lets a company through wrongly.

Whether the year exists on the new basis anywhere was looked up, in the 8-K filings of 2026 that the SEC's index lists for these companies. None carries tagged statements of the year without the business. Three carry an untagged exhibit with it, for the income statement alone:

| Company | Exhibit | 2025 as reported | 2025 without the business |
|---|---|---|---|
| Honeywell | 8-K of 2026-06-29, exhibits 99.2 and 99.3: pro forma statement of operations, and sales by quarter | Net sales 37,442 | 19,945; the fourth quarter 5,242 |
| S&P Global | 8-K of 2026-10-23: pro forma statement of income | Revenue 15,336 | 13,589 |
| International Flavors & Fragrances | 8-K of 2026-08-04: recast segment information by quarter | | Net sales 7,630 |

No filing prints a cash-flow statement of 2025 on the new basis: Honeywell's earnings releases of July and October give capital expenditure for the months to date only. So twelve months of the company that is left can be made for revenue, costs, interest, tax and net income, by a source the trial does not read, and not for capital expenditure, depreciation or operating cash flow before the next yearly report. (The first text of this record, of the same day, said that no filing holds the year; it had looked for tagged statements only.)

## Decision

| # | Decision |
|---|---|
| 1 | **A company is read up to its newest report that is on the basis of its newest yearly report.** The quarterly reports from the first one on another basis onwards are left out: of the load, of the check and of what the agent is shown |
| 2 | **The basis is told by revenue.** A quarterly report is held against the one before it: its year to date of last year, less its quarter of last year, is the earlier report's year to date of last year, within 5%. The first quarterly report after the yearly one prints no stretch in common with it, so it is held against what the yearly report did: it restates last year's quarter to the same share of what was first stated as the yearly report restated the year before, within 5%, or it gives what the reports up to the yearly one already give |
| 3 | **A report that cannot be held against the others is taken to be on their basis** |
| 4 | **`pyvalue poc check` names each company read so**, with the first report left out |

## Why

- **Every figure is then one that reports print on one basis.** Honeywell is read to June 2026: revenue of 38,057 million, the year plus six months of 2026 less six months of 2025, all with the aerospace business, beside a balance sheet that still holds it. A blind reader made the same twelve figures from the pages.
- **The other choices are worse.** The mixed twelve months are no company's figure. The fiscal year alone throws away quarters that are on its basis. Twelve months of the company that is left can be made for the income statement only, from an 8-K exhibit: of the five gates that read the newest period, gross margin and debt service could be read so, and leverage, cash conversion and the price could not. A company read half on one basis and half on the other is worse than one read whole as it was.
- **It ends by itself.** The next yearly report is on the new basis, and from then on every report is read again.
- **Revenue is the one line every business that leaves takes a part of**, and both stretches a quarterly report is held against are printed in it or in the report before it.

## What it costs

- **The company's figures are up to three quarters older than its neighbours'**, and they are of the company as it was. The screen reads a company that no longer exists in that form; the user sees which in the command's output.
- **A business that leaves without revenue is not seen**, and a first quarterly report whose share differs from the yearly report's by a change in the mix of the business that left may be left out wrongly. Then the company is read to its yearly report, which is older and not wrong.
- **An acquisition does not restate last year**, so it is not seen, and it need not be: the twelve months then grow by a quarter of the bought business at a time.

## Consequences

On the 407 US companies three are read so: Honeywell and S&P Global to June 2026, International Flavors & Fragrances to March 2026. Nine more restate last year by more than 5% in a report of 2026 and are on the yearly report's basis: AppLovin, BlackRock, DuPont, Fortive, Global Payments, International Paper, Kimberly-Clark, Martin Marietta and Occidental restated in or before their yearly report.

| | Twelve months to September 2026, as loaded before | As read now |
|---|---|---|
| Honeywell, net debt over operating profit plus depreciation | 0.8 | 1.9, to June |
| Honeywell, operating profit over debt and equity | 31% | 22% |
| S&P Global, the same two | 1.2 and 23% | 1.3 and 15%, to June |
| International Flavors & Fragrances, operating profit | -322 | 794, to March |
