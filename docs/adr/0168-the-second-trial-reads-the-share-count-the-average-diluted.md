# ADR 0168: The second trial reads the share count, the average diluted count a report states

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2027-01-01
- **Decided by**: The author, on 2027-01-01: decisions 1 to 3, each asked between the ways named; and earlier, decision 4. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0169](0169-share-counts-of-a-companys-reports-are-put-on-one-basis.md), which puts the counts of a company's reports on one basis; [ADR 0052](0052-one-table-of-figures-fiscal-years-and-share-counts.md), which keeps share counts apart from the amounts of money and says an average is never added or subtracted; [ADR 0155](0155-the-second-trial-reads-net-income-the-groups-as-printed.md), whose exchange this figure takes.

## Context

The second trial reads thirteen figures and works out eleven of the screen's fourteen gates. Gate 11 (`share_count_growth`) asks whether a company keeps its share count down: the yearly growth of the shares outstanding over five years, at most 1% a year (`docs/qarp-screen.md`). It is the one gate left that lacks a single figure. Neither trial has read a share count: the first refuses one wherever a figure is named, and the second is shown amounts of money only.

A report states three share counts (`docs/metric-inputs.md`, choice 6): the count on the balance sheet, the count on the cover page some weeks after the year end, and the average diluted count of the period, at the foot of the income statement.

Measured on 2027-01-01 on the saved reports of the 35 companies the second trial has read any figure for, with no request and with no amount written down before the blind readings:

| What | Found |
|---|---|
| The average diluted count in the 381 yearly reports | For the company as a whole under the standard tag in 362; under the standard tag of one line "basic and diluted" in 8, loss years of Insulet, Altria and Revolution Medicines; under neither in 11, every yearly report of Berkshire Hathaway |
| The cover page's count in the same reports | For the company as a whole in 313, by class of share only in 35 (Ford, Airbnb, CME Group, Berkshire Hathaway), none in 33 |
| The balance sheet's count in the same reports | For the company as a whole in 231, by class only in 40, none in 110: McDonald's, Kroger, PACCAR, Yum! Brands, FedEx and Ford never state it |
| Splits | Seven of the 35 companies split their shares in the ten years. The next report states the average of the two years before again on the new basis; the cover page's and the balance sheet's counts of an earlier day are never stated again |
| A count a thousand or a million times off | Four yearly reports of two companies state the average exactly a million times below what the other reports state for the same years |
| Where the trial's code takes money only | One filter, in `pyvalue.poc.filings.as_read`: a fact in another unit than the report's currency is not read. Everything after it reads what the filter lets through |
| Where the trial's code adds periods up | `pyvalue.poc.load` makes a quarter as one year to date less another, and `pyvalue.poc2.flows` a fiscal year as the sum of its rows and the twelve months of the newest four quarters. No figure is read only for the periods a report states it for |
| The ledger | USD 49.58 of 55 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The figure is the average diluted share count of a period**, `diluted_shares_average` | The author, asked between this, the cover page's count and the balance sheet's |
| 2 | **The agent names the line in a conversation**, as for every other figure | The author, asked between this and code reading the standard tags with no conversation, which Claude had recommended |
| 3 | **It is tried on 35 companies**: every company the second trial has read a figure for | The author, asked between this, the 30 of gates 3 and 4, and 15 picked for a split or a fault |
| 4 | **The latest report wins** where a period is stated again. **Nothing is committed or pushed without the author's word. No real amount stands in a question or a brief before the blind readings**, and a difference within 5% is not counted | The author, earlier |
| 5 | **It is as printed**: the weighted average number of shares the income statement divides its diluted earnings per share by. One line "basic and diluted", which a statement prints in a period of loss, is that line. A basic average that stands beside a diluted one is never the figure | Claude's proposal |
| 6 | **It is never added or subtracted** (ADR 0052). A fiscal year is what a report states for the year, and a quarter what a quarterly report states for the three months. An average of six or nine months is not read. The fourth quarter has no amount of its own: it is inside its year. There are no twelve months | Claude's proposal, from the author's rule that quarters are never out of scope |
| 7 | **The counts of a company's reports are put on one basis by code** (ADR 0169): after a split, and where a report states the count a thousand or a million times off. The agent is shown every factor | Claude's proposal |
| 8 | **A count is above zero.** 'none' is refused: every company has shares. A period no report states the count for is 'not_stated', never zero | Claude's proposal |
| 9 | **Two lines of the whole company added in one period are asked about.** Two classes of one count are added; the same shares counted in two units are not | Claude's proposal: a company may print its average as the equivalent of each of its classes |
| 10 | **The conversation is shown share counts only**: the lines of the income statements that can be the figure, by quarter and by fiscal year, and below them every tag of the reports that counts shares. No tag of money is listed | Claude's proposal: the figure can be read from nothing else, and a short opening costs least |
| 11 | **The exchange is net income's**: its own conversation, at most 12 requests. **One pass**: the 30 picked to tune the words, then the 5 drawn with the words frozen. The runs stop at USD 1.50 | Claude's proposal |
| 12 | **It is read blind before its first run**: five periods at each of the 35 companies, 175 readings, and the splits each company's pages state. The five are the newest fiscal year, the fifth before it, two more fiscal years and one quarter, each from the newest report that prints it. They are counted within 5%, and within 0.5% beside it | Claude's proposal: gate 11's limit is 1% a year, which is 5.1% in five years |

