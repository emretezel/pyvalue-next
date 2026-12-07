# What the SEC's tagged reports state, and how it meets what the metrics read

- Status: **findings of 2026-12-07, and a proposal for the author.** The findings are measurements. The proposal at the end decides nothing: what the author agrees becomes the decision records of part 3.
- This is part 2 of step 5 (ADR 0045), the analysis of the saved filings. It follows the author's points of 2026-12-07: work from the metrics down ([`metric-inputs.md`](metric-inputs.md)) and from the tags up (this document).
- No code and no table was changed. One-off scripts read the saved zips into a scratch database. The scripts are not in the repository; each section says how its numbers were measured.

## In short

| Question | Answer |
|---|---|
| How many different tags are there? | 410,216. Of these 391,015 are a company's own, 12,975 belong to the US vocabulary and 5,229 to the international one |
| How many matter? | Few. On the three main statements, 61 US tags make up 80% of the balance-sheet lines, 52 of the income-statement lines and 130 of the cash-flow lines |
| Is a company's own tag a problem? | Rarely. 85% of the own-tag lines on the main statements are detail under a standard total, which the filing itself says. About 1% to 2% of the reports need an own tag for an input the metrics read; more for capital expenditure and buybacks under international standards |
| Can the inputs of `metric-inputs.md` be read? | Yes for most. A first list of 231 rows finds revenue, net income, operating cash flow, total assets, cash and equity in 99% or more of the reports, operating income in 97% once it is worked out where no line is printed, and capital expenditure in 96% (US) and 84% (international) |
| What is not there? | Lines a company does not print. A quarter of the reports have no cost of revenue, so no gross profit. One in six US reports has no operating-income line. One in seven shows no short-term debt, which mostly means it has none |
| Are the signs right? | Yes. Among the figures that cannot be negative, fewer than 1% are. The existing checks find almost nothing: the two sides of the balance sheet never differ |
| Do later reports restate earlier years? | About one revenue figure in ten is stated differently by a later report, and one in twenty by more than 5% |
| Will quarterly reports give trailing twelve months? | Yes. On 85 quarterly reports of 29 companies, the trailing twelve months could be built from one yearly and one quarterly report in every case |

## What was read

| Measure | Result |
|---|---|
| Reports | The 5,718 saved reports with tagged statements. All were read; none failed |
| Companies | 585 SEC company numbers |
| Vocabulary | US rules: 5,030 reports. International standards: 688, of which 42 also use some US tags |
| Currency of the report | US dollars 5,149 of the 5,638 original reports, Canadian dollars 188, euros 151, yen 63, pounds 58, four others 29 |
| Figures | 14.1 million. 12.9 million are amounts or counts; the rest is text. 4.5 million have no breakdown |
| Reports whose companion files are inside the schema | 131. They read like the others |
| Check against an earlier count | Apple 2026: 1,242 figures. Alphabet 2025: 1,861. Meta 2025: 1,337. Berkshire Hathaway 2025: 3,408. All four equal the counts ADR 0041 made with another script |

**How a statement is recognised.** A filing's schema describes each of its sections, and the SEC's rules make the description say whether a section is a statement, a note or the cover. 5,714 reports have statements; four amended reports have none. Which statement a section is was read from its title ("balance sheet", "cash flows", "operations"). 224 reports print their income statement under the title "comprehensive income" only; for these the income lines count below as "elsewhere in the report". This is a limit of the one-off script, not of the data.

**The year of a report** is the period most figures of its income and cash-flow statements cover, among the periods that end on the day the cover data states.

## The census of tags

Two tables are under `data/reports/analysis/sec/` (not committed): `standard_tags.csv`, one row for each of the 19,201 standard tags, and `own_tags.csv`, one row for each of the 163,869 own tags that carry an amount or are shown on a statement. Each row has the tag's usual label, whether it is money or a share count, how many reports and companies use it, on which statement it is shown, and whether the filings use it as a total or as a part.

| Vocabulary | Different tags | With an amount | Shown on a statement |
|---|---|---|---|
| A company's own | 391,015 | 159,245 | 21,314 |
| US rules | 12,975 | 6,990 | 4,240 |
| International standards | 5,229 | 1,986 | 1,304 |
| Cover data and other standard lists | 997 | 115 | 177 |

An own tag is counted once per company. Most own tags are names for the members of a breakdown, such as a segment or a product.

### The lines of the three main statements

A line is a tag a report shows on its balance sheet, income statement or cash-flow statement, with a figure for the report's own year. There are 544,146 such lines, a median of 92 a report.

