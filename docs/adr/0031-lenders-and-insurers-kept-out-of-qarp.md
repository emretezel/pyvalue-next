# ADR 0031: Banks, insurers and other lenders are kept out of the QARP screen

- Status: Superseded by ADR 0039, which keeps these companies out of the universe, each by a row of `excluded.csv`, so the column below is never built. The list of businesses and the reasons below stand.
- Date: 2026-11-27

## Decision

The QARP screen does not consider a company whose business is lending or insurance. Which companies those are is read from the GICS sub-industry the provider gives for the company, and stored on `company`. The decision was the author's, on 2026-11-27.

| GICS sub-industry | Companies on 2026-11-27 | QARP |
|---|---|---|
| Regional Banks | 372 | Out |
| Diversified Banks | 102 | Out |
| Property & Casualty Insurance | 75 | Out |
| Life & Health Insurance | 44 | Out |
| Multi-line Insurance | 29 | Out |
| Reinsurance | 9 | Out |
| Consumer Finance | 52 | Out |
| Commercial & Residential Mortgage Finance | 15 | Out |
| Thrifts & Mortgage Finance (its name before the GICS change of 2023) | 4 | Out |
| Specialized Finance | 5 | Out |
| Asset Management & Custody Banks | 104 | In |
| Investment Banking & Brokerage | 94 | In |
| Financial Exchanges & Data | 30 | In |
| Transaction & Payment Processing Services | 21 | In |
| Insurance Brokers | 16 | In |
| Diversified Financial Services | 15 | In |
| Multi-Sector Holdings | 9 | In |
| Diversified Capital Markets | 8 | In |
| Every sub-industry outside the GICS sector Financials | 7,042 | In |

So 707 of the 8,210 companies with a listing are out, and 297 companies of the GICS sector Financials stay in, among them Visa, Mastercard, PayPal, Moody's, S&P Global, MSCI, CME, ICE, the London Stock Exchange Group, Deutsche Börse, Aon, BlackRock, Schwab and Berkshire Hathaway.

### What it means

| Topic | Decision |
|---|---|
| What is kept out | The company, from the QARP screen only. Its universe row, its listings and its stored statements stay. A later screen for banks or insurers can use them |
| Where the rule lives | With the screen: the list of sub-industries above is a rule of QARP, not a fact about the company |
| Where the classification lives | A column `gics_sub_industry` on `company`: optional text, the sub-industry's name as the provider gives it. Only the sub-industry is stored; its industry, group and sector follow from it |
| Who writes it | The statements load (ADR 0029), from the payload it reads for the company. It sets the value of every company on every run, and clears it where the payload gives none, so a refreshed payload never leaves an old value behind |
| When it is built | With the QARP screen. Until then nothing reads it |
| An old and a new name | The rule names both spellings GICS has used, as in the table |

## Why

- **The QARP metrics assume an operating business.** For a bank or an insurer they compute but mean nothing: borrowing and float are the raw material, not financing, so net debt to EBITDA, interest cover and return on invested capital measure nothing; a bank's "cost of revenue" is the interest it pays, so its gross margin is not pricing power; and operating cash flow moves with deposits and loans.
- **Missing data does not keep them out.** The legacy project relied on banks lacking current assets and liabilities, and it leaked: Citigroup had current assets filled in by the provider. On 2026-11-27, 417 of the 474 banks had current assets and liabilities in their latest stored balance sheet, and 424 had a cost of revenue or a gross profit. Their metrics would compute.
- **The sector is too broad.** The GICS sector Financials holds 1,004 companies, among them the payment networks, exchanges, data providers and insurance brokers: capital-light businesses for which QARP works.
- **Their figures are less reliable.** Of the 20 fiscal years checked against annual reports on 2026-11-27, 3 of the 6 with a difference were an insurer, a financial guarantor or an insurer's revenue (`docs/statements.md`).
- **A column on `company`, not a table of its own.** The author asked why the classification should not be a field of the existing table. It depends on the company and nothing else. It is a public standard, not a provider's own code, like the legal-entity identifier the table already holds, so the rule of ADR 0002 that a provider's values live in tables of their own does not apply. A column needs no table, no repository and no join.

## Evidence

Measured on 2026-11-27 on the 8,309 saved payloads and the stored statements. No request was made.

| Fact | Measurement |
|---|---|
| Companies with a GICS sector | 8,046 of 8,210. 164 have none |
| Companies without one that the provider's own sector field calls financial | 10: four regional banks, one diversified bank, one insurer and four asset managers by the provider's own industry field |
| Classifications seen to be wrong | Investor AB is classed as environmental and facilities services, Adyen as Industrials, and Octave Specialty Group, the former Ambac, a financial guarantor, as an insurance broker |

## Consequences

- **707 companies, about one in twelve, never reach the QARP gates.**
- **A wrong classification lets a company in or keeps it out.** It is found only when a passer is checked against its filings, or by chance. Octave stays in as an "insurance broker".
- **`company` gets a value from a second source.** The universe load writes its rows from the fund filings; the statements load sets this one column from the provider's payloads, and refreshes it on every run. ADR 0001 gets a status note when the column is added.
- **The 164 companies without a classification stay in** until a rule for them is decided.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep the whole GICS sector Financials out | It would remove Visa, Mastercard, Moody's, S&P Global and the exchanges, classic QARP names |
| Keep out what lacks current assets or a gross margin | Measured: the provider fills both for most banks |
| A table of its own for the classification | One more table, repository and join for one value that depends on the company alone |
| The provider's own sector and industry fields | They put Visa and American Express in one industry, "Credit Services". GICS separates payment processing from consumer finance |
| A committed list of excluded companies | 707 rows to keep up with every change of the universe |

## Not decided here

- **The 164 companies without a GICS classification,** among them six banks and insurers by the provider's own industry field: whether that field is read for them.
- **Corrections** of a wrong classification, such as Octave's: whether a committed file is kept for them.
- **The rest of the QARP screen:** its metrics, gates and ranking.
