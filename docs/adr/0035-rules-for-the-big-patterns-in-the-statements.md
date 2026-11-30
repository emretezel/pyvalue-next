# ADR 0035: Nine rules fix the provider's big patterns in the statements, and a zero interest expense is kept

- Status: Accepted
- Date: 2026-11-30
- Settles: step 2 of ADR 0033 for its rules. The corrections file, the other half of step 2, has a decision of its own. Amends the outcome ADR 0030 gave `zero_interest_with_debt`, and ADR 0034's rule that a figure's interim values are read by a build.

## Decision

The statements load applies nine rules. Each fixes one pattern of the provider's that step 1 of ADR 0033 read in the companies' own reports, in two rounds of 170 and 195 cases (`docs/statements.md`, "The big patterns, sampled" and "The rule candidates, read again"). A rule fixes its pattern for every company at once, needs no row per company, and still holds after the payloads are downloaded again. The author decided on 2026-11-30:

- Seven candidates that gave the report's figure in every case read become rules, although each had fewer than the 15 changes step 1 set as the bar: "Accept them". With the Korean rule, which met the bar, that makes eight.
- The Chinese interest rule from 2019 becomes the ninth, with its one known miss. This is an exception to ADR 0033, which asks a rule to give the report's figure in every sampled case it changes.
- The first-year rule keeps its one known miss too, Massimo, decided when the regression cases were built: the provider dates all of that company's years on another month than its own, which no rule can see. A second exception to ADR 0033.
- `zero_interest_with_debt` keeps the zero with a warning.
- A Chinese capital expenditure quarter whose restored sign makes the year add up is stored negative.

### The rules

The rules compare within 0.2% of the larger amount, as the shape tests of step 1 did, so that a coincidence does not pass. "Quarters" are four interim rows ending on the year end (ADR 0034). The country is that of the exchange the listing of the payload that is read trades on. The name is what the report shows.

**On the figures as reported.** These run before the fiscal years and the interim rows are read, so every reader and every check sees the fixed figure.

| Rule | Fires when | Does |
|---|---|---|
| `korean_operating_income` | An interim income row of a Korean listing whose operating income equals its gross profit, while its total operating expenses are given and not zero and its EBIT is given | Operating income becomes the EBIT. The provider's Korean quarterly operating income is in some quarters revenue minus cost of sales, while its EBIT field holds the operating profit the company reports |
| `chinese_interest_year` | The yearly income row of a mainland Chinese listing, for a fiscal year ending in 2019 or later, whose interim income rows are quarters in the year's currency, each giving an interest expense of zero or more, while the year's interest expense is above zero and 1% to 15% above their sum. The income statement's other figures must prove the rows are quarters that add up: their build by ADR 0034, without the interest, is parts | The year's interest expense becomes the sum. The quarters are the statement's 利息费用 line; the provider's year is another, larger figure |
| `short_term_debt_beside_deferred_revenue` | A yearly balance sheet whose short-term debt is below zero, while its current deferred revenue is given and not zero | Short-term debt becomes the provider's short-term borrowings (`shortLongTermDebt`) when those are given and not below zero. Otherwise, when the short-term debt is minus the deferred revenue, it becomes 0: the provider subtracted the deferred revenue from no borrowings. Otherwise nothing changes, and `impossible_negative` empties it as before |

**On how a year's interim values of one figure are read.** ADR 0034 reads a figure's interim values by a build: parts, year to date, or halves inside quarters. A figure that fits none is stored by its statement's build, with `interim_does_not_add_up`. These rules are offered such a figure first, in this order, and the first that fits reads it. They need a finished year, so the running year is read as before.

| Rule | Fires when (quarters) | Stored |
|---|---|---|
| `half_year_and_year` | Any figure: Q1 none, Q2 given and not zero, Q3 minus Q2, Q4 the year | Q2, as 6 months. The provider had the half-year and the year only, worked Q3 out as nine months minus the half-year with no nine months, and stored the year as Q4. Nothing else is stored: Q4 is the year itself, and the second half would be a figure worked out, not reported |
| `dividends_first_quarter_copy` | Dividends: all four given, Q1 not zero and equal to Q2, Q2 + Q3 + Q4 the year | Q2 as 6 months, Q3 and Q4 as 3 months. Q1 is a copy of the six months to date and is not stored |
| `none_paid_in_empty_quarters` | Dividends or share sales: at least one quarter empty and at least two given, one of them not zero, a year that is not zero, and the given values adding up to it | Every quarter as 3 months, an empty one as 0: nothing was paid in it |
| `chinese_depreciation_half_year` | Depreciation and amortisation of a mainland Chinese listing: Q1 and Q2 given, Q1 not zero and equal to Q2, the year given | One 6-month value on Q2's date: Q1 + Q2 when Q1 is under a third of the year (the half-year split evenly), else Q1 (the half-year copied into both). Nothing else of the figure's year is stored: Chinese quarterly reports print no depreciation, so the other quarters are the provider's own |
| `chinese_capex_quarter_negative` | Capital expenditure of a mainland Chinese listing: all four given, a year above zero, three quarters zero or above, and only by turning the fourth negative do the four add up to the year | Every quarter as 3 months, that one negative |

