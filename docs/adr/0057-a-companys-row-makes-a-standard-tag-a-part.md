# ADR 0057: A company's row makes a standard tag a part of a figure

- Status: Accepted. Built on 2026-12-08, in the commit that adds this record.
- Date: 2026-12-08
- Adds to ADR 0055, rule 15: a stated total comes before a sum of parts, unless the company's own row says the tag is a part.
- Adds to ADR 0056, answer 6: three rows for Edison International, and two more known imprecisions beside PG&E's.
- Goes with: ADR 0049, ADR 0053.

## Context

The first full run of `pyvalue statements load`, on 2026-12-08, read 20,001 reports. Its figures were checked against the amounts already known, and the parent's share of the eleven companies of answer 6 was checked year by year. One company was wrong: Edison International, from 2023 on.

Answer 6 wants the parent's share before the dividends on the company's own preferred shares. Edison's 2024, in millions of dollars:

| | Amount |
|---|---|
| Net income of the group | 1,546 |
| less the preferred dividends of its utility, a subsidiary | −175 |
| **The parent's share, as answer 6 wants it** | **1,371** |
| less the dividends on Edison's own preferred shares | −87 |
| Income for common shareholders | 1,284 |

Edison has tagged that last line in four ways:

| Reports | Tags | What the load made of them |
|---|---|---|
| Quarterly reports of 2016 to 2021, yearly reports for 2019 and 2020 | `us-gaap:NetIncomeLoss`. Edison had no preferred shares of its own before March 2021 | The parent's share, as stated |
| Yearly reports for 2015 to 2018 and for 2021 | `us-gaap:NetIncomeLossAvailableToCommonStockholdersBasic` alone | The parent's share, by the standard row for that tag |
| Reports from May 2022 to February 2025 | That tag, with `us-gaap:PreferredStockDividendsIncomeStatementImpact` for its own dividends. Four quarterly reports also put the group's net income under `us-gaap:NetIncomeLoss` | 1,284 + 87 = 1,371, by Edison's row of ADR 0056 |
| Reports since 29 April 2025 | `us-gaap:NetIncomeLoss` again, with a tag of its own for its own dividends, `eix:PreferredStockDividendsIncomeStatementImpactAttributableToParent` | **1,284**: the standard row reads `us-gaap:NetIncomeLoss` as the parent's share, and a tag that states a figure comes before any sum of parts (ADR 0055, rule 15) |

The yearly report for 2025 (filing 0000827052-26-000012) states 2023 and 2024 again in the newest way, and the newer report wins. So the parent's share was 87 too low for 2023 and for 2024, 98 too low for 2025 and 13 too low for the first nine months of 2026. 2023 and 2024 had also each become one row of twelve months, because the newest report no longer agreed with the quarterly reports.

Two older reports have the same cause, with standard tags only:

| Company | Period | Stored | Right |
|---|---|---|---|
| Emera | 2016, as its report for 2017 states it | 227 | 255: its preferred dividends were 28 |
| Occidental | First quarter of 2020 | −2,232 | −2,013: preferred dividends 219 |
| Occidental | Second quarter of 2020 | −8,353 | −8,131: preferred dividends 222 |
| Occidental | Second half of 2020, made by subtraction | −4,246 | −4,687. The year, −14,831, is right |

The author was asked on 2026-12-08, on Edison's 2024, whether to fix Edison and accept the other two, or to accept all three. The author chose to fix Edison.

## Decision

### The rule

**Where a company's own row makes a tag a part of a figure, the standard row by which that tag states the figure does not apply to that company.**

A row's kind says what a tag means: `states`, the tag is the figure; `part`, it is a part of it. A company's row is the more exact knowledge of the two. On a small example:

| | Amount |
|---|---|
| The standard tag, as this company uses it: income for common shareholders | 90 |
| The company's own line of preferred dividends | 10 |
| The parent's share, stored | 100 |

