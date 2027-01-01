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

## `poc-sample-30.csv`

The sample of ADR 0077: 365 amounts of the proof of concept's 30 companies added on 2026-12-20, read on 2026-12-21 in the pages they filed, to measure the run `wider-37` of the agent. Each of the 30 was read by its own blind reader (a subagent of the session), given the figures' meanings and the saved pages, and not the run's amounts; code confirmed that every number quoted stands in the line named, and marked the run against the readings with the answer key's own marking. Where the reading and the run differed, Claude, the session's own agent, read the page again and corrected the reading where it was wrong: six readings of interest expense, at Lowe's and Darden, had counted the interest on finance leases, which no debt total of the trial holds. Each such row says so in its `note`. `docs/poc-agent.md` holds what the sample found.

The columns are the answer key's (`src/pyvalue/poc/answer_key.csv`): `expected` is `amount` or `not_printed`, `amount` in whole US dollars, `filing` the report the amount was read in, `note` where and how. 305 rows are the figures the agent decided, each for the newest fiscal year, the newest period and the fiscal year five years before the newest where the company has one; 60 are two figures per company that nothing raised, for the newest fiscal year. Whether they join the answer key is the author's to decide.

## `poc-open-gates-40.csv`

The sample of 2026-12-23, read that day for the turn that took up the 72 gates open at 25 US companies that are not young (ADR 0095 to ADR 0101; `docs/poc-agent.md`, "The 72 open gates of the companies that are not young"). 40 readings at 22 of the 25 companies: 38 amounts and two answers that a line is not printed. They are the newest fiscal year of each figure the agent's run `issue-2-a` changed, the balances of an oldest year that are now read from beside a balance sheet, and the twelve months now formed from the years to date. Three blind readers (subagents of the session) read them in the saved pages, given the figures' meanings and not the loaded amounts.

The columns are those of `poc-sample-30.csv`. Against the state of `data/poc/all-us-adr-0101/`, 35 of the 38 amounts are within 5%, each of them to the tenth of a million the page prints, and both "not printed" answers hold. The three outside are in the record. Whether the readings join the answer key is the author's to decide.

## `poc-small-cost-28.csv`

The sample of 2026-12-23 for the turn on a gross profit made with few of a company's costs (ADR 0102, ADR 0103; `docs/poc-agent.md`, "A gross profit made with few of the costs"). 28 readings of cost of revenue at 27 US companies: the four health insurers the mapping rows moved, the newest year of each company whose answer changed an amount, eleven of the agent's answers "not printed", and three answers "right as loaded" that rest on a judgement. Two blind readers (subagents of the session) read them in the saved pages, given the figure's meaning and the rule on costs listed by their nature, and not the loaded amounts. Each reading is an amount with the printed lines it is made of, or "not printed"; where the reader named a second reading, it is in the note.

The columns are those of `poc-sample-30.csv`. Against the state after the first run, `issue-3-a`, 19 of the 28 agree: an amount within 5%, or the same "not printed". The readings then changed the prompt, and against the state after the second run (`data/poc/all-us-adr-0103/`) 20 agree. Seven of the eight that differ are the reading the reader named second. Whether the readings join the answer key is the author's to decide.

## `poc-wrong-figures-46.csv`, `poc-full-run-60.csv`, `poc-beside-line-16.csv`

The three samples of 2026-12-24 for the turn on the figures that were wrong with nothing raising them (ADR 0104 to ADR 0109; `docs/poc-agent.md`, "The figures that were wrong and not raised"). Every reading is by a blind reader, a subagent of the session given the figures' meanings and the pages of one report, and not the loaded amounts. The columns are those of `poc-sample-30.csv`, and the readings are held against the state of `data/poc/all-us-adr-0109/`.

| File | What it holds | Agree |
|---|---|---|
| `poc-wrong-figures-46.csv` | 46 readings at 42 US companies: the figures of the list the turn began with, the newest fiscal year of each figure whose amount the runs `issue-4-pilot` to `issue-4-c` moved, seven answers that a company has no gross profit or no such interest line, and nine balances and lines of young companies the runs added | 46: 36 amounts within 5%, nine answers that nothing is printed, and Arista's debt of none |
| `poc-full-run-60.csv` | The first random sample of the run on every US company: 60 of the 367 companies that are not young, drawn with the seed 20261224, one figure each for the newest fiscal year, the figures taken in turn from the fourteen the gates read | 59. Sempra's debt differs: the reader counts 8,155 million of debt held for sale |
| `poc-beside-line-16.csv` | The newest fiscal year of each figure the run `issue-4-f` moved in it, after the check of ADR 0109: eleven of depreciation and amortisation, four of capital expenditure, one long-term debt | 16 |

