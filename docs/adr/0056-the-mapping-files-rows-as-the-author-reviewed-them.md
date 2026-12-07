# ADR 0056: The mapping file's rows, as the author reviewed them

- Status: Accepted. Built on 2026-12-07 with the mapping file's first rows (part 3 of step 5, step 4 of its plan).
- Date: 2026-12-07
- Adds to ADR 0049: a seventh rule of the second pass, the group's total equity.
- Adds to ADR 0055: a column of the mapping file, `shown` (rule 20), and refines rule 16: a part that another part's sum takes away is still added.
- Goes with: ADR 0048 to ADR 0055.

## Context

Part 3's plan (ADR 0055) left the mapping file's rows to a review by the author, figure by figure, with every row that needs a choice put on a small example. The 231 rows of the draft in [`docs/sec-tags.md`](../sec-tags.md) were reshaped to the 43 figures of ADR 0048, and the load was run on a scratch copy of the database: 7,151 reports in three minutes. The rows that gave a figure another meaning, or that the run showed to be wrong, were put to the author one at a time on 2026-12-07. Unless said otherwise, a count is of the yearly reports in the census of `docs/sec-tags.md`, and an amount is in millions of the report's currency.

## Decision

### The author's answers

| # | Question | The author's answer | What showed it |
|---|---|---|---|
| 1 | Amazon prints one equity line, and no line tags the group's total equity, which total liabilities is worked out from | **A seventh rule**: the group's total equity is the parent's equity plus minority interest, none where absent. It runs before total liabilities, which reads it | Amazon 2025: 411,065, so total liabilities are 818,042 − 411,065 = 406,977. Right in all 2,084 reports without a group total; a mapping row reading the parent's line as the group's would have been wrong in 23 |
| 2 | Interest income where a report prints it only inside a wider line (972 reports: net investment income 351, interest and dividend income 292, interest and other income 194, investment income outside operations 166) | **Strict**: interest income only from a line that is interest income alone. The four wider tags are no rows | Microsoft's "interest and dividends income" of fiscal 2024, 3,157, holds dividends and gains |
| 3 | Depreciation alone as depreciation and amortisation | **Depreciation is a part**: a printed total comes first; then depreciation and amortisation of intangibles added, where the statement shows both; depreciation alone only where the statement shows no amortisation line | AbbVie 2025: 762 + 7,377 = 8,139, not 762 |
| 4 | Net interest expense from "interest paid" (two US and two IFRS tags, 3,520 reports) | **Out**: the cash paid in the year is not the expense less the income | Exxon Mobil 2025: interest expense 603, interest paid 218 |
| 5 | Cash from "cash, cash equivalents and restricted cash" (273 reports) | **Only where the balance sheet shows the line** | 184 reports of 40 companies print their cash under it on the balance sheet (Procter & Gamble, Gilead, Starbucks); 89 of 17 have it only on the cash-flow statement: Chevron 7,285 against 6,293, Mondelez 2,195 against 2,125, Intercontinental Exchange 150,343 with its members' margin deposits |
| 6 | "Net income for common shareholders", after preferred dividends | **Out of the group's net income** (93 reports; the second pass copies the parent's share there). **Kept for the parent's share** (463 reports of 80 companies, 269 of them with minority shareholders, whom a copy of the group's figure would count). Where the preferred shares are the company's own, the preferred dividends are added back, one row per company: Broadcom, Occidental, PG&E, Fortis, Emera, Edison International, Fortive, NiSource, ONEOK, FTAI and Sempra. Where they are a subsidiary's (Southern, WEC, Ameren, Freeport), the line is the parent's share as it is | Occidental 2022: 1,612 + 679; Broadcom 2021: 6,437 + 299 = 6,736, its net income. Southern and Broadcom use one tag for both kinds, so nothing but a company's row tells them apart |
| 7 | Pretax income from "income including the portion attributable to noncontrolling interest" (16 reports) | **Kept** | All 14 companies that use the tag label it income before income taxes. Phillips 66 2025: 5,420 = 4,528 + 892 |
| 8 | Long-term marketable securities from general "long-term investments" | **Out**, as the author's choice 2 of 2026-12-07 in [`docs/metric-inputs.md`](../metric-inputs.md) already said: only tags that say marketable or debt securities | `LongTermInvestments` (778 reports) and two IFRS tags (127 and 171) |
| 9 | The US `LongTermDebt`, which is long-term debt with its current part in a note and the company's long-term line on a balance sheet | **Long-term debt, only where the balance sheet shows it**; never total debt | On the balance sheet in 194 of the 2,511 reports that state it. As total debt in the trial it matched short-term plus long-term debt on 959 of 2,168 days: it leaves out commercial paper |
| 10 | Debt totals: IFRS `Borrowings`, US `DebtAndCapitalLeaseObligations` and `DebtLongtermAndShorttermCombinedAmount` | **Total debt, only where the balance sheet shows it**, a company printing its debt as one total (ADR 0048); elsewhere total debt is short-term plus long-term debt | On the balance sheet in 18, 26 and 9 reports. A note's total agreed with short plus long on 72%, 60% and 61% of the days, and the rest include leases or leave lines out |
| 11 | IFRS basic average share count as the diluted average (63 reports, 12 companies) | **Out** | Toyota's earnings per share: 803.23 basic, 794.67 diluted. A step of one per cent between years would read as dilution |
| 12 | IFRS "number of shares issued" as shares outstanding (92 reports, 18 companies) | **Out** | It counts treasury shares (SAP: 1,229 issued, 35 to 49 held by SAP), and Spotify gives under it the shares issued in a year (1.1 of about 205) |
| 13 | US "depreciation, amortization and accretion" (198 reports, 26 companies) | **Kept, with a note** that it can include accretion | Most label it plain depreciation and amortisation (Walmart, Charter, GE); Constellation Energy's includes 647 of 2,601 of decommissioning accretion |
| 14 | IFRS "depreciation, amortisation and impairment" (85 reports, 14 companies) | **Kept, with a note** that it includes write-downs | AstraZeneca, Novo Nordisk, Diageo, TotalEnergies and ten others print depreciation in no other form. Without the row they would have no EBITDA or owner earnings |
| 15 | Amounts a company typed with the wrong sign | **A sign row** (ADR 0049) where the line plainly is the figure: Disney, Constellation Brands and TFI International (interest), Philips and Fresenius Medical Care (capital expenditure, intangibles, dividends, buybacks), Equinor (dividends, buybacks), Corteva and American Electric Power (dividends), GE and Consolidated Edison (buybacks), Enlight and FTAI (intangibles), RELX (lease liabilities). **None** for a net line that can be negative (ConocoPhillips' and Caterpillar's shares issued net of tax withheld), a true negative (Rogers' overdraft, Cheniere's cost recoveries) or a line of another meaning (Shell's buybacks under the tag for shares issued); those stay out and reported | Disney's interest expense of fiscal 2026, the year to 3 October 2026, typed −1,906; GE's buybacks of 2016, typed −22,581 |

### What the load gains

| # | Change | Example |
|---|---|---|
| A | **A column `shown`** in the mapping file, after `sign`: empty, or `on_statement`, where a row counts only for a line its figure's own statement shows: the balance sheet for a balance. A share count has no statement and takes no such row. Answers 5, 9 and 10 | Chevron's cash including restricted cash, 7,285, is on its cash-flow statement only, so the row gives no cash; Procter & Gamble's is its balance sheet's cash line |
| B | **Rule 16 refined.** Of the parts a group finds, one that another part's sum adds in is dropped, as before: it is counted inside that part. One that another part's sum takes away is kept: adding it back is what the group is for. Answer 6 | Income for common shareholders 115 is net income 120 less preferred dividends 5; the group of the two gives 115 + 5 = 120 |
| C | **The seventh rule of ADR 0049**, answer 1 | |
| D | **A pattern for cash** among the own-tag patterns, so that a company whose cash is under its own tag is reported as `own_tag_only` once the row of answer 5 gives it no cash | Chevron's `CashAndCashEquivalentsExcludingTimeDeposits` |

## Consequences

- `src/pyvalue/statements/decisions/mapping.csv` holds its first rows: the standard rows of the reshaped draft with these answers, the eleven add-back groups and the sign rows. Each row names its evidence: the census count for a standard row, the filing and the amount for a company's row.
- Some figures become absent where they were wrong: net interest expense for reports that print only interest paid, cash for the 17 companies whose only such line is on the cash-flow statement, the diluted average and shares outstanding in some IFRS reports. The other share counts stay.
- One known imprecision is accepted. PG&E's preferred-dividend line holds its utility's dividends of 14 a year, before 2025 alone and since then beside its own, so its parent's share is 14 too high. Edison International's row adds back only the line of its own preferred shares, issued in 2021; the line of its utility's preferred dividends, which it printed before, is a subsidiary's and is not added.
- Rows for companies' own tags, and further sign rows, wait for the first full run's findings, each on the author's word (ADR 0055).