### The figure on a small example

| What a made-up report states | Share count |
|---|---|
| "Weighted-average shares: Basic" 101, "Diluted" 104 | **104** |
| A year of loss: one line, "Basic and diluted" 101 | **101**: the one line |
| The report of year 1: year 1 is 100. The report of year 2, after a split of two for one: year 2 is 202, and year 1 again 200. Year 0 was last stated as 98 | Year 0 **196**, year 1 **200**, year 2 **202** (ADR 0169) |
| One report states 205 where every other states about 205 million | **205 million** (ADR 0169) |
| The first quarter 103, the second 104, the third 104, each in a quarterly report; the year 104 | The three quarters and the year, as stated. The fourth quarter has no amount |

### The doubts of the share count

Those of any figure of a period that an average can raise hold: `empty`, `stated`, `unknown`, `unused`, `twice`, `quoted`. Its own:

| Key | When | What code does |
|---|---|---|
| `basic:<tag>` | A named line is a basic average, and a report states a diluted average for the period | Refuses |
| `beside:<tag>` | An income statement prints, for a period the answer reads, another line that is a diluted average by its name, which the answer does not name | Asks: name it in the other's place, or say why it is not the figure |
| `two:<tags>` | One report states two named lines of the company as a whole for one period, and the answer adds them up | Asks: two classes of one count, or the same shares counted twice |
| `zero` | A period's count is zero or below | Refuses |
| `jump:<day>` | On one basis, a fiscal year's count is more than one and a half times the year before it, or under two thirds of it | Asks: shares given for a takeover or bought back, or a split no report states again |
| `basis:<filing>` | A report states earlier periods again at ratios that are not one number (ADR 0169) | Asks |
| `outside:<tag>` | A named line stands on no income statement, and is under neither of the two standard tags | Asks |
| `count:none` | 'none' | Refuses |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author. Each was found in step 4, with no request, by an answer made by code from the two standard tags at each of the 35 companies.