What is in each file is the last reading of a figure. Seventeen readings of the first file were made a second time: twelve because the task list had named a quarterly report, and five because the first reader's second reading was the loaded one, after the rule that decides between the two was written into the prompt and the readers' brief alike (Lennar, Marriott, PayPal, Cheniere, with Corpay's cost of 2017 added). Three of the second file were made a second time: D.R. Horton's working capital, after the brief said that loans held for sale are left out; PG&E's income tax, which the first reader took from the statement of its subsidiary in the same report; and Clorox's interest expense, whose statements are in an exhibit the first reader's file did not hold. Before those second readings 37 of 45 agreed in the first file and 55 of 60 in the second. One figure of the second file was wrong, CME Group's depreciation and amortisation, and agrees since ADR 0109. Whether the readings join the answer key is the author's to decide.

## `poc-older-years-100.csv`, `poc-debt-lines-37.csv`, `poc-one-basis-12.csv`

The three samples of 2026-12-24 for the second round of that turn (ADR 0110 to ADR 0113; `docs/poc-agent.md`, "What the samples still found"). Every reading is by a blind reader, as above. The columns are those of `poc-sample-30.csv`, and the readings are held against the state of `data/poc/all-us-adr-0113/`.

| File | What it holds | Agree |
|---|---|---|
| `poc-older-years-100.csv` | The second random sample of the run on every US company: 100 of the 367 companies that are not young, drawn with the seed 20261225, one figure each for a fiscal year that is not the newest, drawn among the ten, the figures taken in turn from the fourteen the gates read | 97 outright: 90 amounts within 5% and seven answers that nothing is printed. The other three are no other amount: Kroger's debt is the balance sheet's two lines with its finance leases folded in, which the reader named second and ADR 0048 means; Freeport-McMoRan's 602 million is loaded as its net interest line; Tractor Supply's 19.8 million is its line "Interest expense, net", which the reader gives as the second reading |
| `poc-debt-lines-37.csv` | Every year-end at which the run `issue-4-g` moved a debt total, 35 at 22 companies, and United Airlines' two year-ends that `issue-4-i` moved | 37. 31 of the 35 agreed with the state after `issue-4-g`; the four that did not were EQT's years from 2019, which a row of the agent had counted a credit facility into twice. Liberty Media's reading of 2023 is the reader's second: the first is the column of the Formula One tracking group |
| `poc-one-basis-12.csv` | The newest period of the three companies read up to an older report by ADR 0112: revenue, capital expenditure and operating income for the twelve months, each worked out by the reader from the yearly report's year, plus this year to date, less last year's to date, and the debt total on the day. `amount` is the result, `label` and `note` hold the three amounts | 12: eleven amounts, and Honeywell's operating income, which it does not print |

## `poc-third-sample-150.csv`, `poc-working-capital-29.csv`

Two more samples of 2026-12-24 (`docs/poc-agent.md`, "Every company read once"), by blind readers as above, held against the state of `data/poc/all-us-adr-0118/`. The columns are those of `poc-sample-30.csv`.

| File | What it holds | Agree |
|---|---|---|
| `poc-third-sample-150.csv` | The 150 US companies that are not young and that no earlier sample had read: one figure each, drawn with the seed 20261226, the figures taken in turn from the fourteen the gates read, the newest fiscal year for every second company and a random older one for the others. Each was read in the yearly report of that fiscal year | 146 outright. Two are the same amount by the net line's name or the reader's second reading (Cardinal Health, Carlisle). Two are a year a newer report states again, which is what is loaded: Masco's cost of 2017 is 3,794 million in its report of 2019, without the businesses it sold, and 5,033 in its own; Live Nation's income tax of 2022 is 115.9 in its report of 2024 and 96.3 in its own. One was wrong when read, Carvana's working capital, and agrees since ADR 0118 |
| `poc-working-capital-29.csv` | One year of working capital added at each of the 29 companies where ADR 0118 moved it. Fourteen were read a second time in the report the loaded amount rests on, and those readings are the ones kept | 18 outright, six with the reader's second reading, five differ: all eleven on whether a pension contribution or a line "other" belongs to the figure |

With the three samples before, every US company that is not young has had at least one figure read against its pages.

`poc-working-capital-section-86.csv` holds one year of working capital added at each of the 86 companies where the author's rule of ADR 0119 moved it, held against `data/poc/all-us-adr-0120/`. Thirty were read a second time with the page's indentation shown, and those readings are the ones kept. 72 agree outright, eight with the reader's second reading, six differ, all on pages that set no line in. It stands in place of `poc-working-capital-29.csv` for the companies both hold: that file was read under the meaning before ADR 0119.

`poc-working-capital-layout-53.csv` holds one year of working capital added at each of 53 companies, read with the page's layout shown and held against `data/poc/all-us-adr-0121/` (ADR 0121): the companies whose figure the check by the page's layout moved, and the fourteen of the 86 that did not agree outright. 51 agree outright and two with the reader's second reading. For the companies both files hold, this one is the newer reading: the 86 were read while the page reader missed the padding most pages write, so a reader could not see where a section ends. Held against `data/poc/all-us-adr-0122/` it stands as it was.

`poc-working-capital-no-layout-46.csv` holds one year of working capital added at each of the 46 companies that no page's layout held when ADR 0121 was done: 34 whose statements print no heading over their changes or set nothing in, and twelve with a year settled by the agent's word alone. Held against `data/poc/all-us-adr-0122/` (ADR 0122): 41 agree outright, four with the reader's second reading, one differs (Home Depot, a line "Other operating activities" in a statement without a section). Before ADR 0122 it was 33, nine and four.

`poc-working-capital-tax-rule-67.csv` holds every company-year of working capital added that the author's rule on income taxes moved (ADR 0123) and that no check holds against a page: 67 at seven companies whose statements show no section, each read by a blind reader as ADR 0124 asks. Held against `data/poc/all-us-adr-0125/`: 66 agree outright and one differs, Yum! Brands' 2016. **The four files of working capital before this one were read under the meaning before ADR 0123**, with income taxes counted: they record what was found then and are not held against the state now.

`poc-working-capital-outline-years-225.csv` holds every other company-year of working capital added that no page's layout holds: 224 at 24 companies, each read by a blind reader in the report its amount rests on, and Yum! Brands' 2016 read in the year's own report. With the 67 of the file before, every company-year that code does not hold against a page has been read. Held against `data/poc/all-us-adr-0128/` (ADR 0126 to 0128): 202 agree outright, 16 with the reader's second reading, seven differ. The 16 are Coca-Cola, whose reader kept the income taxes inside its one line, and Cigna, whose "Other, net" its own reports set in the section; the seven are Darden, whose reader added the lines beside the company's own total. The author decided both of the first and the last on 2026-12-25: taxes out, the total alone. Before ADR 0126 it was 183, 27 and 15.

**Darden, Cigna and Coca-Cola were then read a second time**, by readers whose brief held the author's answers of 2026-12-25, and the file holds those readings in place of the first: held against `data/poc/all-us-adr-0129/`, all 225 agree outright. Darden's second reading took the income taxes out of its own total, which the figure did not do until ADR 0129.

`poc-joined-and-shell-years-59.csv` holds the 59 figures of the five company-years ADR 0127 and ADR 0130 made, at Expand Energy, Corteva, Tradeweb, Rocket Lab and IonQ, each read by a blind reader and held against `data/poc/all-us-adr-0132/`: 56 agree outright, two by the second reading, and Tradeweb's working capital of 2018 differs by a broker's receivables and payables, which ADR 0086 leaves out and the brief did not name. Corteva's working capital of 2017 differed when it was read, which led to ADR 0132.

`poc-working-capital-mixed-tax-lines-16.csv` holds sixteen of the 53 company-years ADR 0132 moved, two or three at each of AMETEK, Cencora, Rollins, Take-Two, Texas Pacific Land and Vulcan Materials: 14 agree outright, and AMETEK's 2017 and 2025 by the second reading. The readers' copies of the pages showed sixteen spaces of indent at the most, as the agent's tool did until that record, so AMETEK's "Other, net" looked a line of the section.

`poc-working-capital-random-60.csv` holds 60 company-years of working capital added drawn at random, two at each of 30 companies no reader had read, held against `data/poc/all-us-adr-0137/`: 52 agree outright, four by the second reading and four differ. The fourth is Exelon's 2020, read before ADR 0137 took the collections on its sold receivables off: 567 million where the reader has 4,338. Each of the seven is a pension or benefit plan's line the reader counted, which the author's rule leaves out (FedEx, NiSource, Dominion Energy, IBM's 2020). When they were read, Exelon's 2020 and IBM's years were wrong by the rules, which led to ADR 0133.