| Tags that make up this share of the lines | Balance sheet | Income statement | Cash-flow statement |
|---|---|---|---|
| US rules: all tags in use | 926 | 730 | 1,209 |
| US rules: 80% of the lines | 61 | 52 | 130 |
| US rules: 95% | 250 | 198 | 387 |
| US rules: 99% | 543 | 434 | 738 |
| International: all tags in use | 253 | 234 | 272 |
| International: 80% of the lines | 56 | 38 | 70 |
| International: 95% | 110 | 100 | 136 |
| International: 99% | 188 | 167 | 204 |

So the complete list is long, and its head is short. The tail is real: 249 US tags are shown on a statement by one report only.

### A company's own tags

| Measure | Result |
|---|---|
| Lines under an own tag | 42,325 of 544,146, or 7.8%. A median of 6 a report, at most 71. 243 reports have none |
| Of these, a part of a sum the filing defines | 36,048, or 85% |
| A part and a total | 1,678, or 4% |
| A total only | 215 |
| In no sum | 4,384, or 10% |
| The total above an own-tag part is a standard tag | In 37,742 of 39,010 cases, or 97% |

What companies invent tags for: "accrued liabilities and other", "restructuring and other charges", "increase in operating lease liabilities", "amortization of nuclear fuel". These are detail lines. A metric that reads the total above them does not need them.

The exceptions are the ones that matter: an own tag for a line a metric reads. Examples found: "profit before finance items and taxation", "income before income taxes", "short-term debt and current maturities of long-term debt", "purchases of property, equipment and intangible assets", "total revenues and other income".

### Lines shown only with a breakdown

2.0% of the lines have no figure for the company as a whole: the statement shows the line split up, and no total. The most common are cost of revenue split into products and services (in 431 reports where no total was found), the common stock of each class, and long-term debt split by kind. ADR 0041 keeps no figure with a breakdown except by class of share, so these lines would be lost.

## The inputs against the tags

A first list was written from the census: for each input of `metric-inputs.md`, the standard tags that state it in order of preference, and the sums that give it. It is `mapping_draft.csv` in the same folder: 231 rows for 41 inputs and two vocabularies. It is my draft and nobody has reviewed it.

How each input was found in the 5,638 original reports with a year (4,978 under US rules, 660 under international standards). "Found" counts a listed tag, a sum of listed parts, or a figure worked out from other inputs; the share that is worked out is given in brackets.

| Input | US: found | US: another line or own tag | US: no such line | Intl: found | Intl: another line or own tag | Intl: no such line |
|---|---|---|---|---|---|---|
| Revenue | 99.1% | 0.5% | 0.3% | 99.1% | 0.9% | 0% |
| Cost of revenue | 70.3% | 3.3% | 26.5% | 71.4% | 2.9% | 25.8% |
| Gross profit | 71.7% (28.5%) | 0% | 28.3% | 71.7% (22.0%) | 0% | 28.3% |
| Operating income | 97.3% (14.8%) | 0.7% | 2.0% | 99.0% (14.8%) | 0.2% | 0.8% |
| Interest expense | 82.0% | 1.5% | 16.5% | 95.0% | 2.3% | 2.7% |
| Pretax income | 99.7% (3.0%) | 0% | 0.3% | 100% (7.0%) | 0% | 0% |
| Income tax | 99.6% | 0% | 0.3% | 100% | 0% | 0% |
| Net income of the group | 99.9% | 0% | 0% | 96.2% | 0% | 3.8% |
| Net income of the parent's shareholders | 99.9% | | | 100% | | |
| Operating cash flow | 99.9% | 0% | 0.1% | 98.2% | 1.6% | 0.3% |
| Depreciation and amortisation | 98.1% | 1.5% | 0.3% | 89.5% | 6.5% | 4.1% |
| Capital expenditure | 95.9% | 1.7% | 2.4% | 83.7% | 8.9% | 7.3% |
| Dividends paid | 72.5% | 4.7% | 22.7% | 86.5% | 2.9% | 10.6% |
| Share repurchases | 75.7% | 6.2% | 18.0% | 46.3% | 17.7% | 36.1% |
| Total assets | 99.9% | 0% | 0% | 99.1% | 0% | 0.9% |
| Current assets | 93.1% | 0% | 6.9% | 92.3% | 0% | 7.7% |
| Current liabilities | 93.1% | 0% | 6.9% | 90.0% | 0% | 10.0% |
| Cash | 99.2% | 0.6% | 0.3% | 100% | 0% | 0% |
| Short-term debt | 78.0% | 6.8% | 15.2% | 81.4% | 4.6% | 14.1% |
| Long-term debt | 88.9% | 2.5% | 8.6% | 91.5% | 3.8% | 4.7% |
| Total liabilities | 99.9% (32.4%) | 0% | 0% | 99.4% (18.3%) | 0% | 0% |
| Equity of the parent's shareholders | 99.6% (8.3%) | 0.3% | 0% | 100% | 0% | 0% |