| What | Why |
|---|---|
| One count that a report states under two tags is read once. The doubt `same` is no doubt of a count | A statement prints one line for the basic and the diluted average in a period of loss, and some reports tag that one number under the tag of the diluted average too. An answer names both tags in one line, which adds up whichever a report states: the count twice. For an amount of money the answer is refused and the agent splits its lines by day; a company with losses in scattered quarters would need a line for each |
| A quarter no report states an average number of shares for, under any tag, is inside its year, as the fourth quarter is. Only a quarter that some report counts shares for can be left empty | A quarter's end is wanted wherever a report states an amount of money for a period that ends there. Yum! Brands changed its fiscal calendar in 2016 and FedEx its year end in 2026: each has quarter ends no three months of shares were ever counted to, and the answer was refused for them |
| `outside` is not asked of a line under one of the two standard tags | Six of the 35 companies print their earnings per share on the income statement and the average number of shares in a note only: Coherent, Kimberly-Clark, Yum! Brands, Altria, FedEx and Coeur Mining. Under its standard tag the line is the figure wherever it stands |
| `beside` looks only at the report a period is read from | Insulet's year of loss is stated under the one tag for both averages, and again under the diluted one by a later report: another report's statement of a period is no second line |
| A count too small to be written in millions is shown whole, as "205 shares" | A report that states 205 million shares as 205 was shown as 0.0 in every table |
| The tool that shows lines over time says that nothing is worked out for a count | Its words told of a quarter worked out from the years to date, which a count never is |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record, and ADR 0169 | Done on 2027-01-01 |
| 2 | The shared code: a report can be read in shares; the load keeps a share count's statements as the reports give them and makes no row of them; the answer's form lets this one figure through. Every saved answer of every figure is judged before and after and must be the same | Done on 2027-01-01: `pyvalue.poc.filings.as_read` takes a unit and `Report.unit` says it; `pyvalue.poc.load` keeps a share count's statements in `Loaded.counts`, makes no row, no fiscal year's sum and no twelve months of them, and tells the figure's statement by `statement_of`; `READ_BY_AN_ANSWER` in `pyvalue.poc.page_amounts` lets the one figure through the answer's form and a page quote, and the first trial's files still refuse a share count. The 1,545 saved answers of the 72 runs on the twelve figures of money, and the 12 openings of each of 37 companies, judged by the code before and by the code after steps 2 to 4, give the same 421,593 lines, byte for byte |
| 3 | The share count: its words, names, place and doubts, the reading of the periods as stated, and the rule of ADR 0169, tested on made-up reports and a scripted model | Done on 2027-01-01: `pyvalue.poc2.share_count`, `share_count_doubts`, `share_basis` and `stated_periods`; `FigureSpec.is_a_count`; `Desk.counted`, the company laid out a second time from its reports read in shares, and `Desk.for_figure`; `flows.read_periods` and the lines of a count read as stated; `DayRead.times` and `PeriodsRead.basis`, written into the file's column `reason`. 64 tests of its own, three of them property-based on the basis rule. 3,565 tests |
| 4 | The 35 openings and answers made by code, judged with no request: the standard tags kept or asked about, wrong answers tried, the splits and the scale faults found | Done on 2027-01-01, with no request and no number of shares printed. An answer that names the standard tags a company states is kept as it stands at 29 companies, asked for a reason at five and refused at one: Berkshire Hathaway, which states neither tag and prints its average by class. The five are asked `jump` at Airbnb and Revolution Medicines, in the year each went public, at Coeur Mining in 2025 and at Blackstone in three years, and `two` at Altria, where one report states both standard tags with two counts. It reads 335 of 345 fiscal years and 1,090 of 1,467 quarters; 344 quarters are inside their year and 33 empty, all of them Berkshire Hathaway's. Three wrong answers were tried at each of the 35 companies, 105 in all, and none is kept: the basic average, the basic and the diluted together, and 'none'. The basis rule finds nine splits at the seven companies, one of them from a quarterly report of November 2026 that no yearly report has yet stated again, and reports off in scale at three companies, McDonald's, PACCAR and Coherent. An opening is 10,000 to 19,000 characters. The tables are in `docs/poc2.md`, "The fourteenth figure: the share count" |
| 5 | The blind readings, before any run | Done on 2027-01-01: 175 readings, `docs/readings/poc2-share-count-175.csv`, by seven blind readers, and the splits their pages state, `docs/readings/poc2-share-splits-35.csv`. All 175 are amounts: 140 fiscal years and 35 quarters. Code found every number on the line its reader named. 14 are put on today's basis by a split that took effect after the report read was filed; six have a second reading that is another number, five of them Berkshire Hathaway's. The readers found nine splits inside the ten years, at seven companies: the same nine, with the same ratios, as the basis rule took from the reports' own numbers in step 4. No reader's context held a count or a split of a company; most remembered their companies' splits, and none Monster Beverage's of 2026 |
| 6 | The runs: the 30 picked to tune the words, then the 5 drawn with the words frozen; recorded in `docs/poc2.md` | Done on 2027-01-01: the run of the 30 kept 30 answers and agrees with 150 of 150 readings, so no word was changed; the run of the 5 drawn kept 5 and agrees with 25 of 25. Of the 175, 173 are the reading to the share, and two of McDonald's are 0.06% and 0.03% off: its reports off in scale state the count without its decimal. The 35 answers, judged again in one run with no request, give 345 of 345 fiscal years and 1,123 quarters; 344 quarters are inside their year. 335 fiscal years are what code reads from the two standard tags alone, and the other ten are Berkshire Hathaway's, which the agent read from the line of its Class A equivalent. USD 0.16 for the two runs, 59 requests |