`poc-working-capital-plan-lines-4.csv` holds four of the years ADR 0133 moved, IBM's 2018, 2022 and 2024 and Avery Dennison's 2016, read with a brief that names any line of a retirement plan: four agree outright.

`poc-working-capital-random-second-60.csv` holds a second 60 company-years of working capital added drawn at random, two at each of 30 more companies, held against `data/poc/all-us-adr-0137/`: 55 agree outright, four by the second reading and one differs. Moody's two are the line ADR 0134 takes out, which their reader counted; Bloom Energy's is lending its reader counted; Expedia's 2016 and Public Service Enterprise Group's 2025 are tax lines the company files as income taxes and the page names more widely. When they were read, 57 agreed outright with the figures as they stood.

`poc-working-capital-tax-names-5.csv` holds five of the years ADR 0134 moved, Amgen's 2017 and 2024, Booking's 2017 and Mastercard's 2017 and 2024: five agree outright.

`poc-other-figures-random-60.csv` holds 60 amounts of the eighteen figures other than working capital added that the brief defines, drawn at random, two at each of 30 companies among the ten years a gate reads, held against `data/poc/all-us-adr-0134/`: 58 agree outright and two by the second reading (Marathon Petroleum's interest expense of 2019, a net line filed under a tag for interest expense; Comcast's non-operating line of 2019, which no gate reads there). Seven balances were first given in the report that states the year's flows, which prints no balance sheet for the day, and were read again in the report the amount rests on.

`poc-working-capital-lending-names-5.csv` holds five of the years ADR 0135 moved, HP's 2021 and 2024, Rollins' 2019 and 2023 and Gen Digital's 2026, held against `data/poc/all-us-adr-0135/`: five agree outright.

`poc-working-capital-sold-receivables-2.csv` holds Archer-Daniels-Midland's 2018 and 2020 after ADR 0136, held against `data/poc/all-us-adr-0137/`: both agree. The reader said the 2018 amount with and without the line had reached it with its task, so only 2020 is a blind reading.

`poc-working-capital-random-third-60.csv` holds a third 60 company-years of working capital added drawn at random, two at each of 30 more companies, read under the rules of ADR 0133 to ADR 0137 and held against `data/poc/all-us-adr-0137/`: 59 agree outright and one by the second reading, a tax line Marsh & McLennan files as income taxes. The reader of Kraft Heinz said the amounts of 2017 had reached it with its task.

`poc-newest-period-random-60.csv` holds 60 amounts of the newest period drawn at random, three at each of 20 companies whose newest quarter is not a year end: two flows of the trailing twelve months and one of cash or debt on the newest balance sheet, held against `data/poc/all-us-adr-0137/`. Each reader had the newest quarterly report and the last yearly report, and worked a flow out as the year, plus the year to date, less the same months a year before. 58 agree outright and two by the second reading: MasTec's and S&P Global's interest expense, a line the statement prints net.

`poc-working-capital-tax-part-22.csv` holds the 22 company-years ADR 0129 moved at Intuit, Vertiv, Church & Dwight and W.W. Grainger that a gate reads, each read by a blind reader: 22 agree outright.

Since the author's answers of the same day, Liberty Media is not read by the trial (ADR 0116) and no gate is worked out for the three companies of the third file (ADR 0114). Their readings stay as what the pages print: two rows of the second file and the twelve of the third.

The readers' brief was changed once for these: its sentence on finance leases had said they are never borrowings, where ADR 0048 keeps them in a line that folds them in, and it now says what ADR 0110 says of liabilities held for sale.

## `poc2-short-term-debt-80.csv`, `poc2-kinds-18.csv`

The blind readings of the second trial's sample (ADR 0139), read on 2026-12-25 before any run of its agent, so that no reading can lean on a run. Each company was read by its own blind reader, a subagent of the session given the meaning of short-term debt, the kinds of company, and the printed pages of five reports written out as numbered lines of text, with no tag and no amount of a run.