The other inputs and candidates, as the share of reports that state them under a listed tag (US, then international): interest income 60% and 80%; short-term investments 40% and 56%; minority interest 50% and 70%; operating lease liabilities 63% (US); finance or all lease liabilities 39% and 71%; stock-based compensation 93% and 79%; purchases of intangible assets 16% and 43%; goodwill 89% and 73%; other intangible assets 82% and 62%; inventory 66% and 88%; receivables 86% and 94%; payables 90% and 90%; the average diluted share count 94% and 94%. For these a missing figure mostly means the company has none.

### What the columns mean for the design

**"No such line" is mostly a fact about the company, not a gap.**

| Input | What the reports without it show |
|---|---|
| Cost of revenue, gross profit | 1,478 US reports of 243 companies have no cost of revenue under a listed tag. Most print total costs and expenses and no cost of sales: oil companies, utilities, railways, brokers and custody banks, restaurants. 431 reports, of both vocabularies, print it split into products and services only |
| Operating income | 871 US reports of 130 companies have no such line: Bristol Myers Squibb, Dow, Emerson, Exxon, General Electric, IBM among them. It can be worked out as pretax income plus interest expense less interest income, which brings it to 97% |
| Interest expense | Many print interest net of interest income, or state only the interest paid. A net figure or the interest paid is stated in 92% of all US reports |
| Short-term and long-term debt | The balance sheet shows no debt line at all. Because a balance sheet's lines add up to its totals, "no debt line" can be read as "no debt", which a vendor's data never allowed |
| Current assets and liabilities | 341 US reports of 48 companies show a balance sheet without the split: brokers, home builders, Berkshire Hathaway |
| Dividends, repurchases | Not paid, or none bought |
| Total liabilities | A third of the US reports print no such total. It is worked out from the total of liabilities and equity |

**An order of preference alone picks the wrong line in a few percent.** Where a report shows two listed tags on a statement, the one lower in the order is sometimes the larger, so the first was a part:

| Input | Reports with two listed tags on a statement | The second is the larger |
|---|---|---|
| Revenue | 839 | 59 |
| Depreciation and amortisation | 1,183 | 205 |
| Capital expenditure | 244 | 58 |
| Long-term debt | 214 | 73 |
| Interest expense | 242 | 137 |

The filing's own sums say which of two lines is the total. The reader should ask them, not the order alone.

**The labels agree with the tags.** For 92,946 lines the list read, the label the company printed was compared with what the input means. 380 labels did not contain an expected word, and about 350 of those are short forms such as "Assets" or "Total". The real mismatches are a handful, most on capital expenditure ("owned real estate projects", "investments in other assets"). So companies use the standard tags as they are defined.

**Two known reports were read through the list:** Apple's revenue for the year to September 2026 is 478,834 million dollars and its total assets 404,548 million; Toyota's revenue for the year to March 2025 is 48,036,704 million yen and its total assets 93,601,350 million, as ADR 0041 recorded. Toyota's net income shows why the two meanings are needed: 4,789,755 million for the group, 4,765,086 million for the parent's shareholders.

**Share counts.** One count for all shares on the balance-sheet date is stated by 61% of the reports; 21% state it by class only and 18% not at all. The cover page states one count in 86% and a count by class in 13%; only 0.3% state none.

## Periods, restated figures, sums and signs

### The fiscal year

| Measure | Result |
|---|---|
| Length of the report's year | 363 to 366 days in 5,563 reports. 367 to 373 days, a 53-week year, in 135. Shorter in 13: a change of year end, or a company's first period. The shortest is 98 days |
| The cover data's period end is not the end of the statements' period | 3 original reports. NRG's report filed in February 2016 states 31 December 2016 |
| The fiscal year the cover states, against the calendar year of the period end | The same in 5,435. One year earlier in 201, where a year that ends in January counts as the year before. Something else in 5 |
| Year ends | December for 433 of the 585 companies. Every other month occurs |
| The year end's day | The same every year for 508 companies. It moves within a month for 24. The month changes for 53, by a 52-week calendar or a real change |
| Reports in two currencies | 20 reports of 6 companies state their figures in their own currency and again in US dollars. The same tag then has two values for one period |

