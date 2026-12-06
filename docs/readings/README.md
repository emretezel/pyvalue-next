# Readings from companies' own reports

Figures that were read in companies' own reports while the statements still came from EODHD. ADR 0038 keeps them as test cases: each is a figure a company printed, so the official sources must give the same.

Nothing reads these files yet. The comparison is built with the first source (step 5 of ADR 0038).

## `corrections.csv`

The corrections file as it stood on 2026-12-01, unchanged: 977 rows on 468 securities. Two are the file's first rows, for Huaxin Cement's interest expense of 2022, which the author approved on 2026-11-30. The other 975 come from step 3's run (ADR 0037 in the repository's history): a reader agent read each one in the company's report, and code accepted it only when its checks held: an anchor figure of the same statement and year within 1% of the stored one, a value inside ten times total assets or revenue, and within a factor of 50 of the neighbouring years. A second, blind reader then audited 33 rows of 18 companies and found no error. `docs/statements.md` describes the run under "Step 3's run".

| Column | Meaning |
|---|---|
| `isin` | The security the row is about |
| `statement` | `income_statement`, `cash_flow_statement` or `balance_sheet` |
| `period_end` | The last day of the period |
| `months` | 12 for a fiscal year, 3, 6 or 9 for an interim row, empty for a balance sheet |
| `action` | What the row did to EODHD's figure: `set`, `empty` or `keep` |
| `figure` | The figure, under pyvalue's name (ADR 0029). Empty for `keep` |
| `value` | For `set`: the figure as the report prints it, in whole units of the period's currency |
| `replaces` | The value EODHD gave, empty where it gave none |
| `company` | The company's name |
| `decided_on`, `decided_by` | The day, and who read the figure: `agent` on every row |
| `evidence` | The report, its page and the line it prints |

How many rows there are of each action, and what each is worth as a test case:

| Action | Rows | As a test case |
|---|---|---|
| `set` | 314 | The report's figure. A source that covers the company and the period must give `value`. On 14 rows EODHD gave nothing |
| `empty` | 337 | EODHD's figure was wrong and the report gave no figure to put in its place. A source must not give `replaces` |
| `keep` | 326 | A fiscal year's row that EODHD's data could not prove and the report confirmed. Its figures are not in the file |

Most of these companies are outside the universe of ADR 0039, which is far smaller than the one the rows were read for. Only the rows of companies that are still in it can be compared.

## The 365 blind readings

The readings of ADR 0033's first step are in `docs/statements.md`, under "The big patterns, sampled against the companies' reports" and "The rule candidates, read again". They are verdicts in words, one per company, year and figure, not figures in a file.