`poc2-short-term-debt-80.csv` holds short-term debt on five days at each of the 16 companies: the newest quarter end, the newest and the oldest fiscal year-end of the ten years, and two quarter ends drawn at random (seed 20261225 plus the company's SEC number); at HP the year-end of its report in pages only, fiscal 2017, in place of the oldest. The columns are those of `poc-sample-30.csv`; `period` is `day`, and `expected` is `amount`, `none` (the company has no borrowing due within a year, which is zero) or `not_stated` (the report states nowhere how much is due within a year). 64 are amounts, 14 `none` and two `not_stated`. Where two readings can be defended the note gives the second with its amount: a line that joins debt with finance leases, a securitisation or a repurchase borrowing, a current portion printed before or after issuance costs.

`poc2-kinds-18.csv` holds the kind of each company and whether it is left out: `company`, `number`, `kind`, `left_out` (`yes` or `no`), `reason` with what the reader measured, `read_on`. The blind readers left out four of the 16: Deere and Ford for their lending arms, Northern Trust and Charles Schwab as a bank and a broker with a bank.

The file was `poc2-kinds-16.csv` until 2026-12-28. That day the author decided that a company with a genuine business stays (ADR 0142). Deere and Ford now read `no`, with the blind reader's reason kept behind the new one, and Caterpillar and Sempra were added on the author's word. These four rows are not blind.

Fifteen companies were read first, and their rows were committed as `poc2-short-term-debt-75.csv` and `poc2-kinds-15.csv` before any run of the agent on the sample. Charles Schwab's reports had been saved before the pages were, so there was no page to read. On the author's word of 2026-12-25 its pages were fetched from the SEC that day and added to its saved filings, and it was then read like the others, before the agent was run on it. The fifteen earlier readings are unchanged in the two files.

`pyvalue poc2 score --run NAME` holds the kinds of a run against `poc2-kinds-18.csv`. Since 2027-01-01 short-term debt is no figure of the second trial (ADR 0164): `poc2-short-term-debt-80.csv` stays as the record its runs were scored against, and no command reads it.

## `poc2-total-debt-90.csv`

The blind readings of total debt (ADR 0141), read on 2026-12-28 before any model was asked for it. Five days at each of 18 companies: at the 16 of the file above the same days and the same reports; at Caterpillar and Sempra the newest quarter end, the newest and the oldest fiscal year-end of the ten years, and two quarter ends drawn at random by the same seed. The columns are the same. 85 are amounts and five `none`.

Each company was read by its own blind reader, a subagent of the session given the meaning of total debt as the model is told it, how to read it, and the printed pages of the five reports as numbered lines of text, with no tag and no amount of a run. The readers of ADP and McDonald's ran on Claude Fable 5.2 and the other sixteen on Claude Opus: the first sixteen stopped at a usage limit before they had written a reading, and fresh readers took their place. PayPal's reader listed the names of the files the readings were written to, which its brief did not allow, and by its own word opened none.

41 notes give a second reading with its amount. The ones that change the amount most:

| Where | First reading | Second reading |
|---|---|---|
| Kroger, all five days | The two debt lines whole, finance leases folded in | The note's debt without leases, 6 to 16% less |
| Charles Schwab, 2026-09-30 | With 7,700 million of repurchase agreements inside a line of payables | The balance sheet's debt lines alone, 40,021 million |
| Northern Trust, all five days | With federal funds purchased and repurchase agreements | Without them |
| Amazon, 2025-12-31 and 2026-09-30 | Without "financing obligations" on buildings | With them, 8,158 and 9,726 million more |
| ADP, three days | With obligations under reverse repurchase agreements | Without them |
| Sempra, four days | With loans from affiliates it does not consolidate | Without them; 43,176 million at the end of 2025, the figure of ADR 0110 |

Amazon's five amounts were changed on 2026-12-28, after the first runs: the author decided that financing obligations are debt (ADR 0142). They were added from the same pages, 1,835 to 9,726 million a day; the blind amount and note stay in the note. The rows of Amazon are no longer blind, and the table's row on it is how it was read first. The pages of all 90 readings were searched for such obligations, and no other amount changes.

Held against `poc2-short-term-debt-80.csv`, total debt is below short-term debt on none of the 80 days both hold. `pyvalue poc2 score --run NAME` holds a run against this file.

## `poc2-cash-100.csv`

The blind readings of cash (ADR 0143), read on 2026-12-28 before any model was asked for it. Five days at each of 20 companies: at the 18 of the file above the same days and the same reports; at PACCAR and Insulet the newest quarter end, the newest and the oldest fiscal year-end of the ten years, and two quarter ends drawn at random by the same seed. The columns are the same. All 100 are amounts.

Seven blind readers, subagents of the session, read two or three companies each. They were given the meaning of cash as the model is told it and the printed pages of the reports as numbered lines of text, with no tag and no amount of a run. Code confirmed that each of the 243 amounts the readings add up stands on the line its reader named.

The notes give a second reading where another is fair. The ones that change the amount most:

| Where | First reading | Second reading |
|---|---|---|
| Caterpillar, all five days | Cash, with the securities the report calls available for operations; without those held mainly by its insurance arm | With every debt and equity security, 19 to 34% more |
| Northern Trust, all five days | The securities whole | Without those pledged, 27 to 40% less |
| Charles Schwab, all five days | With the securities held to maturity | Without them, or without those the notes call pledged |
| Coeur Mining, 2021-09-30 | Without shares in two mining companies | With them, 225 million against 85 |
| McDonald's, 2025-12-31 | Without an investment that hedges benefit plans | With it, 1,021 million against 774 |
| ADP, 2017-09-30 and 2026-09-30 | Without securities pledged under reverse repurchase agreements | With them, 5 to 6% more |
| Kroger, three days | The cash line alone | With securities only a table of fair values states, 7 to 32% more |
| PayPal, 2020-03-31 | Without its listed stakes in companies | With them, 11% more |
| Ford, 2022-06-30 | The line of marketable securities whole | Without its shares in Rivian, 5% less |

## `poc2-equity-110.csv`

The blind readings of equity (ADR 0144), read on 2026-12-28 before any model was asked for it. Five days at each of 22 companies: at the 20 of the file above the same days and the same reports; at Coherent and S&P Global the newest quarter end, the newest and the oldest fiscal year-end of the ten years, and two quarter ends drawn at random (seed 20261225 plus the company's SEC number). The columns are the same. All 110 are amounts, some below zero: HP on four days, McDonald's on four.

Four blind readers, subagents of the session, read five or six companies each. They were given the meaning of equity and the printed pages of the reports as numbered lines of text, with no tag and no amount of a run. One said that its context named companies with redeemable minority interests (Deere, Ford, Sempra); none had seen an amount. Code confirmed that each number the readings add up stands on the line its reader named, and that they add up.

Each reader took total assets less every liability printed as a check. It is the reading on 107 days, and within 2 million on three of McDonald's, which prints no total of its liabilities and rounds each line. No reader gave a second reading. A line between the liabilities and equity was counted at Deere (three days), Ford (one), Airbnb (the end of 2019), Sempra (three) and S&P Global (five). At Coherent none of the five days has an amount there: its preferred stock is read on none of them.

## `poc2-operating-profit-110.csv`

The blind readings of operating profit (ADR 0145), read on 2026-12-29 before any model was asked for it. Five periods at each of 22 companies: the newest quarter, the newest and the oldest fiscal year of the ten, and two quarters drawn at random (seed 20261225 plus the company's SEC number). The columns are the same, with `period` as `quarter` or `fiscal_year` and `first_day` filled. 66 are read from a printed operating line and 44 worked out from income before tax and interest. 15 of the quarters are fourth quarters, which no report prints: the year less its first nine months, from two reports.

Four blind readers, subagents of the session, read five or six companies each. They were given the meaning of operating profit with the author's rules, and the printed pages of the reports as numbered lines of text, with no tag and no amount of a run. Their context held the project's instructions and the index of its memory; none had seen an amount of these figures. Code confirmed that each number a reading adds up stands on the line its reader named, and that they add up.

A period is read from its own report. A later report may restate it, and a run reads the newest: Caterpillar's 2016 is 498 million on the page of its year and 1,162 after a change of pension accounting.

The note gives a second reading on 16 periods:

| Where | First reading | Second reading |
|---|---|---|
| Deere, three periods | Interest income of the business is stated only within a segment, so none is taken off | With it taken off, 1 to 6% less |
| Chevron, four periods | The segment note's interest income is after tax, so none is taken off | With it taken off, up to 1% less |
| Chevron, 2016 | Interest income of 145 million, which only management's discussion states, is taken off | Without that: -1,959 million for -2,104 |
| PACCAR, five periods | "Investment income" is taken off: it is what cash and securities earn | Left in, 1 to 10% more |
| Ford, 2016; Coherent, fiscal 2017; Coeur Mining, 2022-09-30 | Without an interest income stated outside the notes on the figure | With it, under 1% less |

## `poc2-pretax-income-120.csv`

The blind readings of pretax income (ADR 0146), read on 2026-12-29 before any model was asked for it. Five periods at each of 24 companies: the newest quarter, the newest and the oldest fiscal year of the ten, and two quarters drawn at random (seed 20261229 plus the company's SEC number, so not those of operating profit). The columns are those of `poc2-operating-profit-110.csv`.

Four blind readers, subagents of the session, read six companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. Their context held the project's instructions and the index of its memory. Code confirmed that each number a reading rests on stands on the line its reader named. Each reader also took the income tax off, with what the statement prints between, and came to the printed profit after tax on all 120.

A quarter no report prints is the year less its first nine months. Only Berkshire Hathaway's five have a second reading: the line before equity earnings, which the tax is not taken from. A period is read from its own report, so a later restatement shows as a difference: Coeur Mining's 2016.

## `poc2-income-tax-130.csv`

The blind readings of income tax (ADR 0148), read on 2026-12-29 before any model was asked for it. Five periods at each of 26 companies. At the 24 of pretax income they are the periods of `poc2-pretax-income-120.csv`, read in the same reports, so that both sides of the tax rate are read for the same periods. At Yum! Brands and Revolution Medicines they are the newest quarter, the newest and the oldest fiscal year of the ten, and two quarters drawn at random (seed 20261229 plus the company's SEC number). The columns are those of `poc2-operating-profit-110.csv`. An expense is above zero and a benefit below, whatever sign the page prints: 13 readings are below zero.

Four blind readers, subagents of the session, read six or seven companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. They were given the meaning of income tax with the author's rule that a period whose statement prints no tax line has a tax of zero. Their context held the project's instructions and the index of its memory. Code confirmed that each number a reading rests on stands on the line its reader named, in a page of the report named, and that the numbers add up to the amount. Each reader also took the tax off the income before tax, with what the statement prints between, and came to the printed profit after tax.

- 127 readings are amounts and three are `none`: Revolution Medicines' 2018, its first quarter of 2019 and its 2025, where the line prints a dash and the net loss is the loss before tax.
- 14 quarters are fourth quarters, which no report prints: the year less its first nine months, from two reports.
- No reading has a second reading.
- The blind readers of pretax income had each written down, as their own check, the tax they took off. At all 120 periods of the 24 companies the new reading is a number of that check.
- Two periods are not as a run can give them. Revolution Medicines' first quarter of 2019 is before its listing and is read in the column of the year before of a later quarterly report. Yum! Brands' quarter to 2016-09-03 is twelve weeks, as its report of the time prints it, with the business in China it later spun off.

## `poc2-revenue-140.csv`

The blind readings of revenue (ADR 0153), read on 2026-12-31 before any model was asked for it. Five periods at each of 28 companies. At the 26 of income tax they are the periods of `poc2-income-tax-130.csv`, read in the same reports, so that a margin has both its sides read for the same periods. At Altria and Blackstone they are the newest quarter, the newest and the oldest fiscal year of the ten, and two quarters: Blackstone's first quarter of 2020 is picked, and the other three are drawn (seed 20261231 plus the company's SEC number). The columns are those of `poc2-operating-profit-110.csv`.

Five blind readers, subagents of the session, read five or six companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. They were given the meaning of revenue with the author's rules of 2026-12-31, each on a made-up statement: the total the costs are taken off, an excise tax among the costs not taken off, the line after a deduction of the statement's own, and zero where no revenue line is printed. Their context held the project's instructions and the index of its memory. Code confirmed that each number a reading rests on stands on the line its reader named, in a page of the report named, and that the numbers add up to the amount. Each reader also wrote down the arithmetic that shows the line is the one the costs are taken off, with the printed numbers. About 660,000 tokens in all, not on the ledger.

- All 140 are amounts. One is below zero: Blackstone's first quarter of 2020, where investment losses stand inside the total of revenues. Two are zero: Revolution Medicines' 2025 and its fourth quarter of 2024, where the line "Total revenue" prints a dash.
- 15 quarters are fourth quarters, which no report prints: the year less its first nine months, from two reports. PulteGroup's fourth quarter of 2019 is read in the yearly report's table of quarterly results.
- PACCAR's five are two lines added: its statement prints its trucks and its financial services in two blocks, each with its own costs, and no line for the whole company's revenues. Each sum is a figure the same report prints elsewhere for the whole company.
- 17 have a second reading, which the rules do not call for: Chevron's five without its income from affiliates and its other income; Altria's five after the excise taxes; Berkshire Hathaway's 2025 and two quarters with the investment gains that its statement prints below its total of revenues; HCA Healthcare's two of 2016 and 2017 before the provision for doubtful accounts; Revolution Medicines' two as `none`.
- Four periods are not their report's own, and are read in the column a later report prints for comparison: Airbnb's 2019 and its first quarter of 2020, and Revolution Medicines' 2018 and its first quarter of 2019.
- A period is read from its own report. Yum! Brands' quarter to 2016-09-03 is twelve weeks, as its report of the time prints it, with the business in China it later spun off.

## `poc2-net-income-140.csv`

The blind readings of net income (ADR 0155), read on 2026-12-31 before any model was asked for it. Five periods at each of 28 companies: the periods of `poc2-revenue-140.csv`, read in the same reports. The columns are those of `poc2-operating-profit-110.csv`.

Five blind readers, subagents of the session, read five or six companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. They were given the meaning of net income with the author's rules of 2026-12-31, each on a made-up statement: the group's, before the part of the outside owners of subsidiaries is taken off; as printed, with a business sold or closed in it; before preferred dividends; and the one line where a statement prints one net income only. Each said that its context held the project's instructions, the index of its memory and the session's questions and answers on those rules, and no amount of a net income. Code confirmed that each number a reading rests on stands on the line its reader named, in a page of the report named, and that the numbers make the amount. Each reader also wrote down the arithmetic that shows the line is the last profit before an owner's part. About 740,000 tokens in all, not on the ledger.

- All 140 are amounts. 19 are below zero, at eleven companies.
- 15 quarters are fourth quarters, which no report prints: the year less its first nine months, from two reports. PulteGroup's fourth quarter of 2019 is read in the yearly report's table of quarterly results.
- No reading adds lines up: every statement prints a line for the whole group, or one net income only.
- At the twelve companies that print the outside owners' part, the reading is the line above it: Caterpillar's "Profit (loss) of consolidated and affiliated companies" and not its "Profit", Kroger's "Net earnings including noncontrolling interests".
- One has a second reading, Yum! Brands' 2016. The statement of its year prints one net income, 1,619 million, which is the reading. That line is after the 11 million of outside owners in the business in China it then spun off, which only a note states: the group's profit before any owner's part would be 1,630 million, and stands on no line.
- A period is read from its own report, so a later restatement shows as a difference. Four periods are not their report's own, as for revenue: Airbnb's 2019 and its first quarter of 2020, and Revolution Medicines' 2018 and its first quarter of 2019.

## `poc2-operating-cash-flow-150.csv`

The blind readings of operating cash flow (ADR 0157), read on 2026-12-31 before any model was asked for it. Five periods at each of 30 companies. At the 28 of net income they are the periods of `poc2-net-income-140.csv`. At T-Mobile and Archer-Daniels-Midland they are the newest quarter, the newest and the oldest fiscal year of the ten, a fiscal year picked because the company collected on receivables it sold in it (2021 and 2019), and one quarter drawn among those of 2019 to 2024 outside that year (seed 20261231 plus the company's SEC number). The columns are those of `poc2-operating-profit-110.csv`.

Five blind readers, subagents of the session, read six companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. They were given the meaning of operating cash flow with the author's rules, each on a made-up statement: as printed, with the operating cash of discontinued operations in it; the one total where a statement prints one; what a company collects on receivables it sold added, and what it pays into them taken off; and a quarter after the first as one year to date less the one before, each read in its own report. Each said that its context held the made-up examples and, without an amount, which companies have a line for sold receivables, and no amount of an operating cash flow or of such collections. Code confirmed that each number a reading rests on stands on the line its reader named, in a page of the report named, and that the numbers make the amount. About 865,000 tokens in all, not on the ledger.

- All 150 are amounts: 62 fiscal years and 88 quarters. 11 are below zero, at eight companies.
- 68 quarters are worked out: a cash-flow statement states the year to date, so a quarter after the first is one year to date less the one before, from two reports. The other 20 are first quarters.
- Three readings add the lines for sold receivables: T-Mobile's 2021 (13,917 million printed and 4,131 collected) and its fourth quarter of 2019, and Archer-Daniels-Midland's 2019 (5,452 used as printed, 13,079 collected, 5,398 paid in). T-Mobile's 2016 is read in its own report, which prints the collections inside the operating cash and no line under investing.
- Two add discontinued operations that a statement prints apart: S&P Global's third quarter of 2026 (3,661 and 371 for the nine months) and Yum! Brands' 2016 (1,204 and 829).
- The readers saw lines under investing that look alike and are a company's own lending, and counted none: collections of finance receivables and loans at Deere, Ford, PACCAR, Caterpillar, Berkshire Hathaway, PayPal and Intuit, and Altria's proceeds from finance assets. Insulet's proceeds from a secured borrowing are a borrowing.
- Three have a second reading. McDonald's third quarter of 2026 is 3,032 million as the difference and 3,031 in the quarter's own column. Yum! Brands' 2016 is 1,204 for the continuing business alone, whose sections the statement adds its change in cash up from. Archer-Daniels-Midland's 2019 is 5,452 used, as printed, without the two lines under investing.
- A period is read from its own report, so a later restatement shows as a difference. Four periods are not their report's own, as for net income: Airbnb's 2019 and its first quarter of 2020, and Revolution Medicines' 2018 and its first quarter of 2019.

## `poc2-depreciation-amortisation-192.csv`

The blind readings of depreciation and amortisation (ADR 0159), read on 2026-12-31 before any model was asked for it. Six periods at each of 32 companies. Five are those of `poc2-operating-cash-flow-150.csv` at its 30 companies; at CME Group and Netflix they are the newest quarter, the newest and the oldest fiscal year of the ten, a fiscal year picked in the middle (2019 and 2020), and one quarter drawn among the others (seed 20261231 plus the company's SEC number). The sixth is the newest twelve months, the period gate 8 reads: the newest fiscal year in the yearly report, plus this year to date, less last year's to date, the last two read in two columns of the newest quarterly report; at Deere and HP, whose newest report is a yearly one, it is that fiscal year. No twelve months had been read blind before (ADR 0158). The columns are those of `poc2-operating-profit-110.csv`, and `period` is `twelve_months` for the sixth.

Eight blind readers, subagents of the session, read four companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. They were given the meaning of the figure with the author's rule, each on a made-up statement: the depreciation of property and the amortisation of intangible assets that the cash-flow statement adds back; every line of it, also a second line beside one that already says "and amortization"; a line that holds more read whole; and no amortisation of contract costs, debt costs, investments, lease assets or content printed as a line of its own. Where a cash-flow statement prints no line of the figure the reading is `not_stated`, with what a note states as the second reading: four are so, Airbnb's three from fiscal 2025 on and Ford's fourth quarter of 2016. Code confirmed that each number a reading rests on stands on the line its reader named, in a page of the report named, and that the numbers make the amount. About 908,000 tokens in all, not on the ledger.

**Four readings were not blind.** A reader started in the session is shown the questions the session put to the author, and those of that day held real amounts: the newest fiscal year of CME Group (223 and 108), Netflix (333 beside 16,422 of content), ADP (586) and CoStar Group (263). Each reader wrote down what its context held before it opened a page: every one named CME Group's and Netflix's amounts, and the readers of ADP and CoStar Group said they had seen none of theirs. The four readings are those companies' newest fiscal years; each number of them stands on the page line named, as every other does.

## `poc2-interest-expense-138.csv`

The blind readings of interest expense (ADR 0161), read on 2026-12-31 before any model was asked for it. Six periods at each of 23 companies. At the 22 gate 8 is worked out on, five are those of `poc2-operating-cash-flow-150.csv` and the sixth is the newest twelve months of `poc2-depreciation-amortisation-192.csv`, the period gate 9 reads. At Apple they are the newest quarter, the newest and the oldest fiscal year of the ten, two quarters drawn at random (seed 20261231 plus the company's SEC number), and the newest twelve months, which are its fiscal year 2026. The columns are those of `poc2-operating-profit-110.csv`, and `period` is `twelve_months` for the sixth. An expense is above zero, whatever sign the page prints.

Six blind readers, subagents of the session, read three or four companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. They were given the meaning of the figure, each rule on a made-up statement: the interest expense the income statement prints, with the interest income not taken off; a net line the statement calls an expense read whole; a lending arm's interest added; a line that joins interest with other income and expenses never read, and a note's interest expense in its place; `none` for a company without borrowings and `not_stated` for one that owes money and prints no interest. A fourth quarter is the year less the nine months, from two reports, and the twelve months are the newest fiscal year plus this year to date less last year's. Each reader wrote down what its context held before it opened a page: none held an amount of the figure from the session. The session's question to the author, which held no amount, had reached Apple's reader: that Apple owes money and prints no interest line. Each also wrote down what it knew of the company without any file: which line it prints and, for about half, a rough size; Intuit's reader a loose recollection of its fiscal 2017. Code confirmed that each number a reading rests on stands on the line its reader named, in a page of a report of the period, and that the numbers make the amount. About 959,000 tokens in all, not on the ledger.

- 129 are amounts, two are `none` and seven `not_stated`: 46 fiscal years, 69 quarters and 23 newest twelve months. 30 are made of numbers from two reports: 11 fourth quarters and 19 twelve months.
- **`not_stated`, seven.** Apple's fiscal year 2026, its fourth quarter and its twelve months: the reports print no interest expense on a statement or in a note, and the balance sheets show commercial paper and term debt. Airbnb's 2025, its fourth quarter of 2024 and its twelve months: its reports for 2024 and 2025 print "Other (income) expense, net" alone, and the debt note calls the interest immaterial. Monster Beverage's first quarter of 2019: a note says a credit line was drawn, inside accounts payable, and no interest on it is stated.
- **`none`, two.** Monster Beverage's 2016 and PayPal's 2016: no interest expense anywhere in the report, and no borrowed money on the balance sheet. PayPal's is a close call, which its reader said: the text says the interest on what funds its loans is inside transaction expense and not material.
- **Read in a note**, because the income statement prints no interest expense of its own: all of HP ("Interest expense on borrowings", in the note on "Interest and other, net"), PulteGroup and PayPal's five amounts, Apple's three, and five of CoStar Group's: three where its newer statements print a net line named as an income, and two where its older ones print "Interest and other expense", read from the debt note's sentence, with the statement's line as the second reading. Monster Beverage's four amounts are from sentences of the management discussion, to a tenth of a million.
- **Two lines added**, ten readings: Caterpillar's six, the interest of Financial Products among its costs and the rest further down; and four of Ford's, where a note of the report states Ford Credit's interest alone. Ford's fourth quarters of 2016 and 2024 are the company's line alone: the third-quarter reports state no nine months of Ford Credit's interest. So Ford's six are on two bases.
- **One is below zero**: Airbnb's first quarter of 2020, where the line is printed as a credit, which the column's own arithmetic bears out. The figure cannot be below zero, so a run has no amount there.
- **A net line called an expense is read whole**: S&P Global's "Interest expense, net", Kroger's "Net interest expense", Insulet's of 2021. Coeur Mining's is net of capitalised interest.
- **Not added, and said so**: PACCAR's line of the truck business, "Interest and other expense, net", a joined line of a business with no borrowed money on the balance sheet; PulteGroup's interest charged through its cost of revenues and the interest inside its financial services' expenses; Intuit's secured credit facilities, which no line states apart.
- 64 have a second reading: mostly the statement's line without a lending arm, a note's figure before interest income, or the joined line.

## `poc2-cost-of-revenue-180.csv`

The blind readings of cost of revenue (ADR 0165), read on 2027-01-01 before any model was asked for it. Six periods at each of 30 companies. At the 28 of revenue, five are those of `poc2-revenue-140.csv`, so that the revenue and the cost taken off it are read for the same periods, and the sixth is the newest twelve months of `poc2-depreciation-amortisation-192.csv`, the period gate 3 reads. At UnitedHealth and FedEx they are the newest quarter, the newest and the oldest fiscal year of the ten, two quarters drawn at random (seed 20270101 plus the company's SEC number), and the newest twelve months. The columns are those of `poc2-operating-profit-110.csv`. `expected` is `amount` or `none`. Here `none` is never a cost of zero: no cost of revenue can be read, the gates read the operating margin, and the note says which of four reasons holds.

Six blind readers, subagents of the session, read five companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. They were given the meaning of the figure as the model is told it, each rule on a made-up statement, and the four reasons for `none`. Each wrote down what its context held before it opened a page: none held an amount of the figure. All six had been shown the session's three questions to the author, which hold made-up numbers only and say that UnitedHealth is a health insurer, that FedEx lists its costs by their nature, and that those two kinds of company passed the gross-margin gate wrongly in the first trial. The index of the project's memory told Altria's reader that excise taxes are not taken off its revenue. Each also wrote down what it knew of the company without any file: Yum! Brands' reader remembered a gross margin near 50% from data sites. Two readers listed the folder the readings were written to and saw the names of other readers' files; by their own word they opened none. Code confirmed that each of the 324 numbers the readings rest on stands on the line its reader named, in a page of a report of the period, and that the numbers make the amount. About 1,060,000 tokens in all, not on the ledger.

- 140 are amounts and 40 `none`: 60 fiscal years, 90 quarters and 30 newest twelve months. 34 are made of numbers from two reports: 13 fourth quarters and 21 twelve months. 59 add two or more lines.
- **`none`, 40.** Sempra's six, a utility. HCA Healthcare's and FedEx's, whose costs are listed by their nature with the larger part left out. Berkshire Hathaway's, a group whose railroad, utilities and energy businesses make 13% to 18% of its revenues. Blackstone's and S&P Global's, and four of Revolution Medicines', which sell nothing at a cost.
- **A company may change.** Revolution Medicines' third quarter of 2026 prints product revenue and a "Cost of sales" for the first time: that quarter and the twelve months are amounts. HP's older statements print "Cost of revenue" and no gross profit; its newest print both.
- **Two lines or more added**: UnitedHealth's medical costs and cost of products sold; Altria's cost of sales and excise taxes above its gross profit; Caterpillar's cost of goods sold and the interest of Financial Products; PACCAR's cost of sales and the interest of its financial services; PayPal's, McDonald's, Yum! Brands', Chevron's, Intuit's and PulteGroup's lines printed one by one.
- **A lending arm's interest that only a note states is left out**, with it as the second reading: Deere, whose statement prints one interest line for the whole company, and Ford, whose statement prints all of Ford Credit's expenses on one line.
- **Close calls, each with its second reading.** S&P Global is read as `none`, with "Operating-related expenses" as the second reading: the first trial read that line, and ADR 0083 names S&P Global among the companies that keep a gross margin. FedEx's `none` holds only with its line "Other" among the lines left out: the salaries alone are smaller than the four lines that are wholly a cost. PACCAR is read without its financial services' "Depreciation and other expenses", which its own discussion shows to be the cost of its lease and rental revenue: 3% to 5% more. Yum! Brands is read with all three of its expense lines; its company restaurant expenses alone are a little over half of that since 2020. McDonald's is read with the occupancy expenses of its franchised restaurants. Kroger is its merchandise costs alone, without rent.
- **Two bases in one reading.** FedEx moved its fiscal year end to 31 December and spun off its freight business on 1 June 2026: its twelve months add a year with the business to quarters without it. Kimberly-Clark's 2025, its third quarter of 2026 and its twelve months are of its continuing operations. Yum! Brands' third quarter of 2016 holds its business in China, and its yearly report of 2016 does not.
- 118 have a second reading.

`pyvalue poc2 score --run NAME` holds a run against this file. A reading of `none` agrees with a period the run answers 'none'.

## `poc2-share-count-175.csv`, `poc2-share-splits-35.csv`

The blind readings of the share count, the average diluted count (ADR 0168), read on 2027-01-01 before any model was asked for it. Five periods at each of 35 companies: the newest fiscal year, the fifth before it, which are the two ends a growth over five years reads, two more fiscal years and one quarter, drawn at random (seed 20270101 plus the company's SEC number) among the quarters some report states an average for. Each is read from the newest report that states an average number of shares for the very period, which code told by the periods of the report's share facts and not by any count. The columns are those of `poc2-operating-profit-110.csv`. `expected` is `amount` in all 175: 140 fiscal years and 35 quarters.

Seven blind readers, subagents of the session, read five companies each, from the printed pages as numbered lines of text, with no tag and no amount of a run. They were given the meaning of the figure as the model is told it and each rule on a made-up statement. Each wrote down what its context held before it opened a page: the session's questions to the author, which hold one made-up example of 100, 99 and 104 shares and no company's count, the project's instructions, the index of its memory and a list of changed files. None held a number of shares or a split of a company. Each also wrote down what it remembered of its companies without any file: rough counts, and most of the splits, but not Monster Beverage's of 2026. Code confirmed that each of the 175 numbers stands on the line its reader named, in the report of the period. About 1,250,000 tokens in all, not on the ledger.

- **`amount` is the count on today's basis.** The reader wrote the number as the page prints it and the page's scale; the note holds both. Each reader also listed the splits its companies' pages state, which are in `poc2-share-splits-35.csv` with the line that states each. A count read from a report filed before a split took effect is multiplied by the split's ratio: 14 readings, at Monster Beverage, Sempra, Netflix, Amazon and PACCAR. The note says by what.
- **The splits, 13 at ten companies.** Nine took effect inside the ten years the reports cover, at seven companies: Amazon 20 for 1 (2022), Apple 4 for 1 (2020), CoStar Group 10 for 1 (2021), Netflix 10 for 1 (2025), PACCAR 3 for 2 as a dividend of 50% in shares (2023), Sempra 2 for 1 (2023), and Monster Beverage 3 for 1 (2016), 2 for 1 (2023) and 2 for 1 (2026), the last stated only by the quarterly report of November 2026. Four more need no factor, since every report read was filed after them: Kroger's and Netflix's of 2015, Airbnb's of October 2020 and Revolution Medicines' reverse split of February 2020, both before the company's listing. The other 25 companies have a row that says what was searched. A spin-off is no split: HP's of 2015, S&P Global's and FedEx's of 2026, Yum! Brands' of 2016.
- **Where the count stands.** On the income statement at most companies. In the note on earnings per share alone at Altria, Kimberly-Clark, FedEx, Yum! Brands, Coeur Mining, Coherent and Chevron, whose income statements print the amounts per share only. Two quarters are read from the table of quarterly results of a yearly report: Kroger's first of 2018 and Amazon's second of 2018.
- **A period of loss** prints one number for the basic and the diluted average, or one line for both: Airbnb's 2019 and 2020, Ford's 2020 and 2025, Caterpillar's 2016, Chevron's 2020, Amazon's 2022, Coeur Mining's 2022, Insulet's 2016, Coherent's 2020, every period of Revolution Medicines, and T-Mobile's second quarter of 2020.
- **The scale of the shares is not that of the money** at Chevron's second quarter of 2018 (thousands beside millions of dollars), at Coherent (thousands under a head of "$000") and at Insulet's third quarter of 2019 (whole shares under a head of "in millions").
- **Six have a second reading that is another number.** Berkshire Hathaway prints no basic or diluted count, and one average in two units: the reading is its "Average equivalent Class A shares outstanding" in each of its five periods, and the Class B equivalent, 1,500 times as many, is the second. Archer-Daniels-Midland's 2020 is 565 million in the report read, of February 2023, and 563 in the year's own report, with the same earnings and the same earnings per share in both. Sixteen more name a second place of the same report where the same number stands. Two lines the readers left are named in their notes: Revolution Medicines' average before its unvested shares are taken off, and the adjusted count of Ford's management discussion in its two years of loss.
- **Blackstone's count** leaves out 450 to 525 million partnership units, which its notes list as antidilutive in every period read.

`pyvalue poc2 score --run NAME` holds a run against `poc2-share-count-175.csv`.