So the year is read from the dates of the figures, not from the cover data, and a figure is always taken with its unit.

### A later report states an earlier year again

A yearly report carries the two years before it. For each tag below, every period stated by two or more reports of a company was compared: the first report's figure against the latest report's.

| Figure | Periods stated twice or more | Unchanged | Changed by up to 1% | 1% to 5% | More than 5% |
|---|---|---|---|---|---|
| Revenue | 10,221 | 89.3% | 4.6% | 1.4% | 4.7% |
| Operating income | 7,880 | 81.8% | 6.3% | 5.1% | 6.8% |
| Net income of the parent's shareholders | 9,905 | 91.6% | 4.4% | 1.7% | 2.4% |
| Operating cash flow | 5,048 | 86.9% | 6.4% | 3.8% | 3.0% |
| Capital expenditure | 4,208 | 91.8% | 3.9% | 1.2% | 3.1% |
| Total assets | 5,220 | 87.8% | 9.9% | 1.5% | 0.8% |
| Equity | 4,927 | 91.1% | 5.4% | 1.7% | 1.8% |

Large changes come with a business that was sold and is then shown apart, and with a new accounting rule.

**Amended reports.** 77 are saved; 73 have statements. 43 state the same core figures as the original, 11 change one, and for 19 no original report of the same period is among the saved ones.

### The filings' own sums

Each filing says which lines add up to which total. On the main statements, for the report's year, 92,005 sums were checked in 5,637 reports: 95.4% hold exactly, 1.4% within the rounding, and 3.2% do not (2,954 sums in 1,569 reports). The 3.2% is an upper limit: where a filing gives two breakdowns of one total, the script added both.

### Signs

Of the figures the list found, these were negative where the input cannot be:

| Input | Found | Negative |
|---|---|---|
| Revenue, cost of revenue, total assets, current assets and liabilities, debt, total liabilities, goodwill, inventory | Up to 5,629 each | None |
| Interest expense | 4,711 | 12 |
| Capital expenditure | 5,325 | 3 |
| Depreciation and amortisation | 5,474 | 2 |
| Dividends paid | 4,181 | 10 |
| Share repurchases | 4,073 | 6 |
| Cash | 5,598 | 1 |

Equity is negative in 285 reports and minority interest in 111, which is real. A stated zero is common and is not the same as no figure: 354 reports state zero repurchases, 270 zero short-term debt.

So a tagged amount carries the sign its tag's name says: a payment is a positive number under a tag called "payments". No rule for signs is needed beyond reading each tag in its own direction, and a check that reports the few negatives.

### The existing checks, run on the mapped figures

| Check of `pyvalue.statements.checks` | Finds, in 5,638 reports |
|---|---|
| The two sides of the balance sheet differ | 0 of the 5,527 that state both |
| An impossible value | 28, the negatives above |
| Gross profit is not revenue less cost of revenue | 91. The cost line the list chose leaves out depreciation in these |
| A zero interest expense beside debt | 4 |
| A jump in scale between years | 5 |

### The quarterly check

To see how a quarterly report states its periods, the latest three quarterly reports of 30 US companies were fetched once into the scratch folder, through the same function and at the same pace as the download. 85 of the 90 arrived; the SEC answered the rest with gateway errors and they were not asked for again. The quarterly download is a later step.

| Finding | On the 85 reports of 29 companies |
|---|---|
| Income statement | Every report states the three months. The second and third quarter's reports also state the year to date, 6 and 9 months |
| Cash-flow statement | The year to date only. A three-month figure exists in the first quarter alone |
| The year before | Each report states the same periods of the year before |
| The year to date starts the day after the last fiscal year ends | In every case |
| The yearly report states the fiscal year under the same tag | In every case where the quarterly figure was found |
| Trailing twelve months, as the last fiscal year plus this year to date less last year's year to date | Built in every such case: revenue 82 of 82, net income 85 of 85, operating income 72 of 72, operating cash flow 79 of 79, capital expenditure 79 of 79 |
| A fourth quarter | Is never reported. It is the year less the nine months |

So trailing twelve months needs two documents: the newest yearly report and the newest quarterly one, which carries last year's year to date itself. Foreign companies file no quarterly report in this form; for them the fiscal year is the fallback, as agreed for the screen.

## The proposal