`half_year_and_year` comes first because its given values also add up to the year. The other rules exclude each other by figure or shape.

**On a year's length.**

| Rule | Fires when | Does |
|---|---|---|
| `first_year_twelve_months` | The payload's oldest yearly date, with no yearly row before it and no interim income or cash-flow row in the 366 days up to it, falls in the month the payload names as the company's fiscal year end | The year is proven twelve months long, so its income and cash-flow rows are stored. `length_not_proven` left them out (ADR 0030). A company whose years the provider dates on another month than its own (Massimo, below) is read wrongly, as its other years already are |

### How a rule meets the checks and the report

| Topic | Rule |
|---|---|
| The order | The rules on reported figures first, then the fiscal years and the first-year rule, then the interim rows with the reading rules, then the checks of ADR 0030 on what is stored |
| A check never undoes a rule | A figure a rule set is not emptied by a check. This is the principle ADR 0033 sets for corrections. Of the nine rules, only the negative capital expenditure quarter needs it |
| The report | A new outcome, `changed_by_rule`, and the rule's name in the `check` column. One finding per fact: on the reported row for a Korean quarter or a balance sheet, on the yearly row for Chinese interest, on the year, statement and figure for a reading rule, and on each flow statement for the first year. Its detail gives the values before and what they became. It replaces the finding the fixed figure would have had: `interim_does_not_add_up`, `length_not_proven` or `impossible_negative` |

### `zero_interest_with_debt` becomes a warning

An interest expense of zero beside debt on the balance sheet of the same date is now kept, with the warning `zero_interest_with_debt`. ADR 0030 emptied it, because it judged a zero more likely missing than real. The reports show otherwise: the zero was the report's figure in 7 of 11 cases that could be checked (no interest-bearing debt, interest capitalised, a company with no operations yet), and in the other 4 no field of the payload held the interest.

### Negative capital expenditure on interim rows

A Chinese company reports its cash flows year to date only, and the provider makes each quarter by subtracting one year-to-date figure from the next. When the company revises its year-to-date capital expenditure down, its quarter is negative: not cash received, since the proceeds of a sale have a line of their own, but a correction of the quarters before. The four quarters add up to the year only with it. The provider stores it with the sign dropped.

The schema refused a negative capital expenditure on every row. Migration 0010 allows one on an interim row only: `capital_expenditure >= 0 OR months < 12`. A yearly row still cannot hold one. The list of figures that cannot be negative is unchanged, so a negative quarter that the provider gives on its own is still emptied by `impossible_negative`. Only the rule stores one.

## Why

- **One reading of a pattern fixes every company.** A reading per company would learn the same fact a thousand times (ADR 0033).
- **Each rule rests on its pattern read in the reports.** The payload shows each pattern, and each rule gives the report's figure in every case read in which the report prints the line the provider uses. Chinese interest and the first year are the exceptions, below.
- **The first-year rule's miss is not of its own making.** Massimo's payload dates every year on 30 September and names September as the year end, while the company's year ends in December. The load already stores its later September rows as fiscal years, and no check can see it (the misdated years of `docs/statements.md`, decided 2026-11-29: found when a company passes the screen and fixed by a correction). The rule reads one more of its rows the same way, and is right in the 7 other cases read.
- **A figure a rule made add up proves nothing about the rows' length.** Once the Chinese interest rule has set the year to the sum of its quarters, the interest adds up by construction. So the rule asks the statement's other figures to prove that the rows are quarters, and does not fire where they do not. The first load with the rules showed why: without this condition, the interest alone made 16 statement-years whose length nothing else proved be read as quarters.
- **The Chinese interest rule is better than no rule in every case read but one.** Without it, the year is the provider's, which was wrong in all 19 cases from 2019 on, and the fallback agreed for a TTM would use it. With it, the year is right in 18 of them.
- **A zero is more often right than wrong.** Emptying it gave a metric no value for most companies whose zero was true.
- **A stored figure means what its length says.** Reading a half-year as a quarter, or the year written into the last row as a fourth quarter, is a silent error of the kind ADR 0034 exists to prevent.
- **A rule changes a figure; it does not hide it.** Every change is in the report, with the value it replaced.

## Evidence