Without the company's rows the load stores 90. With a group of the two, the standard row steps aside for this company, and the load stores 90 + 10.

The rule goes no further than that:

- It is about the two kinds only. A company's part row leaves a standard *part* row for the same tag in place: a part may stand in two groups, and ten companies' add-back groups of ADR 0056 fall back on the standard row for income for common shareholders alone.
- A company's sign row stands in the standard row's place, as before (ADR 0056).
- It is applied where the rows of one company are put together (`company_mapping`), so the load's first pass is unchanged.

No row of the file met the rule before Edison's.

### Edison International's rows

Three rows are added for `net_income_to_parent`, company `SEC:0000827052`, kind `part`:

| Tag | Order | At least | Evidence |
|---|---|---|---|
| `us-gaap:NetIncomeLoss` | 1 | 2 | Filing 0000827052-26-000012, the year 2025: income for common 4,459 + its own preferred dividends 98 = 4,557; the group's net income is 4,701, the utility's preferred dividends 144 |
| `eix:PreferredStockDividendsIncomeStatementImpactAttributableToParent` | 1 | 2 | The same |
| `us-gaap:NetIncomeLoss` | 4 | 1 | Filing 0000827052-21-000019, the year 2020: 739, before Edison had preferred shares of its own |

With its two rows of ADR 0056 and the standard row, Edison's parent's share is read in this order:

| Order | Read | For the reports |
|---|---|---|
| 1 | `NetIncomeLoss` + its own tag for its own preferred dividends | Since 29 April 2025 |
| 2 | Income for common + the standard preferred-dividend tag | May 2022 to February 2025 |
| 3 | Income for common alone (the standard row) | Yearly reports for 2015 to 2018 and for 2021 |
| 4 | `NetIncomeLoss` alone | The others, up to 2021 |

Orders 3 and 4 could stand either way: on Edison's 45 reports both give the same rows.

### What is accepted as it is

Emera's 2016 and Occidental's first two quarters of 2020 stay as the table above shows them, beside PG&E's 14 a year too high (ADR 0056). In both companies' other reports the plain tag carries the parent's share, and nothing in the report with the other use tells the two apart. A row that made the tag a part would change the years that are right. Edison's newer reports can be told from its older ones by the tag of its own that only they use.

## Consequences

- `src/pyvalue/statements/decisions/mapping.csv` holds 278 rows.
- Edison's parent's share, in millions of dollars, with the rows tried on its 45 saved reports before they were built:

  | Year | Before | After |
  |---|---|---|
  | 2015 to 2020 | Quarterly rows | The same amounts |
  | 2021 | One row of twelve months, 819 | The same |
  | 2022 | 110, 267, −101, 441 | The same |
  | 2023 | One row, 1,197 | 336, 380, 182, 386: 1,284 |
  | 2024 | One row, 1,284 | 11, 460, 538, 362: 1,371 |
  | 2025 | 1,436, 343, 832, 1,848: 4,459 | 1,458, 365, 854, 1,880: 4,557 |
  | 2026, nine months | 531, 534, 724: 1,789 | 541, 535, 726: 1,802 |

- No other figure of Edison changes, and no figure of any other company. Eight `restated` findings on Edison's parent's share go. The full run after the change, compared row by row with the run before it, showed exactly that: 614,278 figures where there were 614,272, 10,939 `restated` findings where there were 10,947, and the same fiscal years and share counts.
- Edison's rows of 2015 to 2020 and of the first quarter of 2022 keep their amounts and are now `sum_of_parts`, where they were `stated` or `subtracted`: a group of one part has always been stored so, as Edison's 2013 and 2014 are.
- 2021 stays one row of twelve months. Edison's yearly report for 2021 states income for common, 759, with no line of its own dividends to add back. Its report for 2022 states the year again with one: 759 + 60 = 819. That is a newer report that restates the year without splitting it (ADR 0055, how a year's rows are made).
- A cut-down report of Edison's joins the regression cases of the first full run, with the other companies checked there.