For the author to decide. Each point names what it would change.

### 1. Complete list first, then the mapping: yes, in this form

**Agreed by the author on 2026-12-07**, with two changes the author made: a figure is worked out from the normalised figures and not from tags, and a company's own tag is a row of the same file. The table states what was agreed.

| Point | Agreed |
|---|---|
| The complete list | The census is the list. It is rebuilt from the saved files in minutes, and the load of part 3 keeps it true: it reports every statement line it cannot place |
| The mapping | A committed file, one row per vocabulary and tag: the figure the tag states, or the figure it is a part of. The author reviews it like a decisions file. It starts from the 231 rows of the draft |
| Which of two lines is the total | Decided by the filing's own sums, then by the order in the file |
| A figure no tag states | Worked out in a second pass of the load, from the normalised figures of the same period and never from a tag. The rules are a short, fixed set in code, kept with the figures in `pyvalue.statements`, so they are the same for every source. A figure they give is marked as worked out. Every input of a rule is itself a normalised figure, which adds three that no metric reads: the total of liabilities and equity, the group's total equity, and the line some US companies print between liabilities and equity (185 of the 1,420 US reports without a total of liabilities carry one). Which figures get a rule is decided with the figures, in proposal 2 |
| A figure printed only in parts | Not such a rule. The parts are tags, so they are added in the first pass, from the rows of the file that name a tag as a part of a figure |
| A company's own tag | Not needed when the standard total above it is read, which is the usual case. Where a figure is found only under an own tag, a row of the same mapping file names the tag and the company, by the SEC's number: an own tag's name means something only inside one company (of the 12,189 own-tag names on the main statements, 11,597 are used by a single company), so no own tag is mapped by its name alone. Such a row is needed for about 170 pairs of a company and a figure, in 131 companies; the count rests on a name pattern and is a lower bound. An agent may propose the row; code checks it against the filing's sums and label; the author approves it |
| A new tag | Shows up as a line the load cannot place. It is settled by a new row in the file, as the author prefers: in the repository, not by an agent at run time |

### 2. The figures

**Decided by the author on 2026-12-07**, one choice at a time: 43 figures in place of 28. The decisions are in `metric-inputs.md`, under "What the author decided", and they replace what this table proposed wherever the two differ (operating income and EBIT are kept apart; the newer report wins for a restated year). What the measurements had added to the choices before they were decided:

| Choice | What was measured |
|---|---|
| Operating income (choice 3) | The printed line exists in 83% of the reports. Without the worked-out figure one company in six has no operating income |
| Gross profit | Not a choice in the draft, but it has to become one: a quarter of the reports cannot have a gross margin. The screen has to say what happens to those companies |
| Debt and leases (choice 1) | Lease liabilities are tagged apart from debt in most reports since 2019, so they can be separate inputs |
| Share count (choice 6) | The cover page states a count in 99.7% of the reports, the balance-sheet date in 82% |
| Restated years (choice 7) | One revenue figure in ten is restated. I would take the latest statement of each year, keep the first as a fact, and report a change of more than 5% |

### 3. Periods

**Agreed by the author on 2026-12-07.** The author changed the convention: the proposal was to keep each period as filed, and the decision is in-period figures made by the load. The author's reasons: a metric does not know which source a figure comes from, so the statement tables need one convention for every source; and adding rows is the simplest thing a metric can do.

| Point | Agreed |
|---|---|
| The convention | The statement tables hold in-period figures, for every source. A source's reader delivers to the convention; a metric sees only the convention |
| The rows of a flow figure | Never overlap, and together cover the time line. A fiscal year known only from its yearly report is one row of 12 months. With quarterly reports it is four rows of 3 months, with half-yearly reports two of 6 |
| How a row is made | By the load: one year-to-date figure less the one before it in the same fiscal year. The first row of a year is the stated figure itself. Where a report also states the period directly, as the SEC's income statements state the three months, that figure is a check only, and the load reports a difference. So the rows of a year always add up to the stated year, also in a year when a business was sold. Each row says whether it was stated or worked out |
| Which year-to-date figure | The newest report's, as decided for a restated year |
| A missing report | Makes a longer row, not a wrong one: 3, 6 and 3 months when the second quarter's report is absent |
| First and last day | Every row is stored with both. Its length in months is worked out from them, so a 53-week year and a short year need no special case |
| The fiscal year | Read from the dates of the statements' figures; the cover data is a check, not the source. Each row knows the fiscal year it belongs to. No fiscal-year number is stored: years are put in order by their last day |
| A fiscal year's figure | The sum of the rows of that fiscal year, given by a view. It is not stored a second time |
| Trailing twelve months | The sum of the newest rows whose months make 12. When they do not land exactly on 12, it falls back to the last fiscal year and says so. A balance-sheet figure is the newest balance sheet |
| An amended report | Counts as a later report |
| Currency | Every figure carries its currency. The currency most figures of a report are in is the report's; a second one in the same report is a translation and is not read. Nothing is converted |