The cases are in `docs/statements.md`, case by case. The pools are the warnings or rows of companies relevant to QARP (ADR 0031) since 2016 that each rule's shape selects, measured on the findings of 2026-11-30.

| Rule | Pool | Cases read in which it fires | Report's figure |
|---|---|---|---|
| `korean_operating_income` | 527 warnings | 9 company-years, 19 quarters | 19 of 19 |
| `chinese_interest_year` | 5,722 warnings, all years since 2016 | 19 from 2019 on | 18 of 19. Huaxin Cement 2022 (SHG.600801): the provider's Q3 is wrong too, so the sum is 5% low. In 2018, 3 of 3 were wrong (the reports of the first quarter and the half-year print no interest line), so the rule starts in 2019 |
| `short_term_debt_beside_deferred_revenue` | 222 rows | 8 | 8 of 8: 4 with borrowings, 4 with none |
| `first_year_twelve_months` | 1,175 rows | 8 (2 more could not be checked) | 7 of 8. Massimo (2021-09-30): the provider dates all its years on September and names September as its year end, while the company's year ends in December |
| `half_year_and_year` | 4,173 warnings | 11 | 8 of 8 where the report prints the provider's line; 2 Chinese share-sale figures are the provider's own line, 1 could not be checked |
| `dividends_first_quarter_copy` | 386 warnings | 9 | 9 of 9 |
| `none_paid_in_empty_quarters` | 4,349 warnings | 16 | 11 of 11; 1 Chinese share-sale figure is the provider's own line, 4 could not be checked. A seventeenth case read (KQ.036540, 2024) gives only zeros and a year of zero, and is outside the rule: nothing is lost by leaving it |
| `chinese_depreciation_half_year` | 5,073 warnings | 16 | 13 of 13; in 2 the provider's value leaves out a line, 1 could not be checked |
| `chinese_capex_quarter_negative` | 818 warnings | 8 | 8 of 8 |
| Zero interest kept | 1,650 rows with interest income or net interest beside the zero | 11 that could be checked | The zero is the report's in 7 |

These rules were rejected and are not made: the yearly operating income as the sum of the quarters (7 of 24), the US fourth quarter as the year minus nine months (5 of 18), a lone value equal to the year (1 of 4), the year as the sum when it gives none (1 of 12), and a value equal to the year as a year to date (3 of 11).

## Consequences

- **The cases read are the rules' regression tests.** Each case's values as the payload gives them, and the report's figure, are kept with the tests. A change to a rule that breaks a case fails.
- **The metrics read a zero interest expense.** An interest-cover metric must decide what a zero beside debt means; the warning says where one is.
- **A figure's year can mix lengths.** Dividends read by `dividends_first_quarter_copy` have a 6-month row on Q2's date and 3-month rows after it. A TTM is built from rows that cover twelve months between them, whatever their lengths.
- **An interim capital expenditure can be negative,** on the rows of `chinese_capex_quarter_negative`.
- **The report changes.** Some `interim_does_not_add_up`, `length_not_proven` and `impossible_negative` findings become `changed_by_rule`, and the emptied zero interest expenses become warnings. The first load with the rules is recorded in `docs/statements.md`.
- **A rule that is wrong is wrong for every company.** The known misses of the Chinese interest rule and of the first-year rule are such cases; a correction can set them right (ADR 0033).
- **The provider's field names stay in the provider's reader.** The figures read for a check or a rule and never stored (the total of liabilities and equity, EBIT, total operating expenses, short-term borrowings, current deferred revenue) and the month of the fiscal year end are read there, under pyvalue's names.

## Not decided here

- **The corrections file** and how the load applies it: how a correction meets the interim lengths, and how `keep` takes back a row a check left out. It has a decision of its own, before step 3 of ADR 0033.
- **Step 3's work list for interim gaps,** which step 1 proposed to narrow: decided with the corrections file.
- **The provider's Chinese share sales,** whose quarters often carry minus the share issue while the year is the buyback from the notes. A rule would need its own sample.

## Alternatives considered

| Alternative | Why not |
|---|---|
| A third round of readings, to bring every rule to 15 changes | Rejected by the author: the rules held in every case read |
| Leave Chinese interest without a rule | The provider's year was wrong in all 19 cases from 2019 on; the rule is right in 18 |
| Keep emptying a zero interest expense | The zero was right in 7 of 11 |
| Leave the negative capital expenditure quarter empty | Proposed; the author chose to store it, so that the four quarters add up to the year |
| Work out the second half of `half_year_and_year` (the year minus the half-year) and store it | It is a figure worked out, not reported; the year and the half-year are both stored |
| Apply the rules to the running year | A reading rule needs the year to tell its shape |
| Keep the rules in the corrections file, as rows | A row per company and figure, out of date after every refresh; a rule needs none |
