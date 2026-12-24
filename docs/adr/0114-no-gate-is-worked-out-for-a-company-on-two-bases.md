# ADR 0114: No gate is worked out for a company on two bases

- Status: Accepted. The author chose it on 2026-12-24, asked how Honeywell, S&P Global and International Flavors & Fragrances should be read until their next yearly report: "Leave them out".
- Date: 2026-12-24
- Replaces the consequence of [ADR 0112](0112-a-company-is-read-up-to-its-newest-report-on-the-yearly-reports-basis.md), which Claude had decided without the author: that such a company's gates are worked out on its figures as it was. How its figures are made stands.
- Answers finding 45 of `docs/poc-agent.md`.

## Context

After a spin-off or a sale, a company's quarterly reports print last year without the business that left, and its newest yearly report prints the year with it. The author was put three ways to read such a company until its next yearly report, on what the filings hold:

| Way | What it gives |
|---|---|
| As it was before the business left (ADR 0112) | Every gate, on figures up to three quarters old, of a company about twice the size of the one left at Honeywell |
| Left out | No gate. Nothing wrong can pass |
| The company that is left, from the 8-K exhibit each filed | Revenue, margins and interest. No cash-flow statement of last year is filed on that basis, so leverage, cash conversion and the price could not be read |

## Decision

| # | Decision |
|---|---|
| 1 | **No gate of such a company is worked out until its next yearly report.** Each gate says why |
| 2 | **Its figures are still made as ADR 0112 says**, from its reports up to the newest one on the yearly report's basis, so that no file of the trial holds twelve months on two bases |
| 3 | **`pyvalue poc check` names each company left out so** |

## Why

- **A screen is for a company one can buy.** The figures of the company as it was pass or fail a company that no longer exists, and they would be held against the price of the smaller one.
- **False passes first.** The author's rule of 2026-12-21.
- **It ends by itself**, with the yearly report that prints the year on the new basis.

## What it costs

39 gates of three companies that are not young are open on 2026-12-24, where every gate of such companies could be worked out before. A company stays out for up to a year after the event.

## Consequences

Of the 5,278 gates of the 406 US companies, 4,913 can be worked out (`data/poc/all-us-adr-0116/`). It was 4,965 of 5,291: 39 gates are those of the three companies, and 13 were Liberty Media's ([ADR 0116](0116-liberty-medias-tracking-share-is-left-out-of-the-trial.md)).