## How it is measured

| Measure | Against |
|---|---|
| The count in 175 periods, within 5% and within 0.5%; the five drawn companies counted apart | The blind readings |
| Each company's splits and their ratios | The splits the readers find on the pages |
| The two companies with a count a million times off, at the right scale in every year | The pages |
| Fiscal years, each difference explained | The count code reads from the two standard tags alone |

Two runs are not held against each other. The ledger stood at USD 49.58 of 55 before the runs, which stop at USD 1.50. It stands at USD 49.74 after them.

## Consequences

- **Gate 11 can be planned.** It reads this figure alone.
- **The trial's code reads a second unit.** A report is read in its currency or in shares, one at a time, and a conversation on a share count sees no amount of money.
- **A year of loss counts fewer shares than the same shares would in a year of profit**: options and convertible debt are left out of a diluted average where they would make the loss per share smaller. A company with a loss in its ten years fails gate 10 already.
- **A company that prints its average under no line the agent finds has no count**, and no gate 11.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The cover page's count | The author's choice went the other way. It is by class only at four of the 35 companies, one of which needs a ratio between its classes, and no report states it again after a split |
| The balance sheet's count | The author's choice went the other way. Six of the 35 companies never state it |
| Code reads the two standard tags, with no conversation | The author's choice went the other way: the agent names the lines of every figure, in one design. It would have cost nothing, and reached 34 of the 35 companies |
| A fourth quarter worked out of the year and the three quarters | An average of a year is not the sum of its quarters' averages, nor their mean where shares were bought in one quarter |
| Share counts listed among the tags of money in every conversation | Every opening would grow by the share tags of the notes, for eleven figures that read none of them |

## Not decided here

- Whether a count that is not the same kind in every year is read as printed. Blackstone's diluted average holds its partnership units in 2016 and 2018 and leaves them out in the other years, as antidilutive: it is 1.8 times the year before and then 0.56 times. From 2019 on it is one kind.
- Whether Altria's answer holds for its next reports. Its statements tag some periods under the one tag for both averages, some under the diluted one, and some under both with two counts: the answer is thirteen lines cut by day, and a new period under another tag than its last line names would be asked again.
- Gate 11: which two periods it compares, and what it says of a company with fewer than six fiscal years or without a count.
- The cover page's count, which the market value of gate 12 needs.
- The limit of the ledger: about USD 4 are left under it after these runs, for capital expenditure and working capital added.