**What a report states, which the load has to turn into rows.** Only the SEC's row is measured on files; the others come from each market's reporting rules and from ADR 0040's finding that Europe has no tagged interim data. Each is checked when that source's interim reports are first read.

| Source | Interim reports | Income statement states | Cash-flow statement states |
|---|---|---|---|
| SEC, US companies | Quarterly | Three months, and the year to date | The year to date only |
| SEC, foreign companies | None in this form | | |
| Japan (EDINET) | Half-yearly since April 2024, quarterly before | The year to date; the quarter alone was optional | The year to date; required only at the half-year |
| Europe (the ESEF store) | Half-year reports, as documents, not tagged | The period, and the year to date | The year to date |
| Korea (DART) | Quarterly | Three months, and the year to date | The year to date |

No report of any source states a last quarter or a second half. The year to date is the one period every source states for every flow figure, which is why the load starts from it.

**The sum is the same whichever way it is reached.** For Home Depot after its report for the nine months to 1 November 2026, net income over twelve months is 14,339 million dollars as four rows (2,571 + 3,289 + 4,766 + 3,713) and as the last fiscal year plus this year to date less last year's (14,156 + 11,768 - 11,585). A single worked-out row is weaker than the sum: it takes up every revision between two reports.

### 4. The shape of the tables

The author's point 5 leaves this free. Two options:

| | Three wide tables, as today | One table, one row per figure and period |
|---|---|---|
| A new figure | A migration and a new column | A new name in the code's list |
| How a figure was found (stated, a sum, worked out) | Has no place, except in the trace table | A column of the row |
| Periods | One rule per table | One rule for all |
| Reading a company's history of one figure | One column of many rows | The rows of one figure |
| Reading one period across figures | One row | Several rows; a view shows them side by side |
| Constraints such as "not negative" | One per column | One rule that names the figures |

I would choose the single table, with a view that lays a period out as a statement for a person, and share counts in a table of their own, because they come by class and from two places. The reason is the author's points 2 and 7: the screen will change, and the figures with it. This replaces the shape ADR 0029 set and ADR 0041 kept, so it needs the author's decision.

### 5. What is kept as a fact

One change to ADR 0041: a figure with a breakdown is also kept when its tag is a line of a main statement. Otherwise a line that a company shows only split up, such as cost of revenue by products and services, cannot be added up.

### 6. What the load reports, and what is left for an agent

| Case | How often | Who settles it |
|---|---|---|
| A statement line neither read nor placed by the filing's sums | To be counted by the load | A row in the mapping file |
| An input found only under a company's own tag | About 1% to 2% of the reports for most inputs; 9% for capital expenditure and 14% for buybacks under international standards | A row of the mapping file that names the company, which an agent may propose |
| A line shown only split up | 2% of the lines | Code: the parts are added |
| One of the filing's own sums does not hold | At most 3.2% of the sums | Reported. An agent looks into the large ones |
| A later report changes a year by more than 5% | 1% to 7% of the figures stated twice, by figure | Reported |
| The cover data's period end is wrong | 3 reports | Code reads the dates of the figures |
| An input the company does not print | A quarter of the reports for gross profit | Nobody: the metric decides what an absent figure means |

### 7. The checks

The checks of ADR 0030 were written for a vendor's defects and find almost nothing here. I would keep them as cheap guards and add three that the filings make possible: the filing's own sums, the size of a restatement, and the cover data against the dates of the figures.

## What this analysis did not do

- **The standard dictionaries were not fetched.** They state each standard tag's side of the balance sheet. The signs were settled without them.
- **Twenty statements were not read by eye,** as the plan had said. The labels of all 92,946 lines were compared by code, which tests more lines; and the order of preference was tested on every report with two listed tags. Neither is a person reading a page.
- **The mapping draft is unreviewed,** and its order of preference is known to pick a part in a few percent of the reports with two listed lines.
- **Not looked at here,** each with its own plan: the SEC's figures against the European store for the 79 European companies in both; the 391 reports without tagged statements; the form of the agents' work lists.
