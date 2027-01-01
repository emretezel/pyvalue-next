# The second proof of concept

- Status: phase 1 is built and was run on the sample of 16 on 2026-12-25 and 2026-12-26. What the runs found is below. The faults the runs showed in the exchange between agent and code were mended the same day (ADR 0140), and the sample run twice more: see "The exchange mended". Whether it is good enough to build on is the author's verdict, which is open. The decisions are in [ADR 0138](adr/0138-a-second-trial-the-agent-derives-every-figure.md) and [ADR 0139](adr/0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md); the phases and their status are kept in ADR 0139. The answer form, the tools and the doubts were changed after those runs, by [ADR 0140](adr/0140-in-the-second-trial-a-sum-is-a-sum-a-day-has-one-line-and-parts-are-shown.md); the tables of this file describe them as they are now.
- A second figure, total debt, was planned on 2026-12-27 ([ADR 0141](adr/0141-the-second-trial-reads-total-debt-asked-directly-on-a-shorter-exchange.md)): asked directly in a conversation of its own, on 18 companies, after the exchange between agent and code is made shorter. All its steps are done: total debt agrees with 87 and 89 of 90 blind readings in two runs of 18 companies. See "The second figure: total debt" at the end.
- On 2026-12-28 the author decided that a company with a genuine business stays in the screen, and that financing obligations are debt ([ADR 0142](adr/0142-a-genuine-business-stays-and-financing-obligations-are-debt.md)). See "Genuine businesses stay, and financing obligations are debt". What this file says before of Deere, Ford, Caterpillar and Sempra being left out is how the runs before that decision went.
- A third figure, cash, was planned the same day ([ADR 0143](adr/0143-the-second-trial-reads-cash-asked-directly-on-the-shortest-exchange.md)): cash, short-term investments and long-term marketable securities as one figure, on 20 companies. All its steps are done: cash agrees with 91 and 92 of 100 blind readings in two runs of 20 companies, at two cents a company. See "The third figure: cash" at the end.
- A fourth figure, equity, was planned the same day ([ADR 0144](adr/0144-the-second-trial-reads-equity-asked-directly-and-checked-by-the-balance.md)): all that belongs to owners, on 22 companies. All its steps are done: equity agrees with all 110 blind readings in two runs, at a third of a cent a company. With debt and cash it completes invested capital. See "The fourth figure: equity" at the end.
- A fifth figure, operating profit, was planned the same day ([ADR 0145](adr/0145-the-second-trial-reads-operating-profit-asked-directly-by-quarter.md)): the trial's first figure of a period, by quarter and by fiscal year, on 22 companies. All its steps are done: in the last run it agrees with 97 of the 99 blind readings that could be compared, and the other two are no errors of reading, at three cents a company. See "The fifth figure: operating profit" at the end.
- A sixth figure, pretax income, was built and run on 2026-12-29 ([ADR 0146](adr/0146-the-second-trial-reads-pretax-income-the-line-the-tax-is-taken-from.md)): the line the income tax is taken from, on 24 companies. It agrees with 115 of 120 blind readings, and none of the other five is an error of reading, at one cent a company. See "The sixth figure: pretax income" at the end.
- Two faults that pretax income left open were mended the same day ([ADR 0147](adr/0147-a-quarter-worked-out-of-two-reports-is-on-one-basis.md)): operating profit worked out from pretax income is held to the line the tax is taken from, and a quarter worked out of a restated amount and one that never was restated is taken as first reported, with the newest twelve months. See "After pretax income: one basis for a quarter" at the end.
- A seventh figure, income tax, was built and run on 2026-12-29 ([ADR 0148](adr/0148-the-second-trial-reads-income-tax-the-line-taken-off-pretax-income.md)): the line the income statement takes off its pretax income, on 26 companies. It agrees with 122 of 130 blind readings, and none of the other eight is an error of reading, at a quarter of a cent a company. With it the trial reads all six figures of the first gate. See "The seventh figure: income tax" at the end.
- The tax rate was decided, built and measured on 2026-12-29 ([ADR 0149](adr/0149-the-second-trial-works-out-the-tax-rate-and-a-year-may-have-none.md)): code divides the income tax of a fiscal year by its pretax income, and a year with a loss before tax, a tax below zero or a rate above 50% has no rate. No request was made. Of the 237 fiscal years of the 24 companies, 190 have a rate. See "The tax rate" at the end.
- Gates 1, 2 and 13, which read the return on capital, were decided and built on 2026-12-29 and measured on 2026-12-30 ([ADR 0150](adr/0150-the-second-trial-works-out-gates-1-2-and-13.md)): code joins the six figures of six saved runs and works the gates out. No request was made. Of the 16 companies that have all six figures, six pass all three. The six companies that missed a balance were run the same day (USD 0.28): HCA Healthcare passes all three and the other five do not. See "The first gates: 1, 2 and 13" at the end.
- On 2026-12-30 the author decided that a conversation opens with every unique tag of the company's reports, the same list for every figure, above which today's table of amounts by day stays ([ADR 0151](adr/0151-a-conversation-opens-with-every-unique-tag-of-the-companys-reports.md)). Its code was built the same day, with no request: every opening ends with the list, and each figure's words are a version higher. It was checked with no request the same day: every tag an agent ever named is in its company's list, every saved answer is judged as before, the largest request fits the model's window, and one pass of the six figures is priced at USD 10.62 against 4.18. The pass was run the same day for USD 9.62: the six figures are read as well as before, on equity, pretax income and income tax to the day, and no gate verdict changed. McDonald's total debt was first lost to a fault of the conversation's code, a kept answer replaced by an empty second answer of the same reply, which was mended the same day. See "Every tag in the opening" at the end.
- On 2026-12-30 the author decided that each figure is of one of two kinds, one that cannot be below zero and one that can, and that a figure of the first kind is never kept below zero ([ADR 0152](adr/0152-a-figure-that-cannot-be-below-zero-is-never-kept-below-zero.md)). Debt and cash are of the first kind; equity, operating profit, pretax income and income tax of the second. Code refuses an answer that gives debt or cash below zero and doubts a line a report states below zero, and the agent settles the sign. Measured with no request: no day of 14,013 is below zero, and one line is stated below zero on two days, McDonald's cash of businesses held for sale, where the agent turned the sign itself. Its code was built the same day and every saved answer judged again with it, with no request: "A figure that cannot be below zero" below. No answer is refused, and McDonald's on cash has the new doubt in each of its six runs. McDonald's was asked again on cash the same day, and its answer is kept with a reason under the doubt.
- An eighth figure, revenue, was planned, built and run on 2026-12-31 ([ADR 0153](adr/0153-the-second-trial-reads-revenue-the-total-the-costs-are-taken-off.md)): the total the income statement takes its costs off, as printed, on 28 companies. The author chose that a lending arm's income and other income inside that total stay in it, and that an excise tax printed among the costs is not taken off. It agrees with 133 of 140 blind readings in two runs, and none of the other seven is an error of reading, at three cents a company. See "The eighth figure: revenue" at the end.
- Gate 5, the lowest operating margin of seven fiscal years, was planned, built and measured on 2026-12-31 ([ADR 0154](adr/0154-the-second-trial-works-out-gate-5.md)): code divides the operating profit of a fiscal year by its revenue, from two saved runs, and a year whose revenue is zero or below fails the gate. No request was made. Of the 22 companies that have both figures, 13 pass, and six pass gates 1, 2, 5 and 13: Amazon, which passes the other three, fails on its margin of 2022. See "Gate 5: the lowest operating margin" at the end.
- A ninth figure, net income, was planned, built and run on 2026-12-31 ([ADR 0155](adr/0155-the-second-trial-reads-net-income-the-groups-as-printed.md)): the last profit of the income statement before a part of it is taken off for an owner, on the 28 companies of revenue. The author chose the group's net income, with the part of the outside owners of subsidiaries in it, as printed, with a business sold or closed in it, and one pass in place of two runs held against each other. It agrees with 135 of 140 blind readings, and the other five are quarters that cannot be compared, at a cent and a half a company. Gate 10 reads it alone. See "The ninth figure: net income" near the end.
- Gate 10, no loss in ten fiscal years, was planned, built and measured on 2026-12-31 ([ADR 0156](adr/0156-the-second-trial-works-out-gate-10.md)): code reads the fiscal years of one saved run of net income. The author chose that a company with fewer than ten fiscal years has no verdict, also where one of its years is a loss. No request was made. Of the 28 companies, 17 pass, 9 fail and 2 are too young, and the six that pass gates 1, 2, 5 and 13 pass it too. See "Gate 10: no loss in ten years" at the end.
- A tenth figure, operating cash flow, was planned, built and run on 2026-12-31 ([ADR 0157](adr/0157-the-second-trial-reads-operating-cash-flow-as-printed.md)): the net cash of the operating activities, the first figure on the cash-flow statement, on 30 companies: those of net income, and T-Mobile and Archer-Daniels-Midland. The author chose it as printed, with a business sold or closed in it, and the two companies added, which collect on receivables they sold: that cash counts as operating cash (ADR 0137), and code adds it. It agrees with 137 of 150 blind readings; four differ by a later restatement and nine are quarters that cannot be compared, at two and a half cents a company. Gates 6 and 7, which divide it by net income, are not worked out yet. See "The tenth figure: operating cash flow" at the end.
- Gates 6 and 7, whether profits arrive as cash, were planned, built and measured on 2026-12-31 ([ADR 0158](adr/0158-the-second-trial-works-out-gates-6-and-7.md)): code divides the operating cash flow of a period by its net income, from two saved runs, for the newest twelve months and for ten fiscal years. The author chose that twelve months without a profit fail gate 6, and that net income is read for T-Mobile and Archer-Daniels-Midland too: two conversations, two cents. Of the 30 companies, 22 pass gate 6 and 25 gate 7, and the six that pass gates 1, 2, 5, 10 and 13 pass both. See "Gates 6 and 7: cash conversion" at the end.
- An eleventh figure, depreciation and amortisation, was planned, built and run on 2026-12-31 ([ADR 0159](adr/0159-the-second-trial-reads-depreciation-and-amortisation.md)): what the cash-flow statement adds back for the wear of property and for intangible assets, on 32 companies: those of operating cash flow, and CME Group and Netflix. The author chose that the amortisation of contract costs, of debt costs and of the like is not in it. It is the first figure of a period that cannot be below zero. It agrees with 182 of 192 blind readings, 30 of them newest twelve months, which were read blind for the first time; six differ, none by a line misread, and four are quarters that cannot be compared, at five cents a company. One answer of 32 is refused. Gate 8, which reads it, is not worked out yet. See "The eleventh figure: depreciation and amortisation" at the end.
- Gate 8, the leverage, was planned, built and measured on 2026-12-31 ([ADR 0160](adr/0160-the-second-trial-works-out-gate-8.md)): code holds the total debt less the cash on the last day of the newest twelve months against their operating profit plus their depreciation and amortisation, from four saved runs. The author chose that a company whose cash is at or above its debt passes whatever it earns, and that the gate is worked out on the 22 companies that have all four figures, with no conversation. Of the 22, 17 pass and 5 fail. Of the six that pass gates 1, 2, 5, 6, 7, 10 and 13, four pass it: McDonald's fails at 2.52 against a limit of 2.5, and HCA Healthcare at 3.11. See "Gate 8: leverage" at the end.
- A twelfth figure, interest expense, was planned, built and run on 2026-12-31 ([ADR 0161](adr/0161-the-second-trial-reads-interest-expense.md)): the interest a company's income statement prints on what it borrowed, on 23 companies: the 22 gate 8 is worked out on, and Apple. The author chose the 23. Interest income is not taken off, a net line the statement calls an expense is read whole, a lending arm's interest is the company's, and a company that owes money and prints no interest has no amount, never zero. It agrees with 126 of 138 blind readings, 20 of them newest twelve months, and with all 30 of the five companies drawn; six differ, four of them at Monster Beverage, whose interest only sentences of the management discussion state, at four cents a company without the three costliest. Two answers of 23 are refused. Gate 9, which reads it, is not worked out yet. See "The twelfth figure: interest expense" at the end.
- Since 2027-01-01 nothing code works out reads a figure whose answer was not kept ([ADR 0162](adr/0162-a-gate-reads-no-figure-of-an-answer-that-was-not-kept.md), the author's word: "no gate should use any refused figure"). Three answers in the runs the gates read are refused, and none of the eight gates built before rested on one: their rows are the same. See "No gate reads a refused figure" at the end.
- Gate 9, the debt service, was planned, built and measured on 2027-01-01 ([ADR 0163](adr/0163-the-second-trial-works-out-gate-9.md)): code holds the operating profit of the newest twelve months against their interest expense, at least 6, and a company whose leverage is at most 1.5, or that has no net debt, passes without its interest being read. No request was made. Of the 22 companies gate 8 is worked out on, 18 pass, three fail and Ford is not worked out, its interest refused; the four that pass the eight gates built before pass gate 9 too. See "Gate 9: debt service" at the end.
- On 2027-01-01 the author had short-term debt, the figure the trial began with, taken out ([ADR 0164](adr/0164-short-term-debt-is-taken-out-of-the-second-trial.md)): no gate reads it. Its description is deleted with what the code held for it alone, and eleven figures remain. No request was made, and the words of the other figures are the same bytes. The sections from "What it does" to "What is not built" describe that figure, its tables and its runs as they were. See "Short-term debt taken out" at the end.
- A thirteenth figure, cost of revenue, was planned, built and run on 2027-01-01 ([ADR 0165](adr/0165-the-second-trial-reads-cost-of-revenue.md)): what the gross profit of gates 3 and 4 is the revenue less, on 30 companies. The author chose that a lending arm's interest is in it where the statement prints it on a line of its own, and that a utility has none. 'none' is never a cost of zero. See "The thirteenth figure: cost of revenue" at the end.
- On 2027-01-01 the author decided that a franchisor's expenses of its franchise business, and the advertising it pays from its franchisees' contributions, are a cost of revenue ([ADR 0166](adr/0166-a-franchisors-franchise-and-advertising-expenses-are-a-cost-of-revenue.md)). Code refuses an answer without them, and Yum! Brands was asked again. See "A franchisor's cost of revenue" at the end.
- Gates 3 and 4, the gross margin and its steadiness, were planned, built and measured on 2027-01-01 ([ADR 0167](adr/0167-the-second-trial-works-out-gates-3-and-4.md)): code takes the cost of revenue off the revenue, from three saved runs, and reads the operating margin where the answer on the cost is 'none'. The author chose that Intuit is asked first and nobody else. Of the 30 companies, 15 pass gate 3 and 22 pass gate 4; four pass all eleven gates. See "Gates 3 and 4: the gross margin" at the end.
- A fourteenth figure, the share count, was planned, built and run on 2027-01-01 ([ADR 0168](adr/0168-the-second-trial-reads-the-share-count-the-average-diluted.md)): the average diluted count a report states, on all 35 companies the trial has read a figure for. The author chose that count over the cover page's and the balance sheet's, and that the agent names its line, where Claude had recommended that code read the standard tags. It is the one figure that is no amount of money, and is never added or subtracted. The counts of a company's reports are put on one basis by code, after a split and where a report states them off in scale ([ADR 0169](adr/0169-share-counts-of-a-companys-reports-are-put-on-one-basis.md)). It agrees with 175 of 175 blind readings, at half a cent a company. See "The fourteenth figure: the share count" at the end.
- Gate 11, the growth of the share count, was planned, built and measured on 2027-01-01 ([ADR 0170](adr/0170-the-second-trial-works-out-gate-11.md)): code holds the share count of the newest fiscal year against that of the fifth before it, at most 1% a year. The author chose the fiscal years over the newest quarter against the same quarter five years before. No request was made. Of the 35 companies, 25 pass and ten fail; the four that pass the eleven gates built before pass gate 11 too. See "Gate 11: the growth of the share count" at the end.
- This file is the record of what was built, run and found, as `docs/poc-agent.md` is for the first trial.

## What it does

Short-term debt was taken out on 2027-01-01 (ADR 0164). This section and those up to "What is not built" are the record of the trial's first phase, which read that figure: its conversation, its doubts and its runs as they were.

For one company the code holds two conversations with a model.

| Conversation | The question | The answer | What code does with it |
|---|---|---|---|
| The kind of company | Does debt plus equity less cash say how much capital this business uses? | One of five kinds, whether the company is left out, a reason, and a line as evidence | Checks that the answer is consistent and that the evidence is where the agent says |
| Short-term debt | Which lines is it read from, on every balance-sheet day of ten fiscal years? | Lines, each read as a sum, as all together, or as "none"; numbers quoted from a page; days no report states; a reason for each doubt | Reads the amounts, raises its doubts, and keeps the answer where nothing refuses it and every doubt has a reason |

The agent types no amount (ADR 0070). A saved answer is judged again by code on every later run, with no request.

How a line is read (ADR 0140):

| | What it means |
|---|---|
| `sum` | Whichever of the tags a report states, added up, also where a tag is named for a part of the company. So one line holds every tag a line has had, and every spelling of its parts |
| `all` | The tags are only together the figure |
| `none` | The company has no short-term debt in these days: zero |
| One day, one line | No two lines may hold for the same day. An answer whose lines share a day is refused, with the lines and the days named |
| Which report | A day is read from one report: of those that state the most of the tags named, the newest |

## What the agent is shown

| View | Where | What it answers |
|---|---|---|
| The reports | Opening words | Which reports there are, tagged or in pages only |
| The lines under current liabilities, on every wanted day | Opening words, `show_lines_over_time` | Where a tag starts and stops; whether two tags are one line under two names. Asked for a tag, the tool shows the parts of the company it is stated for as well |
| The lines that can be the figure: those a balance sheet prints outside its assets and its equity, and those of the notes whose name speaks of borrowing | Opening words | What the figure can be read from. The opening counted the lines it leaves out (ADR 0141) until ADR 0151 put every tag below it |
| Every tag of the company's reports, each once: its balance sheets, income statements, cash-flow statements and notes, and the tags stated for parts of the company only | Opening words, the same for every figure | What there is at all, whatever a line is called (ADR 0151) |
| Every line the company states a balance for | `list_lines` with no words | Where each stands and on how many wanted days it is stated: assets, equity and every note included |
| The parts of a liability a balance sheet prints by parts only | In both lists, as `tag[part]`, marked "by part" | Ford's debt payable within one year, for the car business and for Ford Credit, in each of the five ways its reports spell them |
| One search of every report | `search_all_reports` | Whether a figure is in any report, tagged, stated only for a part of the company, or only printed. Of the balances by a part, those of a line a balance sheet prints come first, then the largest. Words several pages print alike are shown once, with every page and line that prints them |
| What an answer gives | `try_lines` | Short-term debt on every wanted day, where each amount came from, and the doubts. Each line is written once, under a short name the days call it by |
| What kind of business it is | Opening words, `show_company_profile` | The SEC's industry, the balance sheet by share of total assets, the parts the company reports by |

## The doubts

| Doubt | Key | Effect |
|---|---|---|
| A wanted day has no amount and nothing is said of it | `empty` | Refused |
| A day is said to be not stated, and a named line gives it | `stated` | Refused |
| A named line no report states | `unknown:<tag>` | Refused |
| A line written twice, or a sum named beside a line added into it | `twice:<tags>` | Refused |
| A day that reads a line for a part of the company and for a part of that part | `twice:<tag[part]>` | Refused |
| A named line that no report states on any day it is named for | `unused:<tag>` | Refused |
| Two lines that hold for the same day | told when the answer is read | Refused |
| A number quoted from a page for a day a line of "none" holds for | `quoted:<day>` | Refused |
| More short-term debt than current liabilities | `above` | Refused |
| A borrowing under current liabilities that is not named; one printed by parts only, of which no part is named | `unnamed:<tag>` | A reason |
| The report a day is read from states the line for another part of the same kind too, and the answer does not read it | `part:<tag[part]>` | A reason; at most eight, the largest first |
| A part stated with more than twice the line as a whole, which the answer names | `part:<tag[part]>` | A reason |
| A line named for other days that states more on a day than all that is read there | `left:<tag>` | A reason |
| A note's line that speaks of borrowing due within a year, and is neither named nor held by a named line | `note:<tag>` | A reason; at most eight, the largest first |
| A named line outside the current liabilities | `outside:<tag>` | A reason |
| A named line whose printed name speaks of something else too | `mixed:<tag>` | A reason |
| Days without debt between two days with debt | `hole:<day>` | A reason |
| A stretch of days under a tenth of the days on both sides | `low:<day>` | A reason |
| For debt and cash, which cannot be below zero: the figure is below zero on a day (ADR 0152) | `below_zero` | Refused |
| For debt and cash: a line read that a report states below zero, whichever sign the answer gives it (ADR 0152) | `below:<line>` | A reason |
| A line read on a day that is the sum of other lines read on the same day, on two days or more: a total beside its parts (ADR 0141) | `adds:<tag>` | A reason |
| For total debt: liabilities held for sale of a fifth of the debt read or more, which hold borrowings on no line of debt (ADR 0110, ADR 0141) | `held:<day>` | A reason |
| For equity: it is not total assets less total liabilities (ADR 0144) | `balance:<day>` | Refused |
| For a figure of a period: doubts of periods in place of days (`pyvalue.poc2.flow_doubts`), and its own (`operating_profit_doubts`, `pretax_income_doubts`) | listed in ADR 0145, ADR 0146 and ADR 0147 | Refused or a reason |

Which lines speak of borrowing is told by their printed names and the names of their tags, by word lists in `pyvalue.poc2.borrowing`. The lists hold no tag, so they are not tied to one vocabulary. They are a first version, to be tuned on the eleven picked companies.

## What was seen while building it

Read from the saved reports on 2026-12-25, with no model asked:

| Company | What its reports show |
|---|---|
| Amazon | No borrowing under current liabilities. A note states `us-gaap:LongTermDebtCurrent` on all 44 wanted days, and `us-gaap:ShortTermBorrowings` beside it |
| Deere | A balance sheet without a current part: all its liabilities in one list. Its short-term borrowings change their tag, 26 days under `us-gaap:DebtCurrent` and 20 under a tag of its own. The year-end of 2016 is dated 31 October in one report and 30 October in the next: one wanted day |
| Airbnb | Its first yearly report is in pages only. The year-end of 2019 is wanted, and no tagged report shows its balance sheet |

## The blind readings

Read on 2026-12-25, before any run (`docs/readings/poc2-short-term-debt-80.csv`, `docs/readings/poc2-kinds-18.csv`; `docs/readings/README.md` says how). 16 blind readers, one a company, about 1.7 million tokens in all, not on the ledger. Fifteen read before any run on the sample; Charles Schwab was read after its pages were fetched from the SEC, and before the agent was run on it.

| What | Count |
|---|---|
| Readings of short-term debt | 80: 64 amounts, 14 "none", 2 "not stated" |
| Kinds | 16: 12 ordinary, 2 with a lending arm (Deere, Ford) and 2 lenders (Northern Trust, Charles Schwab), the four left out |

What the readers found that a run will be held against:

| Company | What the page shows |
|---|---|
| Amazon | No debt line under current liabilities. The current portion is in the debt note, and since 2025 a sentence adds borrowings under other short-term credit facilities, 455 and 380 million, inside "Accrued expenses and other" |
| PayPal | The same until 2026: the current portion and 200 million of commercial paper stand inside accrued expenses, by a note. The newest balance sheet prints "Short-term debt" as a line |
| McDonald's | At its year-ends the balance sheet prints no current debt: commercial paper and maturities within a year are classified as long-term, because a line of credit backs them. The note states the amounts. Two quarterly reports state nothing: "not stated" |
| ADP | The current portion is one to fifteen million, in a note. The larger amount is its obligations under reverse repurchase agreements, which the reader counted as a borrowing and named the other reading |
| Deere, Ford | Balance sheets without a current part. Deere: short-term borrowings and short-term securitization borrowings. Ford: debt payable within one year, the company's and Ford Credit's |
| Kroger, HP, Coeur Mining | The current line joins debt with finance leases and is read whole; at Coeur the whole line is finance leases in four of five days |
| PulteGroup | No current part, and no line of debt due within a year: read from the table of maturities by calendar year, so the quarter-end amounts are a range |
| Northern Trust | A bank: federal funds purchased, repurchase agreements and other borrowings |
| Charles Schwab | A broker with a bank, and no current part: other short-term borrowings and Federal Home Loan Bank borrowings on the newest balance sheets, and long-term debt alone on the older ones. The reader added the notes that fall due within a year from the maturities table, and named the balance sheet's two lines alone as another reading |
| Airbnb | No debt on the day only its report in pages states, the end of 2019 |

## The first live try

On 2026-12-25, on Apple, which is not in the sample (run `try-apple`, Claude Haiku 5.5 at high effort).

| What | Result |
|---|---|
| The first request of the conversation on short-term debt | Refused by the API with status 400: "The compiled grammar is too large". Both `try_lines` and `submit` held the model to the whole form of an answer, and two strict copies of it are more than the API compiles |
| What was changed | `submit` alone is strict. What is tried is read as strictly by code (`form.parse_answer`), which tells the model what is wrong. Pinned by `tests/regression/test_poc2_one_strict_answer_form.py` |
| The kind | Ordinary, kept at the first answer: one request, USD 0.0012 |
| Short-term debt | Kept: four requests (a look and a search, two tries, the answer), USD 0.0071, 41 of 41 days read |
| The lines | Commercial paper plus the current part of term debt. For the two quarter ends of March and June 2020 the company printed its commercial paper as "Commercial paper and repurchase agreements" under another tag, and the agent named that tag for those two days |
| The opening words | About 32,000 tokens with the system words and the tools: the list of every line is most of it |

About half a cent was spent outside the ledger, on two requests made from throwaway scripts to read the API's reason for the refusal.

## The runs on the sample

Seven runs on Claude Haiku 5.5 at high effort, USD 8.70 on the ledger of 55. Code kept every answer of every run: none was refused, none ended without an answer, and no model said it could not tell.

| Run | Prompt | Companies | Kind agrees with the blind reading | Short-term debt agrees with the reader's first reading | Cost, USD |
|---|---|---|---|---|---|
| `try-apple` | 1 | Apple, not in the sample | | | 0.01 |
| `picked-1` | 1 | 10 picked, without Charles Schwab | 10 of 10 | 45 of 50 | 1.33 |
| `picked-2` | 2 | 11 picked | 11 of 11 | 46 of 55 | 1.34 |
| `drawn-1` | 2 | 5 drawn, once, the prompt frozen | 5 of 5 | 23 of 25 | 0.36 |
| `second` | 2 | All 16 again | 16 of 16 | 66 of 80 | 1.74 |
| `third` | 3 | All 16 | 16 of 16 | 69 of 80 | 2.02 |
| `fourth` | 3 | All 16 again | 16 of 16 | 67 of 80 | 1.90 |

**The kind of company held in every run.** Deere and Ford are left out for their lending arms, Northern Trust and Charles Schwab as lenders, and the other twelve stay, McDonald's with its negative equity among them. The blind readers say the same of all 16.

### What was changed between the runs

Decided by Claude from the runs, and not confirmed by the author.

| After | Change | Why |
|---|---|---|
| `picked-1` | Prompt 2: short-term debt follows the balance sheet's own split. Borrowings a company keeps inside its long-term debt line stay long-term debt, also where they fall due within a year | McDonald's classifies its commercial paper and the maturities of the year as long-term, backed by a line of credit. The run counted them at two year-ends and not at a third. The screen adds short-term and long-term debt, so naming them would count them twice |
| `picked-1` | Prompt 2: before answering "none", search every report for a borrowing that a sentence states and no line prints | Monster Beverage states 1.1 and 9.8 million drawn on a credit line in a sentence, "included in accounts payable" |
| `second` | Prompt 3: on a balance sheet without a current part, only what the company itself calls short-term is short-term debt; its notes, term loans and senior notes are long-term | PulteGroup: one run read its financial-services debt, the next named all its debt, 2,378 million at the end of 2015 against 303 |
| `second` | A new refusal: a line that states nothing on any day it is named for (`unused:<tag>`) | Amazon: the term loan of 8,000 million was named for three quarter ends of 2023 as a part that matched nothing, and a sum goes on without a line no report states |

PulteGroup is one of the five drawn companies. Since prompt 3 it is no longer a company nothing was tuned on.

### Against the blind readings

In the runs `third` and `fourth`, eleven readings differ in both, and all eleven are the rule of prompt 2: money due within a year that stands inside the long-term debt line, which the reader counted and the run does not.

| Company | Days | The reader | The run |
|---|---|---|---|
| McDonald's | 4 | 2,388 and 1,527 million at two year-ends, "not stated" at two quarter ends | None: the balance sheet prints no current borrowing |
| Charles Schwab | 4 | The balance sheet's lines plus the notes that fall due within the year, and 7 million of a lease | The balance sheet's two lines |
| PulteGroup | 2 | Financial-services debt plus the senior notes that fall due | Financial-services debt |
| Northern Trust | 1 | Short-term borrowings plus 1,400 million of advances inside long-term debt | Short-term borrowings |

In nine of the eleven the reader named the run's reading as its second one. The run `fourth` differs on two readings more: it missed Monster Beverage's two small borrowings again, which `third` found.

### Two runs of the same companies

| Runs compared | Prompt | Days the same | Days that differ | Kinds that differ |
|---|---|---|---|---|
| `picked-2` with `drawn-1`, and `second` | 2 | 615 of 672, and 3 more within 5% | 54: PulteGroup 44, Monster Beverage 5, Amazon 3, Ford 1, PayPal 1 | 0 |
| `third` and `fourth` | 3 | 638 of 672 | 34: Monster Beverage 21, Ford 8, Amazon 3, McDonald's 1, PayPal 1 | 0 |

The lines are written the same in both runs at 3 and at 4 of the 16 companies: the others reach the same amounts by other rows.

What the differing days are, read against the page where it says so:

| Company | Days | What differs | Which run is right |
|---|---|---|---|
| Amazon | Three quarter ends of 2023 | 10,900 against 18,900 million on 2023-03-31 | The larger. The page gives a current portion of 2,000, commercial paper of 7,800, other facilities of 1,100 and a term loan of 8,000. The runs `picked-2` and `third` left the term loan out; it is stated only as a part of short-term borrowings |
| Ford | 2016-03-31 | "Not stated" against 47,741 million | The amount: the note prints 1,941, 11,914, 13,655 and 20,231, which `second` quoted from the page |
| Ford | Eight quarter ends of 2019 and 2020, in `third` | 130 million, or nothing, against about 54,000 | Not read on the page. Every other day of Ford is about 50,000 million; its debt payable within a year is stated only by parts whose names changed in those years |
| PulteGroup | All 44 days, in `second` | All its debt against its financial-services debt | The smaller. Mended by prompt 3: `third` and `fourth` agree on every day |
| PayPal | 2026-03-31 | 1,594 against 2,157 million | The larger. The page prints a current portion of 1,394 and commercial paper of 200, and says 563 million drawn under the Paidy credit agreement "was recorded in accrued expenses and other current liabilities". (First written here as "probably the smaller"; corrected on 2026-12-26, when the sentence was found) |
| Monster Beverage | 5 and 21 days | "Not stated", a few millions, or none | Too small to matter: at most 10 million |

**None of the wrong days of Amazon and Ford is among the 80 blind readings.** Code kept each of those answers, and five days a company did not find them. Holding two runs against each other did.

### Against the first trial

The year-end amounts of `picked-2` and `drawn-1` beside the first trial's (`data/poc/all-us-adr-0137/years.csv`), at the 13 companies both read: 97 of 115 agree within 5%. Of the 18 that differ, 16 are ADP and Deere, where the second trial counts borrowings the first left out and the blind readers count too: obligations under reverse repurchase agreements and commercial paper at ADP, short-term securitization borrowings at Deere. The other two are Amazon at the end of 2020, where the second trial adds 725 million of commercial paper, not read on the page, and PayPal at the end of 2023, where the first trial's 1,609 million is right: the page prints a current portion of 1,249 and states "a short-term borrowing of $359 million due to a bank overdraft, which was recorded in accrued expenses". (First written here as the second trial's 1,249 being right; corrected on 2026-12-26. Four of the five later runs read 1,608.)

### The cost

| What | Measured |
|---|---|
| A conversation on the kind | One to four requests, USD 0.001 to 0.005 |
| A conversation on short-term debt | 3 to 23 requests, USD 0.01 to 0.68 |
| The ten cheaper companies of a run | About USD 0.02 each |
| The six dearer ones (PayPal, Ford, Amazon, Monster Beverage, McDonald's, ADP) | USD 0.10 to 0.68 each |
| A run of the 16 | USD 1.7 to 2.0, nine to ten minutes with six agents |

A request whose prompt passes 100,000 tokens costs five times as much on Haiku 5.5. The opening words are about 32,000 tokens, and every search and every table shown is carried along, so a conversation of twenty requests passes the mark. The dear companies are the ones whose debt is stated in notes and by parts.

### What the runs say

- **The kind of company is settled by one cheap conversation**, the same in seven runs and the same as the blind readers.
- **Where the balance sheet prints its short-term debt, the lines are found and are the same from run to run**: ten of the 16 companies.
- **Where the debt is stated in notes or only by parts, Haiku's answer is not the same twice**, and a wrong one is kept: Amazon's term loan, Ford's parts. No doubt of today raises them.
- **Five blind days a company are too few to find a wrong stretch.** Two runs held against each other found every fault in this record.

Claude's proposals at that point: a doubt for a stretch of days that stands far below its neighbours (Ford's 130 between two 50,000s); a doubt for a borrowing stated only for a part of the company that the answer does not name (Amazon's term loan); two runs of a company held against each other as a check of its own; a stronger model for the companies whose debt is in notes and parts; and opening words short enough to keep a conversation under 100,000 tokens. The first two are built, with more, in the next section. The last three are not.

## The exchange mended

The author asked on 2026-12-26 where the two Ford conversations parted, and then for an improvement of "protocol/tools/checks between the agent and the code". Both saved conversations were read again. What they showed, and what was decided, is in ADR 0140. In short:

| Fault | What the agent met | Mended by |
|---|---|---|
| A `sum` that named a part of the company read only a report that states every tag of it | Both agents first gave one line with every spelling of Ford's parts. It read none of 44 days | `sum` adds whichever tags a report states, parts included |
| Code said "no report states it" of parts the reports do state | The agent of `fourth` concluded that parts need a window of days, and both cut the answer into seven to nine stretches | The refusal asks what the reports state |
| Of two lines for a day the later was read, in silence | The agent of `third` meant a third part to be added; eight days read 130 million | Lines that share a day are refused |
| A line printed by parts only was in no list | Nine balance sheets opened one by one | Such a line is listed once for each part |
| No check looked at a part | The answer was kept | Checks on parts, and one on a stretch far below both sides |

### The saved answers judged again, with no request

Before any run the 32 saved answers of `third` and `fourth` were judged by the new code.

| | `third` | `fourth` |
|---|---|---|
| Refused for lines that share a day | Ford, PayPal, McDonald's, Intuit | Deere, McDonald's |
| Days whose amount changes, of 672 | none | none |
| A new doubt that finds a miss | Amazon's term loan of 8,000 million; Amazon 2022-03-31, said to be not stated, where two named lines state 13,481 million | PayPal 2026-03-31, said to be not stated, where a named line states 1,394 million |

It also found a fault of the change itself, at no cost. Read from the newest report that states one of the tags, Amazon's year-ends fell: 1,880 million became 1,155 on the last day of 2020, because the report for 2021 states that day again without the commercial paper of the note in the report for 2020. A day is now read from the report that states the most of the tags named.

### The runs

All on Claude Haiku 5.5 at high effort, words to the model version 4, USD 3.83; the ledger stands at USD 12.53 of 55. Code kept every answer.

| Run | Companies | Kind agrees | Short-term debt agrees with the reader's first reading | Cost |
|---|---|---|---|---|
| `ford-1` | Ford | – | – | 0.12 |
| `hard-1` | Amazon, PayPal, Monster Beverage, McDonald's, ADP | – | – | 0.97 |
| `fifth` | All 16 | 16 of 16 | 69 of 80 | 1.59 |
| `sixth` | All 16 | 16 of 16 | 67 of 80 | 1.15 |

| Measure | `third` and `fourth` | `fifth` and `sixth` |
|---|---|---|
| Days on which the two runs differ, of 672 | 34: Monster Beverage 21, Ford 8, Amazon 3, McDonald's 1, PayPal 1 | 21: Monster Beverage 18, Charles Schwab 2, PayPal 1 |
| The same, without Monster Beverage, whose borrowings are at most 11 million | 13 | 3 |
| Ford: requests and cost of the conversation | 20 and 19; USD 0.34 and 0.33 | 12 and 7; USD 0.19 and 0.17. All 44 days the same in both, and the same as `fourth` |
| Amazon: lines in the answer | 6 and 7 | 1 and 4. All 44 days the same in both, the term loan read |
| Requests of the 16 conversations on short-term debt | 170 and 145 | 140 and 112 |
| Their cost | USD 1.99 and 1.87 | USD 1.55 and 1.12 |
| Times code told an agent that days were left empty | 12 and 10 | 2 and 2 |
| Companies whose lines are written the same in both runs | 4 | 6 |
| Readings that agree with the blind readers' first reading, of 80 | 69 and 67 | 69 and 67 |

The readings that differ from the blind readers are the ones of before: eleven in both runs follow the rule of prompt 2 (McDonald's 4, Charles Schwab 4, PulteGroup 2, Northern Trust 1), and `sixth` says "none" for Monster Beverage's two small borrowings.

What the new refusals and doubts did in `fifth` and `sixth`:

| Check | Raised | What came of it |
|---|---|---|
| Lines that share a day | Never: no agent wrote such lines, told that they are refused | |
| A quote under a line of "none" (`quoted:`) | Once: PayPal in `sixth`, 800 million on 2017-09-30 | Mended in the next request. Added after `hard-1`, where the same slip was kept and the day read zero |
| A stretch far below both sides (`low:`) | 7 and 6: ADP five times, Amazon once, Monster Beverage once | Every one a true swing by the agent's reason, which names the page: ADP's commercial paper and repurchase obligations repaid at a quarter end. In `ford-1` it sent the agent to the page for 2016-03-31, which reads 47,741 million |
| A line named for other days that states more (`left:`) | Once in each: McDonald's 2025-12-31, 725 million | The agent's reason: the report classifies it as long-term debt. That is the rule of prompt 2 |
| A part with more than twice the line as a whole (`part:`) | Once in each: Coeur Mining, 94.5 million on two days of 2015 and 2016 | Not named, with a reason that differs between the runs (a disclosure of fair value; inside long-term debt). Not read on the page |

### What is left

| What | Where | Why no check sees it |
|---|---|---|
| A borrowing that only a sentence or a part in a note states, inside accrued expenses | PayPal: the bank overdraft of 359 million at the end of 2023 is left out in `sixth`; the 563 million drawn under the Paidy agreement on 2026-03-31 is left out in `fifth` and in `sixth`, and read in `hard-1`. Monster Beverage: `sixth` says "none" | A check for a borrowing due within a year that a note states for a part only was built and measured: it finds the overdraft, is raised about 30 times a run at ten companies, and is right that once. It was taken out |
| Two runs of a company that leaves the screen | Charles Schwab, two quarter ends of 2026 | The company is left out, so its debt reaches no gate. Its balance sheet has no current part |
| Two runs agree and both are wrong | PayPal 2026-03-31, 1,594 million where the page gives 2,157 | Holding two runs against each other finds a difference, not a shared miss |

### What these runs say

- **The faults the author asked about are gone.** Ford and Amazon read the same in every run since, and right where the page was read. Ford's conversation costs half.
- **Judging saved answers again is the cheapest test there is.** It found the fault in the choice of report and measured every new check before a request was made.
- **What is left is finding, not form.** A borrowing that a company mentions in one sentence of a note is found in some conversations and not in others. That is the model's thoroughness, which a stronger model or a second conversation would address, and which no check of today sees.

## What is not built

- A line stated for a part of the company in a note only is found by the search, and is not in the list of every line. The parts of a liability a balance sheet prints by parts only are in the list (ADR 0140).

## The second figure: total debt

Planned on 2026-12-27. The decisions, the steps and the status of each are in ADR 0141. Total debt is built since 2026-12-28, and was read blind that day at all 18 companies before any model was asked for it (`docs/readings/poc2-total-debt-90.csv`).

| What | Decided |
|---|---|
| The figure | Total debt, which every gate that reads debt reads. The agent names every borrowing line, current and long-term, in one conversation. Short-term debt stays in the code and runs only when a run names it |
| The companies | The 16, with Caterpillar and Sempra: 18 |
| Before it is built | The code takes a figure's description in place of its one figure, and the exchange is made shorter, measured on short-term debt against the runs `fifth` and `sixth` |

### A figure is a description the code is handed

Built on 2026-12-27, step 2 of ADR 0141, with no change in what short-term debt gives.

| What | Where |
|---|---|
| A figure: what it is called, its words and their version, and the place on a balance sheet its lines stand in | `FigureSpec` and `Place` in `pyvalue.poc2.figures`; `SHORT_TERM_DEBT` is the one described |
| An answer says which figure it is of | `Answer.spec` in `pyvalue.poc2.reading`; the reading, the form and the doubts take the figure from it |
| The doubts any figure has, those of a figure's place, and the words that tell a borrowing | `pyvalue.poc2.doubts`, `pyvalue.poc2.place_doubts`, `pyvalue.poc2.borrowing`; `pyvalue.poc2.judgement` raises them in one order |
| A run asks for the figures it is told | `pyvalue poc2 run --figure NAME`, which may be repeated |
| A run's files | Each figure on every wanted day in a file of its own, `short_term_debt.csv` as before; the lines, the quoted numbers and the doubts say which figure they are of; the score is `score_<figure>.csv` |
| A saved answer | Named by the version of its own conversation's words. Short-term debt and the kind keep version 4, so the answers of the first runs are still found |

How it was checked, with no request:

| Check | Result |
|---|---|
| The 64 saved answers of the runs `third` to `sixth`, judged by the code before and after | The same on every day, every refusal and every doubt: the two files are byte for byte the same |
| The words to the model and the forms of its tools, on short-term debt and on the kind | The same digests before and after; a test holds them to their version |
| A second figure made up for the tests, long-term debt on the whole balance sheet | Read, doubted in its own words, run beside short-term debt and scored from its own file |

### The runs on total debt

Three runs on 2026-12-28, Claude Haiku 5.5 at high effort, USD 5.10; the ledger stands at USD 18.86 of 55. Code kept every answer. The words are version 1 in all three: the first run was meant for tuning and gave nothing to tune.

| Measure | `debt-picked-1` | `debt-1` | `debt-2` |
|---|---|---|---|
| Companies | 13 picked | 18 | 18 |
| Readings of total debt that agree | 62 of 65 | 87 of 90 | 89 of 90 |
| Of them at the five drawn companies | – | 25 of 25 | 25 of 25 |
| Kinds that agree with the blind readings | 11 of 11 | 16 of 16 | 16 of 16 |
| Cost | USD 1.05 | USD 1.94 | USD 2.11 |

**The readings that differ.** Charles Schwab on 2026-09-30, in every run: 40,021 million where the reader has 47,721, with 7,700 of repurchase agreements inside a line of payables; the run's amount is the reader's second reading, and the company is left out. Monster Beverage's 1.1 and 9.8 million, in two runs of three: a sentence of a note states them.

**The two full runs.** 730 of 760 days are the same, 12 more are within 5%, and 18 differ: all Monster Beverage, at most 11 million. For short-term debt two runs differed on 21 of 672 days with the exchange of ADR 0140. The 12 are at Ford, PayPal, McDonald's, Sempra and PulteGroup.

**Against the first trial**, at the 16 companies both read: 135 year-ends agree within 5% and 25 differ.

| Company | Year-ends | What the first trial left out |
|---|---|---|
| Deere | 11 | "Short-term securitization borrowings", a line of the balance sheet: 5,002 million in 2016. The blind readings count it |
| PulteGroup | 11 | "Financial Services debt", a line of the balance sheet: 532 million in 2025. The blind readings count it |
| ADP | 2 | Obligations under reverse repurchase agreements. The blind reader counts them, and names the other reading |
| CoStar Group | 1 | It has 4 million at the end of 2018, where the runs say none. Not read on the page |

What this changes at a gate was not worked out: the second trial works no gate yet.

**Caterpillar and Sempra**, the two added for being hard, agree on all ten readings in every run. Sempra's debt at the end of 2025 is 43,176 million in every run, the figure of ADR 0110, with the borrowings of the business held for sale.

**The new doubts.** `held` was raised at Coeur Mining's 2016 in both full runs, and answered from the note, which lists no borrowing; at Sempra the agents named those borrowings before code asked. `adds` was raised in none of the answers given at the end.

**The kind of company is not settled at the border.** Caterpillar is left out in every run, for its lending arm: a quarter of its assets and two thirds of its long-term debt. Sempra is left out in two runs of three, for its stake in Oncor: 16% of its assets and about a quarter of its invested capital. The runs measure the same shares and draw the line differently, since no size is given to the agent (ADR 0139, "Not decided here"). It matters more than any amount above: the whole company leaves the screen or stays.

**The cost** of a conversation on total debt is about ten cents a company. Ford, PayPal, Sempra, Caterpillar and Monster Beverage cost most, USD 0.1 to 0.65, by their prompts over 100,000 tokens.

### Genuine businesses stay, and financing obligations are debt

The author's two rules of 2026-12-28 (ADR 0142), and one run of the 18 companies with them the same day: `stays-1`, USD 2.24; the ledger stands at USD 21.10 of 55. The words on the kind are version 5 and those on total debt version 2. Six companies were run first, and the words were not changed after them.

| Measure | `stays-1` |
|---|---|
| Kinds as the author decided | 18 of 18. Left out: Northern Trust and Charles Schwab |
| Deere, Ford, Caterpillar | `lending_arm`, and stay |
| Sempra | `large_stakes`, and stays |
| Readings of total debt that agree | 88 of 90 |
| Days that differ by more than 5% from `debt-2`, of 760 | 34, all Amazon's, by the new rule |

Amazon's total debt at the end of 2025 is 77,009 million, where it was 68,851. Kroger's, whose debt lines fold such obligations in, is as before.

**The readings that differ.** Charles Schwab on 2026-09-30, as in every run. Amazon on 2017-06-30: 8,746 million where the page gives 11,819. The report of that quarter states the obligations under other tags, those of a capital lease, and the agent did not see it; the next quarter is the same case, read without them too. No doubt asks about a line that stops for two quarters and comes back.

**What cannot be read.** From March 2019 to September 2020, and in March 2021, Amazon states only the payments to come, interest included. Those days, the year-end of 2019 among them, are without the obligations.

One run was made with the new words, so how steady the kinds are from run to run is not measured.

### Total debt, built

Built on 2026-12-28, step 4 of ADR 0141, with no request made.

| What | How |
|---|---|
| The figure | `TOTAL_DEBT` in `pyvalue.poc2.figures`: every borrowing of the balance sheet, the part due within a year and the part due later. Its words are version 1; the rules of naming lines are the same text as short-term debt's |
| Where its lines stand | Among all the liabilities: every line a balance sheet prints outside its assets and its equity. Total debt may not be more than the sum of the liabilities, where a balance sheet prints it: 11 of the 18 do |
| What the opening shows on every wanted day | The lines among the liabilities whose name speaks of borrowing, the liabilities of a business held for sale, and the sum of the liabilities |
| Its doubts | Those of any figure; a borrowing among the liabilities that is not named, also one named long-term; a line named from a note; and the two new ones, `adds` and `held` |
| The companies | `pyvalue poc2 run --picked` works 13 for total debt and `--sample` 18: the 16, Caterpillar and Sempra |
| The command | A run asks for total debt where it names no figure; `--figure short_term_debt` asks for short-term debt |

A naive answer, one line adding up every line whose name speaks of borrowing, was judged at the 18 companies with no request. `held` is raised at Sempra from 2025-09-30 on and at Coeur Mining; `adds` at six companies, each a total read beside its parts; `above` refuses three. A line that only changed its tag over the years raises nothing. The table is in ADR 0141.

### The shorter exchange

Built and run on 2026-12-27, step 3 of ADR 0141. The tables of what was measured are in the ADR; in short:

| What | Before | After |
|---|---|---|
| The opening of a conversation | Every line the company states a balance for: 55,000 characters a company | The lines that can be the figure: 14,000. The others are counted, and `list_lines` shows them |
| A search of every report | A line under each report that prints it | Words printed alike shown once, each page named once: a quarter shorter |
| What an answer gives | Each line named on every day | Each line named once: two fifths shorter |
| The words on short-term debt | Version 4 | Version 5, which says what the opening lists |

Checked with no request: nothing the long forms held is missing from the short ones, on 60 real searches and 94 real answers, and the saved answers judge as before.

The run `seventh`, the 16 on short-term debt, USD 1.23; the ledger stands at USD 13.76 of 55.

| Measure | `fifth` | `sixth` | `seventh` |
|---|---|---|---|
| Readings that agree, of 80 | 69 | 67 | 69 |
| Days on which it differs from `seventh`, of 672 | 1 | 22 | |
| Requests over 100,000 tokens | 59 | 37 | 36 |
| Cost | USD 1.59 | USD 1.15 | USD 1.23 |
| Of it, the conversations on short-term debt without PayPal, Monster Beverage and McDonald's | USD 0.75 | USD 0.68 | USD 0.30 |

- **No agreement is lost**, and `seventh` reads PayPal's 2,157 million on 2026-03-31, which `fifth` and `sixth` both missed.
- **Thirteen companies cost less than half.** Amazon's conversation fell from USD 0.17 to 0.03.
- **Three companies keep the run's cost where it was.** PayPal, Monster Beverage and McDonald's are USD 0.90 of the 1.23. Their conversations are long hunts through pages for a borrowing that a sentence states, and the pages read are what fills them, not the opening.

### Where the tokens go

Measured on 2026-12-27 on the ledger and the saved conversations of `fifth` and `sixth`, with no request. The tables are in ADR 0141; in short:

- **The long prompts are most of the cost.** A request over 100,000 tokens costs five times as much on Claude Haiku 5.5: 59 of 171 requests in `fifth` and 37 of 145 in `sixth`, which is USD 0.98 of 1.59 and USD 0.65 of 1.15.
- **The opening is 35% of what is sent, and the list of every line is most of the opening**: 46,751 of 54,658 characters a company. The lines that can be debt are 14% of the rows of that list as it was built, and hold every line of the company as a whole that the agents named in four runs.
- **Two tools repeat themselves.** A third of the printed lines `search_all_reports` shows are a sentence another report prints word for word, and 85% of the rows of `try_lines` are the names of the lines, written again on every day.
- **The model's own earlier replies are 36 to 38% of what a conversation grows by**, and the API does not let them be taken out.

## The third figure: cash

Cash is cash and cash equivalents, short-term investments and long-term marketable securities, asked directly as one figure (ADR 0143, which holds its rules and what the runs changed). Its description is `pyvalue.poc2.cash`. Four runs on 2026-12-28, Claude Haiku 5.5 at high effort, USD 1.63; the ledger stands at USD 22.72 of 55. Debt was not asked again.

| Measure | `cash-picked-1` | `cash-picked-2` | `cash-1` | `cash-2` |
|---|---|---|---|---|
| Version of the words | 1 | 2 | 3 | 3 |
| Companies | 15 picked | 15 picked | 20 | 20 |
| Answers kept | 14 | 15 | 20 | 20 |
| Readings that agree | 64 of 75 | 63 of 75 | 91 of 100 | 92 of 100 |
| Of them at the five drawn companies, on which nothing was tuned | – | – | 23 of 25 | 23 of 25 |
| Of them on the newest day | – | – | 17 of 20 | 17 of 20 |
| Cost | USD 0.53 | USD 0.24 | USD 0.39 | USD 0.47 |

### The readings of cash that differ

| Company | Days | The run reads | The blind reader reads |
|---|---|---|---|
| Caterpillar | 4, the newest among them | Cash with every debt security: 11,923 million on 2026-09-30 | Without the securities held mainly by its insurance arm: 9,501. The reader's second reading, with every security, is within 5% of the run |
| ADP | 2, the newest among them | The lines of marketable securities whole: 3,522 | Without the securities pledged under reverse repurchase agreements: 3,327. The run's amount is the second reading |
| Coeur Mining | 1, in 2021 | With shares in two mining companies: 225 | Without them: 85. The run's amount is the second reading. The words say that stakes are no cash |
| Intuit | 1, the newest | With the line of long-term investments: 5,692 | Without it: 5,321. The report says it is mostly stakes in private companies. Wrong: the agent trusted the tag, which says debt securities, and did not look at the page |
| Airbnb | 1, in one run of two | Cash alone, 2,014, quoted from the page | With its securities: 3,074. Wrong: the new doubt sent the agent to the page, and it left out the line below |

Caterpillar's days are also uneven: on 2018-03-31 and 2018-06-30 the run reads its cash without the securities, which it counts on the days around them.

### Two runs of cash

816 of 848 days are the same, 21 more are within 5%, and 11 differ by more: five at Caterpillar (time deposits only a note states, named in one run), two at HP, two at Sempra, one each at Airbnb and McDonald's. HP's two runs take two tags of its cash from 2023 on, of which one holds restricted cash; which of the two its balance sheet prints was not looked up on the page.

### Cash against the first trial

The first trial reads cash and cash equivalents apart. Set against the same part of the runs' answers, at the 18 companies both read: 188 of 192 year-ends agree within 5% in each run. The four are McDonald's 2016 and Sempra's 2018, 2019 and 2025, where the second trial counts the cash of a business held for sale and the first does not.

### What cash costs

| A company, on average | Total debt, `stays-1` | Cash, `cash-1` | Cash, `cash-2` |
|---|---|---|---|
| Requests | 10.4 | 4.8 | 4.5 |
| Tokens written by the model | 42,000 | 20,800 | 20,100 |
| Tokens read from the cache | 843,000 | 140,000 | 149,000 |
| Requests over 100,000 tokens, in the whole run | 71 of 188 | 2 of 95 | 8 of 90 |
| Cost | USD 0.122 | USD 0.020 | USD 0.023 |

Part of this is the figure and not the exchange: cash mostly stands on the balance sheet, and debt is hunted for in notes. What the exchange saved by itself can be read from the two runs of the picked companies: showing the notes' amounts in the opening, with a limit of 12 requests and the shorter rules, took the cost from USD 0.53 to 0.24.

Coeur Mining, Sempra and HP cost most, up to USD 0.12, and hold every request over 100,000 tokens. Kroger, PulteGroup and, in one run each, Deere and Monster Beverage are answered in the first reply.

### What the author decided on cash

On 2026-12-28, after the runs:

- Securities an insurance arm holds, and those pledged, are counted as cash where no tag states the free part apart. At Caterpillar it is 2,400 million on the newest day. The blind readings stay as they were read, so Caterpillar and ADP go on differing from them.
- A line called long-term investments whose tag says securities and whose page says stakes (Intuit). A reason that rests on the tag's name alone is accepted, and this is left as it is.

## The fourth figure: equity

Equity is the total of equity with the minority shareholders' part, the redeemable minority interests and the preferred stock printed between the liabilities and equity (ADR 0144, which holds its rules and what the runs changed). Its description is `pyvalue.poc2.equity`. Five runs on 2026-12-28, Claude Haiku 5.5 at high effort, USD 0.33; the ledger stands at USD 23.05 of 55. Debt and cash were not asked again.

| Measure | `equity-picked-1` | `equity-picked-2` | `equity-picked-3` | `equity-1` | `equity-2` |
|---|---|---|---|---|---|
| Version of the words | 1 | 2 | 3 | 3 | 3 |
| Companies | 17 picked | 17 picked | 17 picked | 22 | 22 |
| Answers kept | 17 | 17 | 17 | 22 | 22 |
| Readings that agree | 85 of 85 | 84 of 85 | 85 of 85 | 110 of 110 | 110 of 110 |
| Of them at the five drawn companies, on which nothing was tuned | – | – | – | 25 of 25 | 25 of 25 |
| Cost | USD 0.07 | USD 0.07 | USD 0.06 | USD 0.06 | USD 0.06 |

The first run agreed with every reading and was still wrong on a day no one had read: McDonald's on 2018-03-31, 4,718.8 million above zero for below. It was found by reading the agent's note, not by a measure. Two more checks therefore look at every day:

- **The balance sheet's own sum.** On 631 of the 934 days a balance sheet states total liabilities, and equity in `equity-1` is total assets less total liabilities on all of them, to 0.1 million. The other 303 days are of seven companies that print no such total (McDonald's, Amazon, Monster Beverage, HP, Coeur Mining, Sempra, PACCAR) and Airbnb's day in pages.
- **The two full runs** give the same amount on all 934 days.

**With the balance check refusing.** `equity-3` ran the words of version 4 on all 22 companies the same day: 22 answers kept, 110 of 110 readings agree, and every one of the 934 days has the amount of `equity-1`. It cost USD 0.06, and the ledger stands at USD 23.11.

### Equity against the first trial

The first trial reads the total of equity alone. Of its year-ends and newest days, 234 are at the 20 companies both read: 214 agree within 5%, and the other 20 differ by exactly what stands between the liabilities and equity. They are twelve at S&P Global (920 to 5,024 million), five at Coherent (726 to 2,483), two at Sempra (3,206 and 3,392) and Airbnb's end of 2019 (3,232).

### What equity costs

| A company, on average | Cash, `cash-2` | Equity, `equity-1` | Equity, `equity-2` |
|---|---|---|---|
| Requests | 4.5 | 1.2 | 1.3 |
| Tokens written by the model | 20,100 | 4,900 | 4,700 |
| Tokens read from the cache | 149,000 | 10,700 | 12,600 |
| Cost | USD 0.023 | USD 0.003 | USD 0.003 |

18 of the 22 companies are answered in the first reply.

### What is not shown by this

- The blind days at Coherent miss its preferred stock. It was read on the page for one quarter end, 2021-03-31, and the balance check covers the rest.
- No company of the sample prints preferred stock by series only, or has a mandatorily redeemable one among its liabilities apart from Sempra. Those are covered by made-up tests.

## The fifth figure: operating profit

The operating line a company prints; where it prints none, income before tax plus interest expense less interest income (ADR 0145, which holds its rules and what the runs changed). It is the first figure of a period. Its description is `pyvalue.poc2.operating_profit`. Six runs on 2026-12-29, Claude Haiku 5.5 at high effort, USD 4.00; the ledger stands at USD 27.11 of 55.

| Measure | `op-picked-1` | `op-picked-2` | `op-1` | `op-2` | `op-3` | `op-4` |
|---|---|---|---|---|---|---|
| Version of the words | 1 | 2 | 3 | 3 | 4 | 4 |
| Companies | 17 picked | 17 picked | 22 | 22 | 22 | 22 |
| Answers kept | 17 | 17 | 20 | 22 | 21 | 21 |
| Readings that agree | 76 | 76 | 90 | 96 | 95 | 97 |
| Readings that differ | 3 | 3 | 8 | 7 | 3 | 2 |
| Quarter inside a longer row | 6 | 6 | 7 | 7 | 7 | 6 |
| No answer kept for the company | – | – | 5 | 0 | 5 | 5 |
| Cost | USD 0.33 | USD 0.54 | USD 1.13 | USD 0.74 | USD 0.60 | USD 0.65 |

`op-4` stopped at the limit of USD 4 set for these runs, with Coeur Mining's conversation unfinished.

**The readings that still differ are no errors of reading:**

| Period | Page of its year | Run | Why |
|---|---|---|---|
| Caterpillar, 2016 | 498 | 1,162 | A later report restates the year for pension accounting |
| Coeur Mining, 2016 (`op-3`) | 38.0 | 26.1 | A later report restates income before tax |
| Chevron, 2016 | -2,104 | -1,959 | The page's 145 of interest income stands in management's discussion only, and is the reader's first reading; the run is the second |

**Two runs on the same words.** `op-3` and `op-4` give the same amount in 1,048 of 1,050 quarters, years and twelve months at the 20 companies both answered. The two are Sempra's 2017 and 2018, 1 and 6% apart: `op-3` left its interest income out. Between them two checks were changed and no word: what the question on unread interest says, and that interest under 1% of the profit is not asked about.

**What the runs found, and code now refuses.** `op-1` and `op-2` both read Sempra from a note's income before tax, which takes in equity earnings: 3,218 million for 2,598 in 2025. Two runs that agree are no proof. Version 4 says which line it is, and code refuses the other.

**How far the drawn companies are still untouched.** Of the five, PulteGroup shaped the 1% limit after `op-1` and `op-3`. Nothing was tuned on Coeur Mining, Kroger, Intuit and CoStar Group. In `op-2`, before that, 23 of the 25 readings at the five agreed, one was inside a longer row and one is Coeur Mining's restated 2016.

### Quarters inside a longer row

In `op-4`, 107 of 876 quarters have no amount of their own, because a later report restated the year without its quarters. The fiscal years are there. They are 20 at HP, 12 each at Sempra and S&P Global, 10 each at Ford, ADP and Kroger, 8 each at Caterpillar, PACCAR and Intuit, 6 at PulteGroup, 2 at Monster Beverage and 1 at Airbnb.

### Operating profit against the first trial

Of the fiscal years both have, `op-4` agrees with the first trial within 5% on 130 of 144. The other 14 are all ten years at Deere and four at Coherent, where the first trial reads the operating income of a note on segments and this one income before tax with interest taken back out, as the author decided.

### What operating profit costs

| A company, on average | Equity, `equity-2` | Operating profit, `op-3` | Operating profit, `op-4` |
|---|---|---|---|
| Requests | 1.3 | 4.0 | 4.3 |
| Tokens written by the model | 4,700 | 21,800 | 20,900 |
| Tokens read from the cache | 12,600 | 126,000 | 154,000 |
| Cost | USD 0.003 | USD 0.027 | USD 0.030 |

Coeur Mining and Sempra take most of the money.

### What is not shown by this

- PulteGroup in `op-3` and Ford in `op-1` ended in "cannot tell" over old quarters. Neither did so in `op-4`, which is one run.
- Coeur Mining was not answered on the last checks.

## The sixth figure: pretax income

The last line of the income statement before the income tax is taken off (ADR 0146, which holds its rules, its doubts and what the runs changed). Its description is `pyvalue.poc2.pretax_income`. Four runs and two repeats of one company on 2026-12-29, Claude Haiku 5.5 at high effort, USD 1.01; the ledger stands at USD 28.12 of 55.

| Measure | `pt-picked-1` | `pt-picked-2` | `pt-1` | `pt-2` |
|---|---|---|---|---|
| Version of the words | 1 | 2 | 2 | 2 |
| Companies | 19 picked | 19 picked | 24 | 24 |
| Answers kept | 18 | 19 | 24 | 24 |
| Readings that agree | 91 of 95 | 90 of 95 | 114 of 120 | 115 of 120 |
| Readings that differ | 0 | 0 | 1 | 1 |
| Quarter inside a longer row | 4 | 5 | 5 | 4 |
| Cost | USD 0.32 | USD 0.17 | USD 0.27 | USD 0.20 |

**The reading that differs is no error of reading**: Coeur Mining's 2016 is 1.1 million on the page of its year and -10.8 million in a later report, which wins. Of the 25 readings at the five drawn companies the other 24 agree, in both runs.

**What the readings did not see.** `pt-1` and `pt-2` give the same in 1,253 of 1,266 quarters, years and twelve months:

| Company | What differs | Which is right |
|---|---|---|
| Kimberly-Clark | 2023: 1,606 million and 2,021 | 1,606, by its report for 2025. The other is read under the tag of older reports. Code refuses it since: the saved answers judged again, `pt-2`'s and `pt-picked-1`'s do not pass, and the company asked twice more gave 1,606 both times |
| Intuit | Eight quarters of its fiscal 2017 and 2018: read in `pt-1`, inside a longer row in `pt-2` | The years are the same. `pt-1` splits its lines inside a year, so the last quarter of fiscal 2017 is a restated year less nine months as first reported: 13 million, for -10. Code does not see this |

**The check on the line the tax is taken from.** The reports' own sums tell that line for every wanted fiscal year of all 24 companies. Judged with no request, no right line was refused and every wrong one tried was: a line before equity earnings, a note's total, the domestic part, a business of its own.

### Pretax income against the first trial

Of the 237 fiscal years both have, `pt-2` agrees with the first trial within 5% on 229. Seven of the others are Sempra's, where the first trial reads the note that adds equity earnings, 1,789 million for 1,169 in 2025. The eighth is Kimberly-Clark's 2023, where the first trial is right.

The worked-out operating profit of `op-4` is read from the same line in 80 of 81 fiscal years, and in the other from a second tag of ADP's.

### What pretax income costs

| A company, on average | Operating profit, `op-4` | Pretax income, `pt-1` | Pretax income, `pt-2` |
|---|---|---|---|
| Requests | 4.3 | 3.2 | 2.7 |
| Tokens written by the model | 20,900 | 12,700 | 9,000 |
| Tokens read from the cache | 154,000 | 72,000 | 50,000 |
| Cost | USD 0.030 | USD 0.011 | USD 0.008 |

### What is not shown by this

- Both full runs were made before the last change of `taxed`. All their answers were judged again by it, and only Kimberly-Clark was asked again.
- Operating profit worked out from pretax income has no check that a restated year is read under its new tag.
- No company of the 24 lacks a line for the whole company, so adding the domestic and the foreign part up is tested on made-up reports only.

## After pretax income: one basis for a quarter

Two changes of code on 2026-12-29 (ADR 0147, which holds the rule, its examples and its limit). No words sent to the model changed, so every saved answer was judged again with no request.

| Change | What it does |
|---|---|
| Operating profit worked out from pretax income is asked `taxed` | A year read under an old tag after a later report restated it is refused, as it is for pretax income |
| A quarter that is one amount less another, from two reports, is put on one basis (`pyvalue.poc2.bases`) | Where the newer report restated its amount and no report restated the other, both are taken as first reported. The newest twelve months follow. A fiscal year is untouched. The file says `as first reported` in its column `reason` |

**What changed in the saved answers.** The 175 saved answers on operating profit and pretax income, judged before and after: of 9,288 verdicts, refusals and periods, these changed and no other.

| Company | Figure | Before | After |
|---|---|---|---|
| S&P Global, last quarter of 2025, all four answers | Pretax income | 1,959 million | 1,631 |
| S&P Global, last quarter of 2025, all four answers | Operating profit | 2,002 | 1,674 |
| S&P Global, twelve months to September 2026 | Pretax income | 7,329 | 7,001 |
| S&P Global, twelve months to September 2026 | Operating profit | 7,629 | 7,301 |
| Intuit, last quarter of fiscal 2017, one answer of `pt-1` | Pretax income | 13 | -10 |
| Sempra, its two refused answers of `op-1` and `op-2` | Operating profit | Refused by `pretax`, for the years | Refused by `taxed`, for the quarters too |

S&P Global's report of September 2026 restated the nine months of 2025 without a business it sold, and no report has restated the year yet. Its quarter held nine months of that business. It now holds three, which only the yearly report can take out: the twelve months are about 2% too high, where they were about 6%. No blind reading stands on either quarter.

**The runs after it**, Claude Haiku 5.5 at high effort, USD 0.42; the ledger stands at USD 28.54 of 55.

| Run | What was asked | Kept | Readings that agree | Differ | Quarter inside a longer row | Cost |
|---|---|---|---|---|---|---|
| `op-4`, under its name again | Coeur Mining alone, whose conversation the limit had cut off. The other 21 answers were judged again | 22 of 22 | 100 of 110 | 3 | 7 | USD 0.13 |
| `pt-3`, pretax income on all 24 afresh | All | 24 of 24 | 114 of 120 | 1 | 5 | USD 0.29 |

- The readings that differ are fiscal 2016 at Caterpillar and Chevron, as before, and now at Coeur Mining for both figures: a later report restated its 2016 by 12 million, and the latest report wins.
- `pt-3` and `pt-2` give the same in 1,251 of 1,266 quarters, years and twelve months. The 15 are Kimberly-Clark's 2023 and its quarters, where `pt-3` is right at 1,606 million; S&P Global's quarter and twelve months above; and eight quarters of Intuit that `pt-3` reads and `pt-2` leaves inside their year. Intuit's last quarter of fiscal 2017 is one of them: the answer splits its lines inside the year again, and the quarter is -10, as first reported.
- Of the 237 fiscal years both have, `pt-3` agrees with the first trial within 5% on 230. The seven are Sempra's, where the first trial reads the note.

### What is not shown by this

- `taxed` refused no kept answer on operating profit: no saved one reads a stale year. It is tested on a made-up company, and it refuses Sempra's two old answers that read the note's line.
- The rule of one basis rests on the two quarters it found among 1,862. A restatement that changed the last quarter alone would look the same, and that quarter would come out as first reported.
- Operating profit was asked again at Coeur Mining only.
- The load still drops a year's restated quarters once the yearly report restates the year, so Intuit's quarters of fiscal 2018 are there in one run and not in another. Kimberly-Clark's quarters of 2016 differ between two repeats in the same way, and were not looked at.

## The seventh figure: income tax

The line the income statement takes off its pretax income (ADR 0148, which holds its rules, its doubts and what changed while it was built). Its description is `pyvalue.poc2.income_tax`. Three runs on 2026-12-29, Claude Haiku 5.5 at high effort, USD 0.19; the ledger stands at USD 28.73 of 55. It is the last of the six figures the first gate reads.

| Measure | `tax-picked-1` | `tax-1` | `tax-2` |
|---|---|---|---|
| Version of the words | 1 | 1 | 1 |
| Companies | 21 picked | 26 | 26 |
| Answers kept | 21 | 26 | 26 |
| Readings that agree | 98 of 105 | 122 of 130 | 122 of 130 |
| Readings that differ | 0 | 1 | 1 |
| Quarter inside a longer row | 7 | 7 | 7 |
| Cost | USD 0.06 | USD 0.06 | USD 0.06 |

**No word was tuned.** The first run kept every answer and differed from no reading, so the words stayed as first written.

**The reading that differs is no error of reading**: Coeur Mining's 2016 is a benefit of 54.2 million on the page of its year and of 33.2 million in a later report, which wins. Of the 25 readings at the five drawn companies the other 24 agree, in both runs.

**Two runs on the same words** give the same in all 1,363 quarters, years and twelve months.

**At 24 companies the answer is one line under one tag.** The two added are the two the tag does not reach:

| Company | The answer | What it gives |
|---|---|---|
| Yum! Brands | The tax of the continuing operations, stated by a part, for 2016; the line of the whole company from 2017 | 324 million for 2016, as the page |
| Revolution Medicines | 'none' until the end of 2018, the line from 2019 | Zero for 2018. Its report's own sum shows the net loss to be the loss before tax, so nothing was asked. Its 2025, where the page prints a dash, is zero by the tag |

**The check on the line taken off.** A report's own sum says which line it takes off its pretax income (`pyvalue.poc2.tax_sums`, which pretax income's check reads too). Judged with no request before any run:

| Answer tried at each of the 26 | Code |
|---|---|
| The one standard tag, added | Kept at 24. At the two added it leaves periods without an amount, and the answers above are kept |
| The same tag with its sign turned | Refused at 26 |
| 110 other lines: deferred and current tax, the tax paid, the tax of discontinued operations, taxes other than on income, the tax on other comprehensive income | All refused |
| 'none' for every period | Refused at 26 |

In `tax-2` a sum was asked for 965 of the 1,238 periods read, 229 of the 254 fiscal years among them. Most of the others are fourth quarters, which no report states by itself. It refused none.

### Income tax against the first trial

Of the 255 fiscal years both have, `tax-2` agrees with the first trial within 5% on all 255.

### What income tax costs

| A company, on average | Pretax income, `pt-2` | Income tax, `tax-1` | Income tax, `tax-2` |
|---|---|---|---|
| Requests | 2.7 | 1.4 | 1.4 |
| Tokens written by the model | 9,000 | 3,600 | 3,300 |
| Tokens read from the cache | 50,000 | 15,200 | 22,500 |
| Cost | USD 0.008 | USD 0.0025 | USD 0.0025 |

21 of the 26 conversations of each run end with the first reply. An opening is about 4,500 characters: of the lines no income statement shows, only one whose tag is the whole tax is listed.

### The tax rate, counted and not decided

Income tax of `tax-2` over pretax income of `pt-3`, for the 237 fiscal years of the 24 companies both figures were run on:

| The fiscal year | Fiscal years |
|---|---|
| A loss before tax | 21 |
| A profit, and a tax below zero | 13 |
| A profit, and a rate from 0 to 10% | 5 |
| From 10 to 30% | 162 |
| From 30 to 50% | 23 |
| Above 50% | 13 |

The extremes are a benefit of 90% of the profit at Berkshire Hathaway in 2017, and a tax of 138% at Caterpillar in 2016 and of 961% at Coeur Mining in 2021. So 47 of the 237 years, one in five, have no rate a gate can take as it is. What the rate is in such a year was decided the same day: none (ADR 0149, and "The tax rate" below).

### What is not shown by this

- The check says nothing where a report states the tax only by a part of the company (Yum! Brands' 2016), nor for a quarter no report states by itself.
- Yum! Brands' first two quarters of 2016 are read as the reports of the time printed them, with the business in China it spun off later that year; its other quarters of 2016 have no amount of their own. No gate reads them.
- No company of the 26 has a period without a tax line that no sum covers, so the doubt `zero` was raised in no run. It is tested on made-up reports only, and so is a current and a deferred tax printed apart.
- No answer quoted a number from a page, so the sign of a quoted tax was not tried.
- Two conversations, McDonald's in the first run and Sempra's in `tax-2`, first quoted quarters from pages that are inside a longer period, which code refused. The words say not to.
- A fault outside the figure was found and mended on the way: an answer that names one tag for the whole company and for a part stopped the code that puts a quarter on one basis (ADR 0147) with an error. Yum! Brands is the first company with such an answer.

## The tax rate

The first gate takes the tax off the operating profit with a rate: the income tax of a fiscal year divided by its pretax income (ADR 0149, which holds the rule, its reasons and what the author chose between). Code works it out from two saved runs, with no conversation and no request: `pyvalue poc2 rate --pretax-run pt-3 --tax-run tax-2`, on 2026-12-29. The rule is `pyvalue.poc2.tax_rate`. The ledger stays at USD 28.73 of 55.

**A year may have no rate** (the author's two choices of 2026-12-29). A rate is taken where the pretax income is above zero and the tax is from zero to half of it. Any other year has none, and nothing stands in for it:

| The fiscal year | Fiscal years | Reason in `tax_rate.csv` |
|---|---|---|
| Has a rate | 190 | |
| A loss before tax | 21 | `loss` |
| A profit, and a tax below zero | 13 | `benefit` |
| A tax above half the pretax income | 13 | `above` |
| One of the two figures has no amount | 18 | `missing` |

The 237 years with both figures are those of the 24 companies pretax income was run on. The 18 `missing` are the years of Yum! Brands and Revolution Medicines, which income tax was run on and pretax income was not. The file has one row a fiscal year, 255 in all, with the two amounts, the rate as a percentage with two decimals or the reason, and the report each amount was read from: `data/poc2/worked/pt-3_tax-2/tax_rate.csv`. The command run twice writes the same bytes.

### The rate against the blind readings

The same rule on the two blind readings of a fiscal year, for the 48 fiscal years read blind for both figures: 39 have a rate, 4 a loss, 1 a benefit, 4 a rate above the limit. The run gives the same verdict in 47, and every rate is within one point. The one that differs is Coeur Mining's 2016: the page of its year gives a benefit of 54.2 million on a profit of 1.1 million, and a later report, which wins, a benefit of 33.2 million on a loss of 10.8 million. The year has no rate either way.

### The rate against the first trial

| Measure | Found |
|---|---|
| The rule on the first trial's ten newest fiscal years of its 406 companies (`data/poc/all-us-adr-0137/years.csv`) | 3,920 fiscal years: 3,058 with a rate, 476 `loss`, 246 `benefit`, 140 `above`. So 862, 22%, have none |
| Companies with no year with a rate | 18: Atlassian, Cloudflare, MongoDB, Snowflake, Zscaler, Roblox, Rivian, CoreWeave and ten others |
| Companies with some years with a rate, and fewer than seven | 90 |
| The 237 fiscal years both trials have | The same verdict, and a rate within one point, in 231. The six are Sempra's years from 2020 to 2025, where the first trial reads the pretax income of the note that adds equity earnings (see "The sixth figure"). Sempra's 2025 is 60% on the statement's line, so it has no rate, and 39% on the note's |

### A year read from two reports

In 14 of the 237 years the file names two different reports for the two amounts. In all 14 the two amounts are the pair one yearly report states: the newest yearly report's in 13, and in Deere's 2017 the pair of the two reports before it, which the newest rounds to the million (971.1 and 3,153.8 million, against 971 and 3,154). No rate is made of two bases, so no check was added.

### What a year without a rate means for the first gate, counted and not decided

At the 16 companies that have all six figures (the runs `op-4`, `pt-3`, `tax-2`, `stays-1`, `cash-2`, `equity-3`), with the return of a year as its operating profit after tax over the average of the invested capital at its two ends:

| Company | Years without a rate | Years above 12%, of those with a return | Worst year with a return |
|---|---|---|---|
| ADP, Intuit, McDonald's, Monster Beverage | none | 10 of 10 | 43.9%, 12.7%, 22.0%, 30.2% |
| Deere | none | 4 of 10 | 6.8% |
| Amazon | 2022 (`loss`) | 9 of 9 | 17.1% |
| PayPal | 2021 (`benefit`) | 9 of 9 | 15.7% |
| PulteGroup | 2017 (`above`) | 8 of 9 | 8.7% |
| Caterpillar | 2016, 2017 (`above`) | 7 of 8 | 8.1% |
| Kroger | 2018 (`benefit`) | 3 of 9 | 7.6% |
| CoStar Group | 2025 (`above`) | 2 of 9 | 0.1% |
| Sempra | 2017, 2025 (`above`), 2018 (`benefit`) | 0 of 7 | 1.5% |
| HP | 2018, 2019, 2023 (`benefit`) | 5 of 5 | 51.0% |
| Ford | six: four `loss`, two `benefit` | 0 of 4 | 1.8% |
| Coeur Mining | nine: five `loss`, four `above` | 1 of 1 | 25.5% |
| Airbnb | 2019 to 2021 (`loss`), 2023 (`benefit`) | 0 of 0 | none |

HP has two more years, 2017 and 2020, and Airbnb three, 2022, 2024 and 2025, in which the invested capital is zero or below, so no return can be worked out whatever the rate.

Whether the first gate passes turns on what such a year counts as at two of the 16. HP has 5 years above 12% of 10: it passes if the years without a return are left out and fails if they count as not above. Coeur Mining has 1 of 10: left out, its one year is every year it has. At Amazon, PayPal, PulteGroup and Caterpillar seven years or more are above 12% either way. Gate 2, the worst year, reads 17.1% at Amazon with 2022 left out; that year is a loss before tax on an operating profit.

### What is not shown by this

- What a gate does with a year without a rate is not decided: it is the first decision of gate 1. It was decided the same day (ADR 0150): see "The first gates: 1, 2 and 13".
- A one-off under the limit keeps its rate: Deere's 42% in 2018, the year of the tax act, against 20% to 31% in its other years.
- A rate from zero to 10% is kept as it is: 289 of the first trial's 3,920 years.
- Sempra's rate is high because its pretax income is the statement's line before equity earnings (the author's rule for pretax income): 45% in 2021 and 41% in 2022, and two years above the limit.
- No company of the 24 has a profit before tax in a year whose statement prints no tax line, so a rate of 0% from such a year is tested on made-up amounts only.

## The first gates: 1, 2 and 13

The three gates that read the return on capital are worked out by code from six saved runs, with no conversation and no request (ADR 0150, which holds the rules, their small examples and what the author chose between): `pyvalue poc2 gates --operating-run op-4 --pretax-run pt-3 --tax-run tax-2 --debt-run stays-1 --cash-run cash-2 --equity-run equity-3 --name first-gates`, on 2026-12-29. The return of a year is `pyvalue.poc2.returns`, the gates are `pyvalue.poc2.gates`. The ledger stays at USD 28.73 of 55.

| Gate | It passes when |
|---|---|
| 1, `return_on_capital_years` | Seven or more of the ten newest fiscal years have a return above 12% |
| 2, `return_on_capital_worst_year` | Every one of the ten has a return of at least 7% |
| 13, `return_on_added_capital` | The rise in after-tax operating profit between the newest year and the fifth before it is at least 12% of the rise in invested capital |

The return of a year is its operating profit after tax over the average of debt plus equity less cash on its last day and on the day before its first. Three rules are the author's, of 2026-12-29:

| Rule | In the 157 fiscal years of the 16 companies |
|---|---|
| A year without a tax rate of its own is taxed at 0% where it has a loss before tax or a tax benefit, and at 50% where its tax is above half its pretax income | 125 years have their own rate. 13 are a loss and 9 a benefit, read at 0%; 10 are above, read at 50% |
| A year whose average invested capital is zero or below has no return. It clears both limits where its operating profit is above zero, and counts against the company where it is not | 10 years: HP's 2017 to 2020 and Airbnb's 2021 to 2025, each with a profit, and Airbnb's 2020, a loss |
| In gate 13, capital that did not rise passes where the after-tax profit rose | None of the 16: where the capital did not rise, at Kroger, the profit fell |

One year more has no return because its opening balance is in no report the trial reads: Airbnb's 2019.

### The 16 companies

| Company | Gate 1: years above 12% | Gate 2: the worst year | Gate 13: on added capital | All three |
|---|---|---|---|---|
| ADP | passes, 10 of 10 | passes, 43.90% | passes, 267.89% | pass |
| McDonald's | passes, 10 of 10 | passes, 22.02% | passes, 34.23% | pass |
| Monster Beverage | passes, 10 of 10 | passes, 30.18% | passes, 22.67% | pass |
| Intuit | passes, 10 of 10 | passes, 12.65% | passes, 21.84% | pass |
| PayPal | passes, 10 of 10 | passes, 15.73% | passes, 39.10% | pass |
| Amazon | passes, 9 of 10 | passes, 9.39% | passes, 13.83% | pass |
| HP | passes, 10 of 10 | passes, 50.96% | fails: the profit did not rise | |
| Caterpillar | passes, 7 of 10 | fails, 1.35% | passes, 52.74% | |
| PulteGroup | passes, 8 of 10 | fails, 6.35% | passes, 12.98% | |
| Kroger | fails, 4 of 10 | passes, 7.61% | fails: the profit did not rise | |
| Deere | fails, 4 of 10 | fails, 6.82% | fails, 1.03% | |
| CoStar Group | fails, 2 of 10 | fails, -0.62% | fails: the profit did not rise | |
| Coeur Mining | fails, 1 of 10 | fails, -32.54% | passes, 25.27% | |
| Sempra | fails, 0 of 10 | fails, 1.48% | fails: the profit did not rise | |
| Ford | fails, 0 of 10 | fails, -5.63% | fails: the profit did not rise | |
| Airbnb | not worked out: 7 fiscal years | not worked out: 7 fiscal years | passes, 663.57% | |

What the author's rules decide here:

| Company | The year | With the rule | Without it |
|---|---|---|---|
| Amazon | 2022, a loss before tax on an operating profit | Read at 0%: 9.39%, the worst year, and gate 2 passes | At 50% it is 4.69%, and gate 2 fails |
| PayPal | 2021, a tax benefit | Read at 0%: 27.72%, the tenth year above 12% | At 50% it is 13.86%, still above; no verdict turns on it |
| PulteGroup | 2017, a tax of 52.4% | Read at 50%: 6.35%, and gate 2 fails | At its own rate it is 6.05%, and fails too. Left out, the worst year is 8.71% |
| Caterpillar | 2016 and 2017, a tax above half | Read at 50%: 1.35% and 5.52%, and gate 2 fails | Left out, the worst year is 8.1% and gate 2 passes |
| HP | 2017 to 2020, on no capital | Four years more above 12%: 10 of 10, and both gates pass | Counted against, 6 of 10: gate 1 fails |

The six companies operating profit was run on and another figure was not are in the two files with every gate not worked out: PACCAR and Insulet have no total debt, Coherent and S&P Global no total debt and no cash, HCA Healthcare and Chevron none of the three balances. They were run afterwards: see "The six companies run afterwards" below. The files have 217 fiscal years and 66 rows of gates: `data/poc2/worked/first-gates/returns.csv` and `gates.csv`. The command run twice writes the same bytes.

### The gates against what was counted before

| Measure | Found |
|---|---|
| The verdicts of the 16 against the count made by hand before the code (ADR 0150) | The same at all 16 |
| The returns of the years with a rate of their own against the table of "What a year without a rate means for the first gate": the years above 12% and the worst year | The same at all 16 |
| The same code on the first trial's figures of the same 16 (`data/poc/all-us-adr-0137/years.csv`, with cash as cash and short-term investments, and debt that has no amount as zero) | The same verdict in 48 of 48 gates |
| The same code on the first trial's 406 companies | 366 have ten fiscal years. 170 pass gate 1, 153 gate 2 and 213 gate 13; 130 pass gates 1 and 2, and 85 all three |

### The blind readings in place of the run's amounts

Of the 660 blind readings of the six figures, 236 are of an amount a gate reads: a fiscal year of a flow, or a balance on a year end. The gates were worked out again with each of the 236 in place of the run's amount.

| | Found |
|---|---|
| Readings that differ from the run by more than 5% | 7: Caterpillar's operating profit of 2016 and its cash at the ends of 2016 and 2025, Coeur Mining's three figures of 2016, restated later, and the operating profit of 2016 of Chevron, which is not among the 16. Each is recorded with its figure above |
| Verdicts that change | None |
| Values that change | Six: gate 13 at ADP (267.89% to 223.42%), McDonald's (34.23% to 36.44%), Caterpillar (52.74% to 42.49%) and Intuit (21.84% to 21.37%); gate 2 at HP (50.96% to 50.77%) and Caterpillar (1.35% to 0.57%) |

### Verdicts near a limit

A value close to its limit is where one figure a little off changes a verdict.

| Within | Company | Gate | Value | Does the shortlist turn on it |
|---|---|---|---|---|
| 5% of the limit | Deere | 2, fails | 6.82% against 7% | No: gate 1 fails with 4 of 10 |
| 10% | Caterpillar | 1, passes | 7 of 10, the seventh year at 12.77% | No: gate 2 fails on 2016 |
| 10% | Kroger | 2, passes | 7.61% | No: gate 1 fails with 4 of 10 |
| 10% | PulteGroup | 2, fails | 6.35% | Yes: with gate 2 passed it would pass all three |
| 10% | PulteGroup | 13, passes | 12.98% against 12% | Only together with gate 2 |

### The six companies run afterwards

On 2026-12-30 the author asked for the figures the six companies missed: total debt at all six, cash at Coherent, S&P Global, HCA Healthcare and Chevron, and equity at HCA Healthcare and Chevron. They were twelve conversations on `claude-haiku-5-5` at high effort, all kept, for USD 0.28; the ledger stands at USD 29.01. No conversation on the kind of company was held.

The three runs are new ones: `stays-2`, `cash-3` and `equity-4`. The saved answers of `stays-1`, `cash-2` and `equity-3` were copied into them and replayed with no request, so each new run holds the old run's companies and the new ones, and a gate reads every company from one run a figure. The old runs are as they were, and the rows of their companies are the same in the new runs. Each of the six has an amount on every wanted day.

The gates on these runs are in `data/poc2/worked/gates-22/` (`--debt-run stays-2 --cash-run cash-3 --equity-run equity-4 --name gates-22`): 22 companies, and the rows of the 16 are the same as in `first-gates`.

| Company | Gate 1: years above 12% | Gate 2: worst year | Gate 13: added capital |
|---|---|---|---|
| HCA Healthcare | passes, 10 of 10 | passes, 14.50% | passes, 36.82% |
| S&P Global | passes, 7 of 10 | fails, 6.49% | fails, 4.93% |
| PACCAR | fails, 6 of 10 | fails, 5.07% | passes, 14.22% |
| Insulet | fails, 3 of 10 | fails, -11.87% | passes, 29.87% |
| Chevron | fails, 2 of 10 | fails, -4.00% | passes, 36.24% |
| Coherent | fails, 0 of 10 | fails, -0.93% | fails, 7.19% |

Of the 22 companies, seven now pass all three gates: the six above and HCA Healthcare. Airbnb alone is not worked out, for its seven fiscal years.

| Check | Result |
|---|---|
| Blind readings | None of the twelve figures was read blind: the readings of total debt, cash and equity do not hold these companies for these figures |
| The first trial's figures at the fiscal year ends | 11 of 11 agree within 5% at every company and figure but one |
| The one that differs: cash at HCA Healthcare, 1 of 11 | The first trial adds the current investments of its insurance subsidiaries (147 million in 2019, 103 million in 2025); the second trial leaves them out, as money set aside for claims. On capital of 25 to 43 billion it moves a return by less than 0.1 of a point |

| Near a limit | Company | Gate | Value | Does the shortlist turn on it |
|---|---|---|---|---|
| Within 5% | PACCAR | 1, fails | 6 of 10, the seventh year (2021) at 11.83% against 12% | Only together with gate 2 |
| Within 10% | S&P Global | 2, fails | 6.49% in 2023 against 7% | No: gate 13 fails at 4.93% |

PACCAR's gate 2 fails on one year, 2016, whose tax was 53.85% of its pretax income: read at 50% the year is 5.07%, at its own rate 4.68%. Left out, the worst year is 8.93% and gate 2 passes. So PACCAR is kept off the shortlist by two years, 2016 and 2021.

### What is not shown by this

- PulteGroup is kept off the shortlist by one year, 2017, whose tax of 52% is the tax act's one-off charge. At the rate of the year before, 35.5%, the year is 8.2% and gate 2 passes. The cap of 50% is the author's rule; a one-off under the cap keeps its own rate, as Deere's 42% in 2018.
- Gate 13 passes on the way back from a loss. Airbnb's after-tax profit rose from a loss of 3.6 billion in 2020, on 0.8 billion of added capital: 663.57%. Coeur Mining passes it with one year of ten above 12%. The gate is one of fourteen, and neither company passes gate 1.
- Caterpillar's operating profit of 2016 is 1,162 million in the run, as a later report restates it, and 498 million on the page of its year (see "The fifth figure"). Either way the year is far below 7%.
- A company left out by its kind is not joined to the gates: none of the 16 is one.
- No company of the 16 turns on capital that did not rise. The rule is tested on made-up amounts; on the first trial's figures it passes 38 of the 366 companies, seven of which pass gates 1 and 2: Adobe, Agilent, Altria, Expeditors, Fortinet, VeriSign and Verisk.
- Nothing was read blind again: the gates divide figures that were each read blind before.

## Every tag in the opening

Built on 2026-12-30, phase 2 of [ADR 0151](adr/0151-a-conversation-opens-with-every-unique-tag-of-the-companys-reports.md). No request was made, and no run has been held with it.

A conversation's opening is what it was, with one list added below its tables and before the requests it may take: every tag of the company's reports, each once (`pyvalue.poc2.tags`). The list is the same for every figure. The sentence that counted the lines an opening leaves out is gone. The doubts are not touched.

| What | How |
|---|---|
| What a tag of the list is | An amount of money in a report's currency, for a day or a period that a statement of the report shows: what an answer can be read from. Share counts and amounts per share are not read by the trial, and a report in pages only has no tags. Since ADR 0168 the conversation on the share count is held on the reports read in shares, and its list is of the tags that count shares, with no tag of money |
| One row a tag | A company's own tag under two prefixes is one row. A tag that states a balance in some reports and an amount for a period in others is two rows, each saying which: Sempra has six such, Ford one |
| Where a tag stands | Under the first statement that shows it in any report: balance sheet, income statement, cash-flow statement, else notes |
| What a row says | Printed name, tag, a balance on a day or an amount for a period, the first and the last date, and the newest amount. For a period that is the amount of the longest period ending on the last date, with its months |
| A tag stated for parts of the company only | A row of a last group, with where it stands and how many parts. `show_lines_over_time` shows the parts |
| The words | Each figure's words say that the tables are picked by the lines' names and that the list is for a line they do not show. They no longer say that the tables are every line there is |
| The versions | Total debt 3, short-term debt 6, cash 4, equity 5, operating profit 5, pretax income 3, income tax 2. A run under an old run's name finds no saved answer and asks again |

The opening on cash, built from the saved reports:

| Company | Tags | Of them in notes only | Stated for parts only | The list, in characters | The opening |
|---|---|---|---|---|---|
| Airbnb | 382 | 278 | 70 | 72,800 | 76,700 |
| PayPal | 561 | 407 | 172 | 123,400 | 131,800 |
| Caterpillar | 595 | 468 | 277 | 143,600 | 149,200 |
| Ford | 521 | 364 | 517 | 163,200 | 169,300 |
| Sempra | 968 | 651 | 863 | 284,600 | 291,000 |

What these are in tokens is measured under "Checked with no request" below. The counts differ from those of ADR 0151 by the tags that state both a balance and a period's amount, and by one tag of Ford's, its cash, cash equivalents and short-term investments, which a note states for the company and a balance sheet prints by parts: it stands on the balance sheet.

### Checked with no request

Checked on 2026-12-30, phase 3 of ADR 0151, from the saved reports, the 762 saved conversations on a figure and the ledger. No model was asked. The scripts were run once and are not in the repository.

| # | Check | Result |
|---|---|---|
| 1 | Every tag a saved, kept answer names is in the list of its company | 757 answers name 3,876 tags. None is missing |
| 2 | Every saved answer judged by the code before phase 2 (`f717460`) and by today's | 762 answers: the same verdict and the same words from code for every one, byte for byte. 18 are refused by both for their form: answers on short-term debt of the first runs in which two lines hold for the same days, refused since ADR 0140 |
| 3 | Every opening built | 434: the 62 companies a run can name, by 7 figures. 29 of the 62 have a saved conversation |
| 4 | The newest conversation of every company and figure priced again with the larger opening | 144 conversations of 575 requests: USD 10.62 for one pass of the six figures, where they cost USD 4.18. The largest request is 339,463 tokens, in a window of 1,000,000 |

**Tokens are measured, not guessed.** The ledger gives the first request of a saved conversation in tokens, and the saved conversation its opening in characters. Fitted within each run and figure, a token is 1.94 characters of an opening that holds a list of every line (111 conversations of 9 runs, with a spread of 422 tokens around the fit) and 1.82 characters of an opening of tables (580 conversations of 30 runs, a spread of 114). The words and tools of a figure are 5,600 to 8,200 tokens. So an opening is about a quarter more tokens than the 2.4 characters a token of ADR 0151 gave.

The first request of each figure, in tokens, over the 62 companies:

| Figure | Median | Smallest: Reddit | Largest: Sempra | Start above 100,000 |
|---|---|---|---|---|
| Total debt | 66,700 | 27,300 | 171,800 | 8: Berkshire Hathaway, Charles Schwab, Deere, Duke Energy, Ford, Northern Trust, Sempra, Warner Bros. Discovery |
| Short-term debt | 67,500 | 27,400 | 186,700 | 9: those, and Ares |
| Cash | 62,400 | 24,300 | 156,200 | 3: Deere, Northern Trust, Sempra |
| Equity | 61,800 | 24,600 | 158,000 | The same 3 |
| Operating profit | 63,700 | 24,700 | 158,600 | The same 3 |
| Pretax income | 62,200 | 24,500 | 156,700 | The same 3 |
| Income tax | 61,100 | 24,200 | 154,800 | The same 3 |

One pass priced again. For each company and figure the newest saved conversation is taken with its own rows of the ledger; the growth of the opening is added to the prompt of every request, written to the cache by the first and read from it after; and each request is priced as the ledger prices it (`pyvalue.poc.agent.model.cost`), at five times above 100,000 tokens:

| Figure | Conversations | Requests | As held | With the list | Requests above 100,000 tokens, as held and with the list |
|---|---|---|---|---|---|
| Total debt | 24 | 239 | USD 2.41 | USD 4.87 | 77 and 182 |
| Cash | 24 | 101 | 0.53 | 1.79 | 8 and 50 |
| Equity | 24 | 29 | 0.07 | 0.47 | 0 and 3 |
| Operating profit | 22 | 97 | 0.82 | 1.99 | 12 and 45 |
| Pretax income | 24 | 72 | 0.29 | 0.97 | 3 and 21 |
| Income tax | 26 | 37 | 0.06 | 0.53 | 0 and 9 |
| All six | 144 | 575 | 4.18 | 10.62 | 100 and 310 |

- **It fits.** Claude Haiku 5.5 has a window of 1,000,000 tokens (Anthropic's page of the model, read on 2026-12-30). The largest request priced, Sempra's on total debt, leaves 596,537 tokens under the window less a reply of 64,000. The ledger's own largest request was 372,496 tokens.
- **Most of the added cost is the second price list.** 310 of the 575 requests are above 100,000 tokens with the list, where 100 were.
- **The pricing is the ledger's.** With no growth added it gives back the USD 4.18 the ledger wrote for these requests.
- One saved conversation matches no rows of the ledger: Coeur Mining's on operating profit was held twice in the run `op-4`. It is left out of the fit, and the company is priced from its conversation of the run before, under the same words.

### The runs with the list

Run on 2026-12-30, phase 4 of ADR 0151: each of the six figures asked once more for the companies of its last run, under the opening that ends with every tag. 144 conversations on 28 companies, Claude Haiku 5.5 at high effort, no conversation on the kind of company. USD 9.62, which phase 3 had priced at 10.62. McDonald's total debt was asked a second time the same day, after a fault of the code was mended (below), for 12 cents: the ledger stands at USD 38.75 of 55. The tables are as the runs stand after it.

| Figure | Run, and its last run | Kept | Agrees with the blind readings, then and now | Days or periods the same in both runs | Requests, then and now | Cost, then and now |
|---|---|---|---|---|---|---|
| Cash | `cash-4`, `cash-3` | 24 of 24 | 92 and 91 of 100 | 997 of 1,022, 13 more within 5% | 101 and 118 | USD 0.53 and 1.79 |
| Total debt | `debt-3`, `stays-2` | 24 of 24 | 88 and 89 of 90 | 1,017 of 1,022, 3 more within 5% | 239 and 239 | 2.41 and 4.86 |
| Equity | `equity-5`, `equity-4` | 24 of 24 | 110 and 110 of 110 | All 1,022 | 29 and 34 | 0.07 and 0.48 |
| Operating profit | `op-5`, `op-4` | 22 of 22 | 100 and 100 of 110, 7 inside a longer row | 1,104 of 1,158, 44 more within 5% | 98 and 57 | 0.71 and 1.07 |
| Pretax income | `pt-4`, `pt-3` | 24 of 24 | 114 and 114 of 120, 5 inside a longer row | All 1,266 | 72 and 62 | 0.29 and 0.98 |
| Income tax | `tax-3`, `tax-2` | 26 of 26 | 122 and 122 of 130, 7 inside a longer row | All 1,363 | 37 and 41 | 0.06 and 0.40 |

285 of the 551 requests were above 100,000 tokens, and the largest was 362,395 (Ford, total debt).

**The gates.** Gates 1, 2 and 13 were worked out from the six new runs (`data/poc2/worked/gates-22-list/`) and held against those of the last runs (`gates-22`), on the 22 companies that have all six figures. Of 66 verdicts, none changed. Five values moved under an unchanged verdict: McDonald's gate 13 from 34.23 to 36.44, PulteGroup's gate 13 from 12.98 to 13.45 and its worst year from 6.35 to 6.37, HP's worst year from 50.96 to 50.99, Intuit's gate 13 from 21.84 to 21.81.

As the run first ended, three verdicts had changed, all McDonald's: it had passed gates 1, 2 and 13 and was not worked out, for its total debt had no amount.

**McDonald's was a fault of the code, and not a reading.** Total debt is read by all three gates, in invested capital. In its twelfth request the agent called `submit` twice in one reply: first with its answer, which `try_lines` had just said code would keep, and then with no line at all and the reason "placeholder". The loop carries out every call of a reply (`pyvalue.poc.agent.loop.talk`), and the worker took the last answer given as the conversation's end (`pyvalue.poc2.work`), so the kept answer was replaced by a refused one.

It was mended the same day. The first answer code can keep is the conversation's answer, wherever it stands in the reply: once an answer is kept, a later one is not read, on a figure and on the kind of company alike. The loop still carries out every call, which is what lets an answer be read that stands behind an empty one or behind a third one refused. The lost conversation is kept beside the run's answers under a name code does not read, ending in `.double-submit`. McDonald's was asked again: twelve requests, one answer, kept. It gives the last run's amount on 43 of the 44 days, and on 2025-12-31 it gives 39,973 million, the blind reading's own amount, where the last run gave 40,698.

Six of the 1,120 saved conversations of the second trial hold a reply with two answers, or with a call after an answer; none of the first trial's 3,254 does. Three are a real answer followed by an empty one called "placeholder": Ford on cash, Northern Trust on total debt and McDonald's. Only McDonald's result was changed by it. An empty answer still counts as one of the three an agent may give, which cost Ford and Northern Trust one attempt each and no result: that is left as it is.

**What moved against the blind readings**

| Figure | Reading | Then | Now | Why |
|---|---|---|---|---|
| Total debt | McDonald's, 2025-12-31 | 40,698 million, agreed within 5% | 39,973, agrees to the dollar | The new answer reads that day from its long-term debt alone |
| Total debt | Amazon, 2017-06-30 | 8,746 million, differed | 11,819, agrees to the dollar | The answer names Amazon's financing-lease obligations of 2017, which its reports state only by kind of debt: a tag stated for parts only, which the list shows and no opening showed before. 2017-09-30 rises from 25,747 to 30,286 for the same reason. Both are quarter ends, which no gate reads |
| Cash | Caterpillar, 2018-03-31 | 7,888 million, agreed | 8,964, differs | `cash-3` read that day and the next quarter without the securities it counted on every other day. `cash-4` quotes both days from the page with them. The blind reader leaves those securities out on all five days of Caterpillar, a difference of judgement already on record |

**What the list was used for.** The tags an answer names that the tables of its opening do not show:

| Figure | The last run | The new run | The new ones |
|---|---|---|---|
| Cash | 6 | 11 | The cash of a business held for sale at Kroger, S&P Global, Deere and Sempra: tags stated only for a disposal group, which no opening showed before. Kroger about 15 million, Deere about 110 million |
| Total debt | 20 | 21 | Amazon's capital lease obligations of 2017, stated only by kind of debt. The others are the kinds of tag the last run named too, which it found with a search |
| Operating profit | 2 | 1 | None |
| Equity, pretax income, income tax | 0 | 0 | None |

PayPal's cash of its early years is read from the note's marketable securities now, and no longer from the general line of long-term investments: 5,707 million on 2015-12-31, the blind reading's own amount, where the last run gave 5,759. Its year ends of 2016 and 2017 are about 8% lower than in the last run. No gate verdict of PayPal's changed.

### What these runs say

- **The agent reads as well with the list as without it.** Equity, pretax income and income tax are the same on every day and period. Operating profit agrees as before. Cash is one reading lower for a day that is now read like its neighbours. Total debt is one reading higher.
- **The list found little on this sample that was not found before.** What is new is small: cash held for sale at four companies, and Amazon's financing-lease obligations on two quarter ends of 2017. That is what phase 3 expected: the list is insurance for names the sample does not use.
- **It costs 2.4 times as much**: USD 9.62 for the pass, and 12 cents more for McDonald's second conversation, against 4.07 for the same conversations before. The requests are no more: 551 against 576.
- **One run a figure was held.** A difference of one reading is within what two runs of the same words differed by before.

### What is not shown by this

- Whether the list finds a line on a company outside the sample that the names would have missed. No company of the 28 has such a line.
- What a second run of the same words would give. The pass was held once.

## A figure that cannot be below zero

Built on 2026-12-30, phase 2 of [ADR 0152](adr/0152-a-figure-that-cannot-be-below-zero-is-never-kept-below-zero.md). No request was made, and no run has been held with it.

**The kind of a figure.** `FigureSpec.never_below_zero` reads the list of ADR 0052 (`pyvalue.statements.figures.NEVER_NEGATIVE`) by the figure's name. Total debt, short-term debt and cash cannot be below zero. Equity, operating profit, pretax income and income tax can.

**What code does with it**, for a figure of a day:

| Case | Key | Effect | What the agent is told |
|---|---|---|---|
| The figure is below zero on a wanted day | `below_zero` | Refused. No reason keeps the answer | The days, the first day's amount and the lines it was read from, the report to look at, and what it can do |
| A line read that a report states below zero | `below:<line>`, one a line; a part of the company is a line of its own | A reason | The days, the amount stated on the first, whether the answer adds the line or takes it away and what the figure comes to there, the report to look at, and what it can do |

What it can do: give the line the sign that counts it as the page shows for those days alone, quote the whole figure from the page, name another line, let no line hold for those days, or, for the doubt, say why the answer is right as it stands. Code turns no sign itself. A number quoted from a page is one amount for the day and is not asked about as a line; a day it puts below zero is refused.

**The sign of a day's line.** A line the answer takes away was read rightly and written with a plus: in the files of a day and in the view of its answer the agent is shown. Both write the minus now, as they did for a period (`reading.written_lines`).

**On the one case of the sample**, McDonald's saved answer on cash from `cash-4`, replayed with no request:

| Day | As the file wrote it | As it is written now | Cash |
|---|---|---|---|
| 2016-12-31 | Cash and equivalents + cash of businesses held for sale | Cash and equivalents - cash of businesses held for sale | 1,397.4 million, unchanged |
| 2017-03-31 | The same | The same | 2,547.0 million, unchanged |

The answer has the doubt `below:us-gaap:DisposalGroupIncludingDiscontinuedOperationCashAndCashEquivalents` and no reason under it, so code does not keep it until the company is asked again. The files of `cash-4` on disk are not rewritten.

**Not built.** The same for a figure of a period: none of the three built so far cannot be below zero.

### Checked with no request

Checked on 2026-12-30, phase 3 of ADR 0152, from the saved reports and the 906 saved conversations on a figure, of 51 runs. No model was asked. Each saved answer was judged twice from what the agent wrote, by the code before phase 2 (`0ba8f7e`) and by today's (`d696edd`), and the files a run would write for it were compared byte for byte: the figure's days or periods, the doubts, the lines, the quoted numbers and the outcome. The scripts were run once and are not in the repository.

| # | What was looked for | Result |
|---|---|---|
| 1 | Answers the same in every file | 878 of 906 |
| 2 | Answers not in today's form, by both versions | 18: the first runs on short-term debt, in which two lines hold for the same days (ADR 0140) |
| 3 | Answers refused now for a figure below zero | None |
| 4 | Answers with the new doubt | 6: McDonald's on cash, in each of the six runs that asked it |
| 5 | Answers where only the sign of a line is written otherwise | 4 |
| 6 | Any other difference | None |

**The new doubt.** In every one of its six conversations on cash the agent took the cash of McDonald's businesses held for sale away, so that it adds: no run read the two days too low. Each answer was kept, and is not kept now, since it has no reason under the new key.

| Run | Days the line is stated below zero | Cash on 2016-12-31 |
|---|---|---|
| `cash-1` | 2016-12-31 | 1,397.4 million |
| `cash-2`, `cash-3`, `cash-4`, `cash-picked-1`, `cash-picked-2` | 2016-12-31 and 2017-03-31 | 1,397.4 million |

**The sign written.** 35 rows of a day now write a minus where a plus stood. No amount changed. 17 are McDonald's, above. The other 18:

| Company and figure | Run | Rows | The line taken away |
|---|---|---|---|
| HP, cash | `cash-1`, `cash-picked-1` | 1 and 11 | Restricted debt securities, out of its securities. Stated above zero: a deduction, and not asked about |
| Sempra, cash | `cash-4` | 5 | The restricted cash of a business held for sale, out of that business's cash. Stated above zero |
| McDonald's, equity | `equity-picked-1` | 1 | Equity itself on 2018-03-31, the sign an agent turned wrongly (ADR 0144). Equity can be below zero, so the rule of ADR 0152 says nothing of it; the later runs read the day rightly |

**A check on the check that did not hold as planned.** The plan expected the code before phase 2 to give every saved answer the verdict saved with it. It gives 32 another: kept when they were held, not kept by the code of today. They are answers of older runs, refused or doubted by checks added since: a low stretch, an interest line, a part of the company, a line left out. Both versions agree on all 32, and none is in the newest run of its figure. So they say nothing of phase 2.

**What this left.** One company's newest answer was not kept: McDonald's on cash.

### McDonald's asked again on cash

On 2026-12-30, on the author's word, the run `cash-4` was repeated for its 24 companies with McDonald's saved answer put aside under a name code does not read, ending in `.before-adr-0152`. The other 23 answers were judged again with no request. Claude Haiku 5.5 at high effort.

| | |
|---|---|
| Requests | 7, all of McDonald's conversation on cash |
| Cost | USD 0.02; the ledger stands at USD 38.78 of 55 |
| The answer | The same lines as before: cash and equivalents on every day, and on 2016-12-31 and 2017-03-31 the cash of the businesses held for sale taken away, so that it adds |
| Verdict | Kept: all 24 answers of the run are |
| Cash | The same amount on every one of the run's 1,022 days, so no gate can have changed |
| Rows of `cash.csv` written otherwise | 7: McDonald's two days and Sempra's five, each with the minus of a line taken away |

The agent's reason under the new doubt, as the run's `doubts.csv` holds it:

> "The page prints this held-for-sale cash with the reconciliation sign: (174.0) at end of 2016 and (134.8) at 2017-03-31. The 2016 cash-flow total (7,685.5 less 6,288.1 = 1,397.4) equals balance-sheet cash 1,223.4 plus 174, and the Q1 2017 change of 39.2 takes 174 to 134.8. So the minus sign here makes the cash +174 and +134.8, which is right; the answer is correct as it stands."

No blind reading is on either day. The agent's check by the cash-flow statement is the only one made, and no person has read the page.


## The eighth figure: revenue

The total the income statement takes its costs off, as printed (ADR 0153, which holds its rules, its doubts and what changed while it was built). Its description is `pyvalue.poc2.revenue`. Three runs on 2026-12-31, Claude Haiku 5.5 at high effort, USD 2.39; the ledger stands at USD 41.17 of 55. Gates 3, 4 and 5 read revenue, and with operating profit it is all that gate 5 reads.

The author's choices of that day, each asked on a made-up statement: sales 100, finance and interest income 10, other income 5, a total of 115, and excise taxes of 15 among the costs.

| Choice | On the example |
|---|---|
| Revenue is the total the costs are taken off, with the finance income and the other income the statement adds into it | 115 |
| An excise tax printed among the costs is not taken off | 115, not 100 |
| It is tried on 28 companies: income tax's 26, with Altria and Blackstone | |

So revenue can be below zero, and the list of ADR 0052 stays as it is.

| Measure | `rev-picked-1` | `rev-1` | `rev-2` |
|---|---|---|---|
| Version of the words | 1 | 1 | 1 |
| Companies | 23 picked | 28 | 28 |
| Answers kept | 23 | 28 | 28 |
| Readings that agree | 109 of 115 | 133 of 140 | 133 of 140 |
| Readings that differ | 0 | 1 | 1 |
| Quarter inside a longer row | 6 | 6 | 6 |
| Cost | USD 0.76 | USD 0.93 | USD 0.70 |

**No word was tuned.** The first run kept every answer and differed from no reading, so the words stayed as first written.

**The reading that differs is no error of reading.** Coeur Mining's 2016 is 665.8 million on the page of its year, and 571.9 million in its report for 2017, which took the revenue of a mine it was selling out as discontinued operations. The later report wins. Of the 25 readings at the five drawn companies the other 24 agree, in both runs.

**Two runs on the same words** give the same in 1,466 of 1,471 quarters, years and twelve months. The five are Intuit's fiscal 2017. One run reads the year as a later report restated it, 5,196 million, and leaves its four quarters inside the year. The other reads the year and its quarters as first printed, 5,177 million. The two are 0.4% apart, which is inside the 0.5% that code takes for rounding, so `top` let both stand. By the rule that the latest report wins, the first is the right one.

**What the answers are**, in `rev-2`:

| Company | The answer | What it gives |
|---|---|---|
| Chevron | "Total revenues and other income", one tag | 189,031 million for 2025, with its income from affiliates and its other income in it, as the author chose |
| Deere, Caterpillar, Ford | The total of sales and revenues | With the lending arm's income |
| Altria | "Net revenues", whose tag changed in 2018 | 23,279 million for 2025: the excise taxes are not taken off |
| Blackstone | "Total revenues" | 3,076 million below zero in the first quarter of 2020, kept as printed and with no question |
| HCA Healthcare | Revenues after the provision for doubtful accounts until 2017, the total of revenues since | The line after the statement's own deduction |
| PACCAR | The total its reports tag for the whole company | Its statement prints two blocks and no such line. The blind readers added the blocks, and came to the same amounts |
| PulteGroup | Two tags in one line | Its quarterly reports tag the total one way and its yearly ones another. Kept since the change of `twice`, below |
| Yum! Brands | The revenue of the continuing operations, stated by a part, until 2016; the line of the whole company from 2017 | As for income tax |
| Revolution Medicines | One tag | Zero in nine periods, where its reports tag a zero and the page prints a dash. No period needed 'none' |

Eleven answers are one line, twelve two, three three and two four. Every line is a sum, and a second line is nearly always there because the tag of the one line changed.

**The check on the line the costs are taken off.** A report's own sum says which line it takes its costs off (`pyvalue.poc2.revenue_sums`). Judged with no request before any run:

| Answer tried at each of the 28 | Code |
|---|---|
| The line the newest report that states a year takes its costs off, for each fiscal year; made by code at 27 companies, written by hand at PulteGroup | Kept at 28, with no doubt. All 275 fiscal years agree with the first trial within 0.5% |
| The same lines with the sign turned | Refused at 28 |
| The 65 other lines the tables show, each alone: one kind of revenue, a business's revenue, a note's revenue from contracts, revenue before a deduction | All refused |
| 'none' for every period | Refused at 28 |

The sums tell the line in 1,038 of the 1,200 yearly and quarterly reports. They tell least at PACCAR (8 of 44 reports), Sempra (10) and PulteGroup (22), whose costs are stated by business only. In `rev-2` a sum was asked for 930 of the 1,316 quarters and fiscal years read, 222 of the 275 fiscal years among them. Most of the others are fourth quarters, which no report states by itself. It refused none.

**What step 4 changed**, each found with no request (ADR 0153, "What changed while it was built"):

| Found | Changed |
|---|---|
| PulteGroup's right answer was refused: it names a total and a line that the sums of another report add into it, and no period reads both | For a figure of a period, `twice` refuses only a period that reads both. None of the 379 saved answers on operating profit, pretax income and income tax is judged otherwise |
| None of PACCAR's 44 reports told the line: the costs taken off are a subtotal that no line states | The subtotal is added up by the report's own sum of it. Eight reports tell the line |
| Chevron's tables held 52 lines in 25,500 characters: its notes split a revenue stated by product again by segment and by country | A part of a part is not listed. Six lines in 6,600 characters |
| An answer made of each year's own yearly report was refused at Insulet: its report for 2022 states 2021 again as a revenue of 1,040.6 million and a revenue from a related party beside it, 1,098.8 in all | Nothing: `top` named the total. It is the case the check is for |

One period is below zero in every run, and it is stated so: Blackstone's first quarter of 2020. None is worked out below zero, so no doubt was built for one.

### Revenue against the first trial

Of the 275 fiscal years both have, `rev-2` agrees with the first trial within 0.5% on all 275.

### What revenue costs

| A company, on average | Income tax, `tax-2` | Revenue, `rev-picked-1` | Revenue, `rev-1` | Revenue, `rev-2` |
|---|---|---|---|---|
| Requests | 1.4 | 2.0 | 2.3 | 2.0 |
| Tokens written by the model | 3,300 | 12,900 | 14,200 | 11,700 |
| Tokens read from the cache | 22,500 | 93,800 | 114,400 | 86,100 |
| Cost | USD 0.0025 | USD 0.033 | USD 0.033 | USD 0.025 |

Income tax was run before every opening ended with the list of every tag (ADR 0151), which is most of the difference. 14 or 15 of each run's conversations end with the first reply. One long conversation is between a sixth and over a third of a run's cost: ADP's took eight requests and USD 0.28 in the first run, Ford's six and USD 0.15 in the second, Coeur Mining's nine and USD 0.20 in the third. ADP's quoted from pages the quarters that the table shows as a dash, which the words say not to do, and code refused them. Sempra's opening is above 100,000 tokens, so its one request costs USD 0.10.

### What is not shown by this

- **'none' was never needed.** Revolution Medicines' reports tag a zero where the page prints a dash, so a period whose statement prints no revenue line (decision 5 of ADR 0153) is tested on made-up reports only.
- **A statement that prints its revenues one by one, with no total and no tag for the whole company**, is tested on made-up reports only. PACCAR's reports tag the total.
- **Berkshire Hathaway's newer statements print its investment gains below its total of revenues**, and take the costs off the two together; its statements of 2016 and 2017 have the gains inside the total. The run and the blind reader both read the total as printed, so the older years hold gains that the newer ones do not.
- **A restatement under half a percent passes `top`**, as Intuit's fiscal 2017 did.
- **Six readings cannot be compared**: the quarter is inside a year a later report restated without its quarters.
- **No gate is worked out.** What a margin means on a revenue of zero or below is decided with gate 5.
- **The blind readers were given the author's rules.** They are no test of the rules themselves: 17 readings have a second reading that the rules do not call for.

## Gate 5: the lowest operating margin

Gate 5, `operating_margin_floor`, is worked out by code from two saved runs, operating profit and revenue, with no conversation and no request ([ADR 0154](adr/0154-the-second-trial-works-out-gate-5.md), which holds the rules and their small example): `pyvalue poc2 gates --operating-run op-5 --pretax-run pt-4 --tax-run tax-3 --debt-run debt-3 --cash-run cash-4 --equity-run equity-5 --revenue-run rev-2 --name gates-22-margin`, on 2026-12-31. The margin of a year is `pyvalue.poc2.margins`; the gate is in `pyvalue.poc2.gates`, beside gates 1, 2 and 13, and one file holds the four gates of a company. The ledger stays at USD 41.17 of 55.

| Rule | In the 154 fiscal years the gate reads at the 22 companies |
|---|---|
| The margin of a fiscal year is its operating profit over its revenue. The gate passes where the lowest margin of the seven newest fiscal years is at least 5% | All 154 have a margin |
| A year whose revenue is zero or below has no margin, and fails the gate | None |
| A company with fewer than seven fiscal years that follow one another has no verdict | None: Airbnb has exactly seven |
| Where a figure of a year has no amount, the gate fails on one sure year below 5%, and is otherwise not worked out | None |

### The 22 companies

| Company | Gate 5: the lowest margin | In the year to | Gates 1, 2 and 13 | All four |
|---|---|---|---|---|
| McDonald's | passes, 38.13% | 2020-12-31 | pass | pass |
| S&P Global | passes, 32.17% | 2023-12-31 | 1 passes, 2 fails, 13 fails | |
| Monster Beverage | passes, 25.11% | 2022-12-31 | pass | pass |
| ADP | passes, 21.97% | 2020-06-30 | pass | pass |
| Intuit | passes, 20.20% | 2022-07-31 | pass | pass |
| Deere | passes, 14.43% | 2020-11-01 | 1 fails, 2 fails, 13 fails | |
| PayPal | passes, 13.94% | 2022-12-31 | pass | pass |
| HCA Healthcare | passes, 13.61% | 2020-12-31 | pass | pass |
| PulteGroup | passes, 13.12% | 2019-12-31 | 1 passes, 2 fails, 13 passes | |
| Caterpillar | passes, 10.91% | 2020-12-31 | 1 passes, 2 fails, 13 passes | |
| Sempra | passes, 10.48% | 2021-12-31 | 1 fails, 2 fails, 13 fails | |
| PACCAR | passes, 9.71% | 2020-12-31 | 1 fails, 2 fails, 13 passes | |
| HP | passes, 5.13% | 2026-10-31 | 1 passes, 2 passes, 13 fails | |
| Insulet | fails, 2.88% | 2022-12-31 | 1 fails, 2 fails, 13 passes | |
| Amazon | fails, 2.38% | 2022-12-31 | pass | |
| Kroger | fails, 1.28% | 2026-01-31 | 1 fails, 2 passes, 13 fails | |
| Coherent | fails, -1.33% | 2023-06-30 | 1 fails, 2 fails, 13 fails | |
| CoStar Group | fails, -2.22% | 2025-12-31 | 1 fails, 2 fails, 13 fails | |
| Ford | fails, -4.90% | 2025-12-31 | 1 fails, 2 fails, 13 fails | |
| Chevron | fails, -7.13% | 2020-12-31 | 1 fails, 2 fails, 13 passes | |
| Coeur Mining | fails, -46.87% | 2019-12-31 | 1 fails, 2 fails, 13 passes | |
| Airbnb | fails, -106.27% | 2020-12-31 | 1 and 2 not worked out, 13 passes | |

13 pass and 9 fail. Six pass all four gates: McDonald's, Monster Beverage, ADP, Intuit, PayPal and HCA Healthcare. **Amazon is the one company gate 5 takes off the list of those that pass gates 1, 2 and 13**: its operating profit of 2022 is 2.38% of its revenue.

### The gate against what was counted before

| Measure | Found |
|---|---|
| The verdicts, the values and the lowest years of the 22 | Those counted by hand before the code (ADR 0154), 22 of 22 |
| The rows of gates 1, 2 and 13, and `returns.csv` | The same bytes as in `data/poc2/worked/gates-22-list/`, made from the same six runs |
| The same rule on the first trial's figures for the same 22 | The same verdict, 22 of 22 |
| The same rule on the first trial's 406 companies | 223 pass, 165 fail, 18 have fewer than seven years |
| The command run twice | The same bytes in `returns.csv`, `margins.csv` and `gates.csv` |

### The blind readings in place of the run's amounts

46 blind readings fall on a fiscal year the gate reads, 23 of operating profit and 23 of revenue, at least one at every company. 45 are the run's amount to the unit. The other is PulteGroup's operating profit of 2025, read 1.5% lower. With each reading put in place of the run's amount, no verdict and no value changes: PulteGroup's lowest year is 2019.

### Verdicts near a limit

One value is within 5% of the limit: HP's 5.13% in the year to 2026-10-31. Both figures of that year were read blind, and both readings are the run's amount. HP fails gate 13, so the list of those that pass every gate does not turn on it.

### What is not shown by this

- **No year of the 22 is without revenue.** Decision 2 of ADR 0154 is tested on made-up years only. On the first trial's 406 companies five such years are among the seven read, at AST SpaceMobile, Revolution Medicines and Rivian, and no verdict turns on them: each is a year of an operating loss, and each company fails on another year too.
- **No company of the 22 is too young, and none lacks a figure in the years read.** Both are tested on made-up years only.
- **The six companies that have revenue and no operating profit are not in the files**: Altria, Berkshire Hathaway, Blackstone, Kimberly-Clark, Revolution Medicines and Yum! Brands. On the first trial's figures Altria, Blackstone, Kimberly-Clark and Yum! Brands pass the gate, and Berkshire Hathaway and Revolution Medicines fail it.
- **The gate reads fiscal years.** What a margin of the trailing twelve months means on a revenue of zero or below, which gate 3 reads, is not decided.
- **A company that sells at a thin margin by its trade fails as the gate stands**: Kroger's highest margin of the seven years is 2.78%.
- **A company left out by its kind is not taken out of the files**, as for gates 1, 2 and 13.

## The ninth figure: net income

The last profit of the income statement before a part of it is taken off for an owner (ADR 0155, which holds its rules, its doubt and what changed while it was built). Its description is `pyvalue.poc2.net_income`. Two runs on 2026-12-31, Claude Haiku 5.5 at high effort, USD 0.44; the ledger stands at USD 41.60 of 55. Gate 10 reads net income alone, and gates 6 and 7 divide the operating cash flow by it.

The author's choices of that day, each asked on a made-up statement: income from the continuing business 14, a loss of 20 on a sold business, a net income of 6 below zero, of which 1 belongs to the outside owners of a subsidiary.

| Choice | On the example |
|---|---|
| Net income is the group's, before the outside owners' part is taken off. One figure for gates 10, 6 and 7 | -6, not -7 |
| It is as printed, with a business sold or closed in it | -6, not 14 |
| It is tried on the 28 companies of revenue, none added, in one pass: the 23 picked, then the 5 drawn with the words frozen | |

So two runs of the same companies are not held against each other, as they were for every figure before.

| Measure | `ni-picked-1` | `ni-drawn-1` |
|---|---|---|
| Version of the words | 1 | 1 |
| Companies | 23 picked | 5 drawn |
| Answers kept | 23 | 5 |
| Readings that agree | 110 of 115 | 25 of 25 |
| Readings that differ | 0 | 0 |
| Quarter inside a longer row | 5 | 0 |
| Cost | USD 0.40 | USD 0.04 |

**No word was tuned.** The first run kept every answer and differed from no reading, so the five drawn companies were run under the words as first written.

**The five readings that cannot be compared** are quarters inside a year that a later report restated without its quarters: Ford's fourth of 2016, HP's to 2020-07-31 and to 2022-04-30, Berkshire Hathaway's third of 2021 and Yum! Brands' to 2016-09-03.

**What the answers are:**

| Company | The answer | What it gives |
|---|---|---|
| Deere, Ford, Caterpillar, Sempra, Coherent, S&P Global, HCA Healthcare, Chevron, Berkshire Hathaway, Kimberly-Clark, Altria, Blackstone, Kroger | The line above the outside owners' part, one tag | The group's net income: Caterpillar's "Profit of consolidated and affiliated companies", Kroger's "Net earnings including noncontrolling interests" |
| PayPal, ADP, McDonald's, Amazon, HP, Airbnb, PACCAR, Insulet, Revolution Medicines, CoStar Group, PulteGroup, Coeur Mining, Intuit | The statement's one net income, tagged as the parent's | The one number counts as both |
| Monster Beverage | Its one net income, tagged as the income available to common shareholders | The printed name decides, not the tag's |
| Yum! Brands | The group's line in the three quarters of 2015 and 2016 whose statements print one, and the one net income elsewhere | Four lines, split on the days its statements changed |

27 answers are one line, and every line is a sum. 22 of the 28 conversations end with the first reply. In no conversation did code have to refuse a line: the six that took more requests looked at a statement or searched first, and Deere's quoted quarters from pages, which the words say not to do, before it gave the plain line.

**What the runs read:** 1,471 periods, 1,168 quarters, 275 fiscal years and 28 newest twelve months. 84 of the quarters are inside a longer row. 160 amounts are below zero, 31 of them fiscal years, at eleven companies:

| Company | Fiscal years below zero |
|---|---|
| Revolution Medicines | All eight it has, 2018 to 2025 |
| Coeur Mining | 2017, 2018, 2019, 2021, 2022, 2023 |
| Airbnb | 2019, 2020, 2021 |
| Ford | 2020, 2022, 2025 |
| Coherent | The years to June 2020, 2023 and 2024 |
| Insulet | 2016, 2017 |
| Chevron | 2016, 2020 |
| Amazon, Berkshire Hathaway | 2022 |
| Altria | 2019 |
| Caterpillar | 2016 |

The other 17 have none among their ten years. Gate 10 was not built when this was written, and what it says of a company with fewer than ten fiscal years was not decided: see "Gate 10: no loss in ten years" below.

**The check on the line the sums end in.** A report's own sums say which line is the last profit before it is divided among its owners (`pyvalue.poc2.net_income_sums`): the line an owner's part is taken off, or the end of the way from the sum that takes the tax off where nothing is divided. Judged with no request before any run:

| Answer tried at each of the 28 | Code |
|---|---|
| The line the newest report that states a year ends in, for each fiscal year, made by code | Kept at 28, with no doubt. 274 of the 275 fiscal years agree with the first trial within 0.5% |
| The same lines with the sign turned | Refused at 28 |
| The 17 other lines the tables show, each alone: the shareholders' part where the statement prints the group's above it, the income available to common shareholders | All refused |
| 'none' for every period | Refused at 28 |

The sums name a line in 1,146 of the 1,200 yearly and quarterly reports, and say nothing of the others: eleven of Sempra's reports have one sum that takes the tax and the owners' parts off at once, eight of Yum! Brands' have no sum that adds its spun-off business in or do not add up, and five of ADP's have no sum that takes the tax off.

**What step 4 changed**, each found with no request (ADR 0155, "What changed while it was built"):

| Found | Changed |
|---|---|
| Followed up from the tax, the way ended a line too early at Kimberly-Clark: its quarterly reports of 2020 leave out the sum that adds its share of affiliates' profit | Where a sum takes an owner's part off, that sum names the line, and the way from the tax is not asked |
| The same at ADP, whose quarterly reports of 2016 leave out the sum that adds its sold business | Where the statement states a last profit of another amount under a standard tag, code says nothing |
| Altria's operating income takes a cost of an "income tax sharing agreement" off, which the tag alone told as an income tax | The sum that takes the tax off is told as the reading of the tax tells it, by `tax_sums.taxed_sums`. The 458 saved answers on operating profit, pretax income, income tax and revenue are judged the same before and after, in 24,028 lines |

### Net income against the first trial

Of the 275 fiscal years both have, the runs agree with the first trial's group net income within 0.5% on 274. Yum! Brands' 2016 is 1,619 million in the runs and 1,629 in the first trial, 0.6% apart: see below.

### Net income against pretax income less income tax

Of the 237 fiscal years that the saved runs of pretax income and income tax have too, 201 are the one less the other within 0.5%. In 35 of the other 36 the difference is a line the statement prints, by the report's own amounts: a share of affiliates' profit added after the tax or a sold business, at Deere, Caterpillar, Sempra, Kimberly-Clark, Amazon, Coeur Mining and Insulet. One is a year of Sempra that no sum tells.

### What net income costs

| A company, on average | Revenue, `rev-2` | Net income, `ni-picked-1` | Net income, `ni-drawn-1` |
|---|---|---|---|
| Requests | 2.0 | 1.4 | 1.2 |
| Tokens written by the model | 11,700 | 4,500 | 2,700 |
| Tokens read from the cache | 86,100 | 40,000 | 16,200 |
| Cost | USD 0.025 | USD 0.017 | USD 0.008 |

Sempra's one request costs USD 0.10, a quarter of the first run: its opening is above 100,000 tokens. Ford's three requests cost USD 0.06 and Deere's four USD 0.06.

### What is not shown by this

- **Two runs were not held against each other**, the author's choice for the money left. For debt and for pretax income that comparison found faults the readings had missed; for income tax and revenue it found none.
- **Yum! Brands' 2016 is 10 million below the group's profit.** The statement of that year prints one net income, 1,619 million, after the outside owners' part of the business in China it then spun off, which only a note states. The rule for a statement with one net income reads that line, and so did the blind reader, who gave 1,630 as a second reading. No gate turns on 0.6%.
- **Yum! Brands' later reports state 2016 again as a calendar year**, 1,643 million. The year its own report states began on 2015-12-27, so the two are different periods to the load, and the run reads the year's own report. Revenue and income tax read it so too.
- **`bottom` refused nothing in a live conversation.** Every first answer named the right line. What it refuses is tested on made-up reports and on the answers tried in step 4.
- **A statement that prints the shareholders' part and the outside owners' part, and no line for the two together**, is tested on no company: code says nothing of such a report, and the words tell the agent to name the cash-flow statement's line.
- **No answer needed two tags in a line or a part of the company.**
- **Five readings cannot be compared**: the quarter is inside a year a later report restated without its quarters.
- **A restatement under half a percent passes `bottom`**, as for `top` (ADR 0153).
- **No gate is worked out** by these runs. Gate 10 was built afterwards, below.
- **The blind readers were given the author's rules.** They are no test of the rules themselves.

## Gate 10: no loss in ten years

Gate 10, `no_loss_year`, is worked out by code from one saved run of net income, with no conversation and no request ([ADR 0156](adr/0156-the-second-trial-works-out-gate-10.md), which holds the rules and their small example): `pyvalue poc2 gates --operating-run op-5 --pretax-run pt-4 --tax-run tax-3 --debt-run debt-3 --cash-run cash-4 --equity-run equity-5 --revenue-run rev-2 --net-income-run ni-1 --name gates-28`, on 2026-12-31. The gate is in `pyvalue.poc2.gates`, beside gates 1, 2, 5 and 13, and one file holds the five gates of a company. No file of years is written: the amounts are those of the run's `net_income.csv`. The ledger stays at USD 41.60 of 55.

The author's choice of that day, asked on a made-up company with eight fiscal years: a company with fewer than ten has no verdict, also where one of the years it has is a loss.

| Rule | In the fiscal years the gate reads at the 28 companies |
|---|---|
| The gate passes where none of the ten newest fiscal years has a net income below zero | 260 years at 26 companies; 20 of them are below zero, at nine companies |
| A company with fewer than ten fiscal years that follow one another has no verdict | Airbnb, seven years, and Revolution Medicines, eight |
| A year of exactly zero is no loss | None |
| Where a year has no amount, the gate fails on one sure loss year, and is otherwise not worked out | None |

### The run `ni-1`

Net income was read in two runs, `ni-picked-1` of 23 companies and `ni-drawn-1` of five, and the command takes one run a figure. `ni-1` holds the 28: the saved answers of the two runs were copied into it and replayed, as `stays-2`, `cash-3` and `equity-4` were made. All 28 answers are kept, no row was added to the ledger, and the 1,471 rows of its `net_income.csv` are those of the two runs. It agrees with 135 of the 140 blind readings and differs from none, as the two runs do.

A run starts no company once the ledger is at its limit, so the replay was given a limit five cents above the ledger, USD 41.65, and one company at a time: a saved answer that was not found would have cost one conversation at most. None was asked.

### The 28 companies

Net income in millions of dollars. The other gates are those of `gates-22-margin`: the six companies without operating profit have none.

| Company | Gate 10 | Lowest net income | In the year to | Years below zero | Gates 1, 2, 5 and 13 | All five |
|---|---|---|---|---|---|---|
| McDonald's | passes | 4,686 | 2016-12-31 | 0 | pass | pass |
| HCA Healthcare | passes | 2,743 | 2017-12-31 | 0 | pass | pass |
| HP | passes | 2,425 | 2026-10-31 | 0 | 13 fails | |
| Blackstone | passes | 2,249 | 2016-12-31 | 0 | no operating profit | |
| Deere | passes | 2,159 | 2017-10-29 | 0 | 1, 2 and 13 fail | |
| ADP | passes | 1,788 | 2017-06-30 | 0 | pass | pass |
| S&P Global | passes | 1,638 | 2017-12-31 | 0 | 2 and 13 fail | |
| Kimberly-Clark | passes | 1,445 | 2018-12-31 | 0 | no operating profit | |
| PayPal | passes | 1,401 | 2016-12-31 | 0 | pass | pass |
| Kroger | passes | 1,024 | 2026-01-31 | 0 | 1, 5 and 13 fail | |
| Intuit | passes | 985 | 2017-07-31 | 0 | pass | pass |
| Yum! Brands | passes | 904 | 2020-12-31 | 0 | no operating profit | |
| Monster Beverage | passes | 713 | 2016-12-31 | 0 | pass | pass |
| PACCAR | passes | 522 | 2016-12-31 | 0 | 1 and 2 fail | |
| PulteGroup | passes | 447 | 2017-12-31 | 0 | 2 fails | |
| Sempra | passes | 351 | 2017-12-31 | 0 | 1, 2 and 13 fail | |
| CoStar Group | passes | 7 | 2025-12-31 | 0 | all four fail | |
| Insulet | fails | -29 | 2016-12-31 | 2 | 1, 2 and 5 fail | |
| Caterpillar | fails | -59 | 2016-12-31 | 1 | 2 fails | |
| Coherent | fails | -259 | 2023-06-30 | 3 | all four fail | |
| Coeur Mining | fails | -341 | 2019-12-31 | 6 | 1, 2 and 5 fail | |
| Altria | fails | -1,298 | 2019-12-31 | 1 | no operating profit | |
| Amazon | fails | -2,722 | 2022-12-31 | 1 | 5 fails | |
| Chevron | fails | -5,561 | 2020-12-31 | 2 | 1, 2 and 5 fail | |
| Ford | fails | -8,162 | 2025-12-31 | 3 | all four fail | |
| Berkshire Hathaway | fails | -21,998 | 2022-12-31 | 1 | no operating profit | |
| Airbnb | not worked out: seven years | | | | 1 and 2 not worked out, 5 fails | |
| Revolution Medicines | not worked out: eight years | | | | no operating profit | |

17 pass, 9 fail and 2 are not worked out. **Gate 10 takes no company off the list of those that pass gates 1, 2, 5 and 13**: the six that pass them pass it too, McDonald's, Monster Beverage, ADP, Intuit, PayPal and HCA Healthcare. Amazon, which fails gate 5 on 2022, fails gate 10 on the same year. Caterpillar fails gates 2 and 10 alone, both on 2016.

### The gate against what was counted before

| Measure | Found |
|---|---|
| The verdicts of the 28 against the count made by hand before the code (ADR 0156) | The same at all 28 |
| The rows of gates 1, 2, 5 and 13 in `gates-28/gates.csv`, and `returns.csv` and `margins.csv` beside it, against `gates-22-margin`, made from the same seven runs | The same bytes |
| The same code on the first trial's group net income of the same 28 (`data/poc/all-us-adr-0137/years.csv`) | The same verdict at all 28. The first trial has every year the gate reads |
| The command run twice | The same bytes |

### The blind readings in place of the run's amounts

Of the 140 blind readings of net income, 56 are fiscal years, two a company, and every one is a year the gate reads. All 56 agree with the run. With each in place of the run's amount no verdict changes. The value changes at three companies, whose lowest year was read from the report that first stated it and is restated in the run: ADP's year to June 2017 (1,788 million in the run, 1,733 as first reported), Intuit's to July 2017 (985 and 971) and Blackstone's 2016 (2,249.2 and 2,249.6).

### Verdicts that rest on a small amount

| Company | The year | Net income | The first trial | A blind reading |
|---|---|---|---|---|
| Caterpillar | 2016 | -59 million | The same | The same |
| Insulet | 2016 | -28.9 million | The same | The same |
| Insulet | 2017 | -26.8 million | The same | None |
| CoStar Group | 2025 | 7 million | The same | The same |

Caterpillar's loss of 2016 is the group's: the shareholders' part was a loss of 67 million, so the choice of ADR 0155 does not turn its verdict. Insulet fails on either of its two years.

### What is not shown by this

- **No company of the 28 has a year without an amount, and none a year of exactly zero.** Decisions 3 and 4 of ADR 0156 are tested on made-up years only.
- **The two companies with too few years both have losses**: Airbnb in three of its seven years and Revolution Medicines in all eight. A company with fewer than ten years and no loss is tested on made-up years only. Of the first trial's 406 companies 42 have fewer than ten years: 29 with a loss among them and 13 without, and no verdict of the whole screen turns on the choice, because gates 1 and 2 read ten years too.
- **A business that is old and counts as young has no verdict**: a spin-off, or a company under a new SEC number. Carrier, Otis, Kenvue, GE HealthCare and Veralto are among the 13 (`docs/poc-agent.md`, open item 20).
- **A loss made by a business the company sold or closed fails the gate**, as ADR 0155 has it: Altria's 2019 and Caterpillar's 2016 are losses as printed.
- **The six companies that have net income and no operating profit have gate 10 alone**: Altria, Berkshire Hathaway, Blackstone, Kimberly-Clark, Revolution Medicines and Yum! Brands.
- **A company left out by its kind is not taken out of the files**, as for the other gates.
- **`ni-1` is a replay**: it shows nothing of the agent that the two runs did not.

## The tenth figure: operating cash flow

The net cash provided by, or used in, a company's operating activities ([ADR 0157](adr/0157-the-second-trial-reads-operating-cash-flow-as-printed.md), which holds its rules, its doubt and what changed while it was built). Its description is `pyvalue.poc2.operating_cash_flow`. Two runs on 2026-12-31, Claude Haiku 5.5 at high effort, USD 0.76; the ledger stands at USD 42.36 of 55. Gates 6 and 7 divide it by net income, and neither is worked out yet.

It is the first figure of the trial that stands on the cash-flow statement. A figure's place now says which statement it is on (`spec.Place.statement`), and the code the five figures of the income statement share asks the place. That statement states the year to date and no quarter, so every quarter after the first is one year to date less the one before.

The author's choices of that day, each asked on a made-up statement:

| Choice | On the example |
|---|---|
| It is as printed, with a business sold or closed in it | Continuing 90 and sold business 10: 100, not 90 |
| It is tried on 30 companies: net income's 28, and T-Mobile and Archer-Daniels-Midland, which collect on receivables they sold | |
| What a company collects on receivables it sold counts as operating cash (ADR 0137, 2026-12-25) | Printed 20 and 80 collected under investing: 100 |

Code adds the lines for sold receivables, not the agent: the load the trial reads through tells them by their printed names, as in the first trial. The agent is shown them and told so, and an answer that names one is refused.

| Measure | `ocf-picked-1` | `ocf-drawn-1` |
|---|---|---|
| Version of the words | 1 | 1 |
| Companies | 25 picked | 5 drawn |
| Answers kept | 25 | 5 |
| Readings that agree | 115 of 125 | 22 of 25 |
| Readings that differ | 4 | 0 |
| Quarter inside a longer row | 6 | 3 |
| Conversations that end with the first reply | 16 | 4 |
| Cost | USD 0.70 | USD 0.06 |

**No word was tuned.** The first run kept every answer, and no reading differs for a reason of the words, so the five drawn companies were run under the words as first written.

**The four readings that differ** are each a period a later report restated. The reader read the period's own report, and the run reads the newest:

| Period | In its own report | The run | What changed |
|---|---|---|---|
| S&P Global, 2016 | 1,464 | 1,560 | Restated in its reports for 2017 and 2018 |
| Archer-Daniels-Midland, 2016 | 1,475 | 1,555 | Restated in its report for 2017. Its report for 2018 prints 6,508 used, 11,886 collected and 3,823 paid in, which is 1,555 too |
| Blackstone, 2016 | 541 used | 89 used | Restated in its report for 2018 |
| Insulet, third quarter of 2024 | 98.5 | 108.3 | Its report of June 2025 restated the six months of 2024, 174.4 for 184.1; that of September 2025 left the nine months as they were |

**The nine readings that cannot be compared** are quarters inside a year that a later report restated without its years to date: Ford's fourth of 2016, Airbnb's first of 2020, S&P Global's fourth of 2016, Berkshire Hathaway's fourth of 2017 and third of 2021, Yum! Brands' to 2016-09-03, CoStar Group's third of 2016, and PulteGroup's fourth of 2019 and second of 2020.

**What the answers are:**

| Company | The answer | What it gives |
|---|---|---|
| PayPal, ADP, McDonald's, Amazon, HP, Airbnb, Insulet, Coherent, Chevron, Revolution Medicines, Altria, Blackstone, CoStar Group, PulteGroup, Coeur Mining, Intuit | One line, the plain total of operating activities | The statement's one total |
| T-Mobile, Archer-Daniels-Midland | The same one line | Code adds the lines for sold receivables: T-Mobile's 2018 is 3,899 as printed and 9,305 with the 5,406 collected; Archer-Daniels-Midland's 2018 is 4,784 used as printed and 3,054 with 14,795 collected and 6,957 paid in |
| Kimberly-Clark | One line with the plain total and the total tagged "of continuing operations" | Whichever tag a report states; no report states both for one period |
| Deere, Ford, Monster Beverage, Caterpillar, PACCAR, HCA Healthcare, Kroger, Berkshire Hathaway | The total tagged "of continuing operations" in the older years and the plain total after, split on a day; Berkshire Hathaway in four lines | The statement's one total, whatever its tag |
| Sempra | The plain total, and for 2018 the continuing and the discontinued operations' cash together | The reports that state 2018 again print 3,220 and 296 and their total, 3,516. The words say to name the total; the two parts are the same amount, and code keeps them |
| S&P Global | The plain total, and from July 2026 the continuing and the discontinued operations' cash together | The nine months of 2026 are 3,661 and 371; the twelve months to September 2026 are 5,780 |
| Yum! Brands | The plain total, and for 2016 the two parts the statement is stated by | 1,204 of continuing and 829 of discontinued operations: 2,033 |

20 of the 30 conversations end with the first reply. In no conversation did `operating` have to refuse a line: every first answer named the right lines. S&P Global's first answer lacked the reason for `uneven`, where the nine months print the two parts and the six months before them one total, and its second gave it. CoStar Group quoted three years to date of 2016 from pages that the tagged data gives, was refused, and then named the plain line. Ford quoted its three years to date of 2016 from pages, which the words say not to do; they stand inside a year a later report restated, and change no amount.

**What the runs read:** 1,579 periods: 1,254 quarters, 295 fiscal years and 30 newest twelve months. 159 of the quarters are inside a longer row, at 20 companies: PayPal 19, PulteGroup 18, Berkshire Hathaway 16, Airbnb 11. Every fiscal year and every newest twelve months has an amount. 112 amounts are below zero, 11 of them fiscal years, at four companies:

| Company | Fiscal years below zero |
|---|---|
| Revolution Medicines | 2019 to 2025 |
| Blackstone | 2016, 2017 |
| Airbnb | 2020 |
| Insulet | 2021 |

**The check on the line the change in cash is added up from.** A report's own sums say which operating lines its change in cash is added up from (`pyvalue.poc2.cash_flow_sums`), and code holds every year to date an answer reads against them. Judged with no request before any run:

| Answer tried at each of the 30 | Code |
|---|---|
| The lines the reports' sums name, made by code | Kept at 30. 20 are one tag, nine the plain total and the total "of continuing operations", and S&P Global's and Yum! Brands' are two lines each. All 295 fiscal years agree with the first trial within 0.5% |
| The same lines with the sign turned | Refused at 30 |
| 'none' for every period | Refused at 30 |
| 17 other lines the tables show, each alone | All refused |
| The plain total with a line code adds for sold receivables, at T-Mobile and Archer-Daniels-Midland | Refused: it would count twice |
| The continuing business without the sold one, at S&P Global and Yum! Brands | Refused |

The sums name the operating lines in 1,273 of the 1,292 tagged reports of the 30 companies, and say nothing of the other 19: seven of Yum! Brands', four of Coeur Mining's, three of PulteGroup's, and one each of Ford's, ADP's, Monster Beverage's, Berkshire Hathaway's and Altria's.

**What steps 2 to 4 changed**, each found with no request (ADR 0157, "What changed while it was built"):

| Found | Changed |
|---|---|
| A quarter of a cash-flow figure is two years to date, and no sum speaks of their difference | The check is asked of every year to date a period is made of. A reading keeps each stretch with its report and its period |
| S&P Global adds its change in cash up from the cash of its continuing operations and that of its discontinued ones, each a sum of its own | The sums are followed down from the change in cash to every operating line under it |
| Yum! Brands' 2016 is stated by continuing and discontinued operations only, and the continuing part alone, 1,204 for 2,033, was kept | `operating:continuing` refuses it |
| T-Mobile's reports of 2016 print the collections inside the operating cash, and code asked the agent about the line it adds for the year alone | The doubts about the lines of a reading are asked of the lines the answer names |
| Yum! Brands' axis of continuing and discontinued operations is named after operating activities, and every line stated by it was shown | A line is told by its printed name and its tag, never by its part |

The 514 saved answers of every run on operating profit, pretax income, income tax, revenue and net income are judged the same by the code before and by the code after, in 177,850 lines with the openings and lists of their companies.

### Operating cash flow against the first trial

Of the 295 fiscal years both have, the runs agree with the first trial's operating cash flow within 0.5% on all 295. The first trial reads the plain total and, where a report has none, the total of continuing operations, with the same lines for sold receivables added. In the fiscal years of these 30 companies that comes to the same amounts: a statement that prints a sold business's operating cash apart prints the total too, as Sempra's does for 2018, except Yum! Brands' for 2016, which the first trial has as 2,033 too. S&P Global's twelve months to September 2026 are the first amount the author's choice moves: 5,780, the year 2025 plus the nine months of 2026 less those of 2025, each with the sold business in it. With the continuing line alone for the two nine months they would be 5,995, on a year that holds the business.

### What operating cash flow costs

| A company, on average | Net income, `ni-picked-1` | Operating cash flow, `ocf-picked-1` | Operating cash flow, `ocf-drawn-1` |
|---|---|---|---|
| Requests | 1.4 | 2.0 | 2.0 |
| Tokens written by the model | 4,500 | 10,000 | 7,500 |
| Tokens read from the cache | 40,000 | 94,000 | 73,100 |
| Cost | USD 0.017 | USD 0.028 | USD 0.011 |

Sempra's two requests cost USD 0.18, a quarter of the first run: its opening is above 100,000 tokens. Deere's six requests cost USD 0.12, Blackstone's four USD 0.07 and Yum! Brands' five USD 0.06. The blind readings took about 865,000 tokens, not on the ledger.

### What is not shown by this

- **Two runs were not held against each other**, as for net income.
- **`operating` refused nothing in a live conversation.** What it refuses is tested on made-up reports and on the answers tried in step 4.
- **No gate is worked out** by these runs. Gates 6 and 7 are not planned, and what gate 6 says where the net income of the twelve months is zero or below is not decided.
- **159 of 1,254 quarters have no amount of their own.** A later report restated the year, and not the years to date inside it: mostly the years 2016 to 2018, when the rules for restricted cash, for excess tax benefits and for sold receivables changed what the operating section holds. The load then keeps the year as one row (ADR 0145). Fiscal years and the newest twelve months, which the two gates read, are all there. Whether the years to date that a later quarterly report restated should make quarters again is a decision of its own, shared with the first trial.
- **A restatement under half a percent of a year to date passes `operating`**, as for `top` and `bottom`, and can still move a quarter: Kroger's first sixteen weeks of 2016 were restated, 2,079 for 2,052, and its second quarter is 980 as first reported (ADR 0147) and would be 953 of the two newest amounts. An answer of both tags in one line reads 953, because a change of tag between two reports hides from ADR 0147's rule that the amount is the same; the run's answer, split on a day, reads 980.
- **Insulet's third quarter of 2024 is 108.3, the two newest amounts.** Its six months were restated and its nine months were not. ADR 0147's rule takes a quarter as first reported where no report states the other amount again; here a later report does, unchanged.
- **The lines for sold receivables are told by code from their printed names**, as in the first trial, at two companies. A line under another name would be missed, with nothing raised: the reports' sums place it under investing. Of the first trial's 406 companies 15 have such a line.
- **A line code adds is shown to the agent by the newest name its statements print for it.** A line that changed its name over the years could be added in a year and not shown.
- **A cash-flow statement stated by parts other than continuing and discontinued operations** is tested on no company: the agent is told to name every part, and no check says that one is left out.
- **Nine readings cannot be compared**, and four differ by a restatement, so 137 of 150 are held against an amount of the same report.
- **The blind readers were given the author's rules.** They are no test of the rules themselves.

## Gates 6 and 7: cash conversion

Gates 6 and 7, `cash_conversion` and `cash_conversion_ten_years`, are worked out by code from two saved runs, of net income and of operating cash flow, with no conversation ([ADR 0158](adr/0158-the-second-trial-works-out-gates-6-and-7.md), which holds the rules and their small example): `pyvalue poc2 gates --operating-run op-5 --pretax-run pt-4 --tax-run tax-3 --debt-run debt-3 --cash-run cash-4 --equity-run equity-5 --revenue-run rev-2 --net-income-run ni-2 --operating-cash-flow-run ocf-1 --name gates-30`, on 2026-12-31. A period's cash conversion, its operating cash flow over its net income, is in `pyvalue.poc2.conversion`, and `conversions.csv` holds it for every fiscal year and for the newest twelve months: 295 years and 30 twelve months. The gates are in `pyvalue.poc2.gates`, and one file holds the seven gates of a company. They are the first gates of the second trial that read the twelve months.

The author's choices of that day. Asked on a made-up company with a net income of -50 and a cash flow of 80 in its twelve months: it fails gate 6, where the other answers were a pass on the cash above zero and no verdict. And asked between the 28 companies that had both figures and the 30 of operating cash flow: net income is read for the two that lacked it.

| Rule | In the periods the gates read at the 30 companies |
|---|---|
| Gate 6 passes where the conversion of the newest twelve months is at least 0.90 | 30 twelve months; 28 hold a profit, and 22 of them convert 0.90 or more |
| Twelve months without a profit fail gate 6, whatever their cash | Ford, a loss of 7,776 million beside a cash flow of 14,972, and Revolution Medicines, a loss of 1,871 beside 1,431 used |
| Gate 7 passes where the middle value of the ten newest fiscal years is at least 0.90, a year without a profit left out | 280 years at 28 companies; 20 of them have no profit, at nine companies. Coeur Mining's middle value is of four years, Ford's and Coherent's of seven |
| Where no year has a profit, gate 7 fails | None |
| A company with fewer than ten fiscal years has no verdict in gate 7 | Airbnb, seven years, and Revolution Medicines, eight |
| Where an amount is missing, or the twelve months are, the gate is not worked out | None |

### The runs `ni-2` and `ocf-1`

The command takes one run a figure, and net income was read for 28 companies.

| Run | What it is | Found |
|---|---|---|
| `ni-2`, the 28 | The saved answers of `ni-1` copied in and replayed | All 28 kept, no row added to the ledger, the 1,471 rows of `ni-1` |
| `ni-2`, the two | Net income asked of T-Mobile and Archer-Daniels-Midland, Claude Haiku 5.5 at high effort | Both kept on the first reply, with no doubt raised: one request each, USD 0.019 together. The ledger stands at USD 42.38 of 55. T-Mobile's is `us-gaap:NetIncomeLoss`, its "Net income", and Archer-Daniels-Midland's `us-gaap:ProfitLoss`, its "Net Earnings Including Non-controlling Interests". 108 rows: 20 fiscal years, 86 quarters and two twelve months, every one read |
| `ocf-1` | The 30 saved answers of `ocf-picked-1` and `ocf-drawn-1` copied in and replayed | All 30 kept, no row added to the ledger, the 1,579 rows of the two runs |

The net income of the two is held against the first trial's (`data/poc/all-us-adr-0137/years.csv`): the 20 fiscal years and the two twelve months agree within 0.5%. No blind reading of it was made for them. Net income's companies in `pyvalue.poc2.companies` are now the 30 of operating cash flow.

Each replay was given a limit five cents above the ledger and one company at a time, as `ni-1` was: a saved answer that was not found would have cost one conversation at most. None was asked. Scored against the blind readings, `ni-2` agrees with 135 of 140 and differs from none, and `ocf-1` agrees with 137 of 150 and differs from four, as the runs they are made of.

### The 30 companies

Net income and operating cash flow of the twelve months in millions of dollars. The other five gates are those of `gates-28`: eight companies have no operating profit, and of those five gates gate 10 alone.

| Company | Gate 6 | Conversion of the twelve months | Net income | Operating cash flow | Gate 7 | Middle value | Years with a profit | Gates 1, 2, 5, 10 and 13 | All seven |
|---|---|---|---|---|---|---|---|---|---|
| CoStar Group | passes | 3.46 | 178 | 617 | passes | 1.76 | 10 | 1, 2, 5 and 13 fail | |
| T-Mobile | passes | 2.54 | 11,301 | 28,717 | passes | 3.15 | 10 | 10 passes, no operating profit | |
| Coeur Mining | passes | 2.33 | 693 | 1,614 | passes | 2.62 | 4 | 1, 2, 5 and 10 fail | |
| Kroger | passes | 2.19 | 3,072 | 6,716 | passes | 2.41 | 10 | 1, 5 and 13 fail | |
| Intuit | passes | 1.92 | 4,815 | 9,263 | passes | 1.61 | 10 | pass | pass |
| Chevron | passes | 1.90 | 27,400 | 51,950 | passes | 1.96 | 8 | 1, 2, 5 and 10 fail | |
| HP | passes | 1.64 | 2,425 | 3,976 | passes | 1.44 | 10 | 13 fails | |
| Sempra | passes | 1.59 | 3,690 | 5,869 | passes | 1.62 | 10 | 1, 2 and 13 fail | |
| Airbnb | passes | 1.56 | 3,207 | 5,012 | not worked out: seven years | | | 5 fails; 1, 2 and 10 not worked out | |
| PayPal | passes | 1.50 | 4,727 | 7,093 | passes | 1.57 | 10 | pass | pass |
| HCA Healthcare | passes | 1.43 | 7,799 | 11,169 | passes | 1.60 | 10 | pass | pass |
| PACCAR | passes | 1.33 | 2,762 | 3,665 | passes | 1.28 | 10 | 1 and 2 fail | |
| Amazon | passes | 1.25 | 134,779 | 168,300 | passes | 3.05 | 9 | 5 and 10 fail | |
| Deere | passes | 1.23 | 4,853 | 5,978 | passes | 1.14 | 10 | 1, 2 and 13 fail | |
| McDonald's | passes | 1.22 | 8,995 | 10,951 | passes | 1.20 | 10 | pass | pass |
| ADP | passes | 1.20 | 4,526 | 5,450 | passes | 1.20 | 10 | pass | pass |
| Caterpillar | passes | 1.20 | 11,828 | 14,184 | passes | 1.16 | 9 | 2 and 10 fail | |
| Insulet | passes | 1.19 | 429 | 509 | passes | 5.39 | 8 | 1, 2, 5 and 10 fail | |
| Altria | passes | 1.16 | 8,112 | 9,422 | passes | 1.20 | 9 | 10 fails, no operating profit | |
| S&P Global | passes | 1.07 | 5,399 | 5,780 | passes | 1.19 | 10 | 2 and 13 fail | |
| Kimberly-Clark | passes | 1.01 | 3,335 | 3,380 | passes | 1.43 | 10 | 10 passes, no operating profit | |
| Monster Beverage | passes | 0.94 | 2,172 | 2,050 | passes | 1.03 | 10 | pass | pass |
| Blackstone | fails | 0.87 | 6,861 | 5,963 | fails | 0.57 | 10 | 10 passes, no operating profit | |
| PulteGroup | fails | 0.78 | 1,796 | 1,408 | fails | 0.84 | 10 | 2 fails | |
| Yum! Brands | fails | 0.59 | 3,443 | 2,015 | passes | 1.08 | 10 | 10 passes, no operating profit | |
| Archer-Daniels-Midland | fails | 0.59 | 2,495 | 1,475 | passes | 1.47 | 10 | 10 passes, no operating profit | |
| Berkshire Hathaway | fails | 0.58 | 77,404 | 45,106 | fails | 0.68 | 9 | 10 fails, no operating profit | |
| Coherent | fails | -0.06 | 943 | -59 | passes | 1.76 | 7 | all five fail | |
| Ford | fails | no profit | -7,776 | 14,972 | passes | 3.45 | 7 | all five fail | |
| Revolution Medicines | fails | no profit | -1,871 | -1,431 | not worked out: eight years | | | 10 not worked out, no operating profit | |

Gate 6: 22 pass and 8 fail. Gate 7: 25 pass, 3 fail and 2 are not worked out. **Gates 6 and 7 take no company off the list of those that pass gates 1, 2, 5, 10 and 13**: the six that pass them pass both, McDonald's, Monster Beverage, ADP, Intuit, PayPal and HCA Healthcare. Monster Beverage is the nearest to the limit, at 0.94 in its twelve months.

Four companies fail gate 6 and pass gate 7: Ford, Coherent, Yum! Brands and Archer-Daniels-Midland. Three fail both: Blackstone and Berkshire Hathaway, whose net income holds gains on what they own that are no cash from operating, and PulteGroup, a home builder whose cash goes into land and houses.

Archer-Daniels-Midland's gate 7 is 1.47 with what it collected on receivables it sold counted as operating cash, as ADR 0157 measured it on the first trial's years, where the amounts as printed gave -0.27: the rule of ADR 0137 turns the verdict. T-Mobile's is 3.15.

### The gates against what was counted before

| Measure | Found |
|---|---|
| The verdicts and the values of the 28 against the count made by hand before the code (ADR 0158) | The same at all 28, in both gates |
| The rows of gates 1, 2, 5, 10 and 13 of the 28 in `gates-30/gates.csv` against `gates-28`, and `returns.csv` and `margins.csv` beside them, made from the same eight runs or their replay | The same rows, and the two files the same bytes |
| The same code on the first trial's net income and operating cash flow of the same 30 | The same verdict in all 60 gates. One value differs: S&P Global's twelve months are 1.08 there, to June 2026, where the first trial stops reading it (ADR 0112), and 1.07 here, to September |
| The command run twice | The same bytes in the four files |

### The blind readings in place of the run's amounts

No blind reading is of the twelve months, so gate 6 is held against the first trial alone. The fiscal years that were read blind are all years gate 7 reads: 56 of net income and 62 of operating cash flow.

| Figure | Readings | Against the run, as the score counts | With each in place of the run's amount |
|---|---|---|---|
| Net income | 56 | All agree; 52 to the unit | No verdict changes. The middle value moves at ADP, 1.20 to 1.22, and at Intuit, 1.61 to 1.63: their years to June and July 2017 are restated in the run, 1,788 for 1,733 and 985 for 971 |
| Operating cash flow | 62 | 59 agree; 50 to the unit. Three differ, each a year a later report restated: S&P Global's, Archer-Daniels-Midland's and Blackstone's 2016 | No verdict and no value changes |

### Verdicts that rest on a value near the limit

Within 5% of 0.90, from 0.855 to 0.945:

| Company | Gate | Value | Net income and operating cash flow | The first trial | A blind reading |
|---|---|---|---|---|---|
| Monster Beverage | 6, passes | 0.94 | 2,172 and 2,050 million | The same | None: the twelve months were not read blind |
| Blackstone | 6, fails | 0.87 | 6,861 and 5,963 million | The same | None |

Blackstone fails gate 7 too, at 0.57. PulteGroup's 0.84 in gate 7 is the next nearest, and its twelve months fail at 0.78.

### What is not shown by this

- **The twelve months were never read blind.** They are worked out of quarters and fiscal years that were, in part; gate 6's amounts are held against the first trial's twelve months and no page.
- **No company of the 30 lacks an amount, or the twelve months of a figure.** Decision 7 of ADR 0158 is tested on made-up periods only, and so is a company whose twelve months cannot be made, for which gate 6 is not worked out: the newest fiscal year in their place (ADR 0092) is not built.
- **No company with ten years has none with a profit**, and none a net income of exactly zero. Decision 5 is tested on made-up years only: Revolution Medicines, whose eight years are all losses, is too young.
- **Gate 7 asks for no least number of years with a profit.** Coeur Mining passes it on four years of ten and Ford and Coherent on seven; each fails gate 10. Of the first trial's 406 companies 17 have fewer than six such years, and 15 of them would pass gate 7; every one has a year below zero, which fails gate 10.
- **No verdict of the screen turns on the author's choice for gate 6 at these 30**: Ford fails gate 10 on its loss years, and Revolution Medicines has too few years for it. Of the first trial's 406, four companies with a loss in the twelve months have no loss year in ten: Fiserv, Gilead, Global Payments and Trimble.
- **The net income of T-Mobile and Archer-Daniels-Midland has no blind reading.** It agrees with the first trial's, and each answer names one tag.
- **A net income that holds gains that are no cash from operating fails both gates as it stands**: Berkshire Hathaway's holds the change in the value of its shares, and Blackstone's the gains of its funds (ADR 0158, not decided).
- **Eight companies have net income and operating cash flow and no operating profit**, and gates 6, 7 and 10 alone: Altria, Berkshire Hathaway, Blackstone, Kimberly-Clark, Revolution Medicines, Yum! Brands, T-Mobile and Archer-Daniels-Midland.
- **A company left out by its kind is not taken out of the files**, as for the other gates.
- **`ni-2` and `ocf-1` are replays** but for two conversations: they show nothing else of the agent that the earlier runs did not.

## The eleventh figure: depreciation and amortisation

What a company's cash-flow statement adds back to its net income for the wear of what it owns: the depreciation of its property, with depletion, and the amortisation of its intangible assets ([ADR 0159](adr/0159-the-second-trial-reads-depreciation-and-amortisation.md), which holds its rules, its doubts and what changed while it was built). Its description is `pyvalue.poc2.depreciation`. Two runs on 2026-12-31, Claude Haiku 5.5 at high effort, USD 1.54; the ledger stands at USD 43.92 of 55. Gate 8 adds it to the operating profit and holds the debt against the two, and is not worked out yet.

It is the first figure of a period that cannot be below zero (ADR 0152). It stands on the cash-flow statement, as operating cash flow does, so every quarter after the first is one year to date less the one before.

The author's choices of that day, each asked on a made-up statement:

| Choice | On the example |
|---|---|
| It is the depreciation of property and the amortisation of intangible assets | Depreciation and amortization 100, acquired intangibles 20, deferred contract costs 30, debt issuance costs 5: 120, not 150 and not 155 |
| It is tried on 32 companies: operating cash flow's 30, and CME Group and Netflix, which print forms none of the 30 has | |
| The amortisation of intangibles printed beside a line that states the figure is part of it (ADR 0062, 2026-12-09) | Depreciation and amortization 12 and amortization of purchased intangibles 4: 16 |

A line that holds more than the figure is read whole, as printed: HP's "Depreciation, amortization and impairment", Amazon's line with its content and lease assets. A line of another amortisation, printed by itself, is left out however large.

| Measure | `da-picked-1` | `da-drawn-1` |
|---|---|---|
| Version of the words | 1 | 1 |
| Companies | 27 picked | 5 drawn |
| Answers kept | 26 | 5 |
| Readings that agree | 154 of 162 | 28 of 30 |
| Of them newest twelve months | 25 of 27 | 5 of 5 |
| Readings that differ | 5 | 1 |
| Quarter inside a longer row | 3 | 1 |
| Conversations that end with the first reply | 16 | 3 |
| Cost | USD 1.44 | USD 0.10 |

**No word was tuned.** No reading differs for a reason of the words, so the five drawn companies were run under the words as first written. The first run showed a fault of the reading, which was mended in code before the drawn run: "The quarter read from one line", below. The measures above are of the saved answers judged by the mended code, with no further request.

**The six readings that differ**, none by a line misread:

| Period | The reading | The run | Why |
|---|---|---|---|
| Airbnb, 2025 | Not stated: since its report for 2025 the cash-flow statement prints no line of the figure, only "Other, net" | 91 | Quoted from a page: the table that leads from net income to adjusted EBITDA, which the reader gave as the second reading. A note has 78, depreciation and software alone |
| Airbnb, third quarter of 2026 | Not stated | 14 | The same table: nine months of 53 less six of 39 |
| Airbnb, twelve months to September 2026 | Not stated | 76 | 91 plus 53 less 68, the reader's second reading |
| S&P Global, third quarter of 2026 | 69: nine months of 684 less six of 615 | 228 | The nine months are printed without the business it is selling, and the six months as first printed held it. The run reads the three months the report states by themselves, 29 and 199, which the reader gave as the second reading |
| S&P Global, twelve months to September 2026 | 1,219: 1,179 plus 684 less 644 | 981 | The 644 are last year's nine months as the newest report restates them, without the business. The run takes them as first reported, 882, because the year 2025 was never restated (ADR 0147). Neither is a figure on one basis |
| Coeur Mining, 2016 | 123.2 | 116.5 | Restated in its report for 2018, which the run reads; the reader read the report for 2016 |

**The four readings that cannot be compared** are quarters inside a year that a later report restated without its years to date: Monster Beverage's first of 2019, Yum! Brands' to 2016-09-03 and CoStar Group's third of 2016; and Ford's fourth of 2016, where the reader found no nine months either, its third-quarter report printing a condensed statement.

**What the answers are:**

| Company | The answer | What it gives |
|---|---|---|
| Deere, PayPal, ADP, McDonald's, Monster Beverage, Caterpillar, Sempra, Insulet, HCA Healthcare, Chevron, Berkshire Hathaway, Kimberly-Clark, Yum! Brands, Altria, T-Mobile, Archer-Daniels-Midland, Netflix, CoStar Group, Kroger, PulteGroup, Coeur Mining | One line, the statement's depreciation and amortisation, under one tag | ADP's 2026 is 586 million, without its 1,200 of contract costs. Netflix's 2025 is 333, without 16,422 of content. Berkshire Hathaway's is without 11,964 of discount on Treasury bills, Kroger's without 588 of lease assets, CoStar Group's 263 without 141 of commissions |
| HP | The one line, "Depreciation, amortization and impairment" | Read whole, with the reason that the statement prints the one line |
| Amazon | One tag for 2016 and another from 2017 | Read whole, with the same reason: the line holds content and lease assets |
| Blackstone | The amortisation of intangibles alone | 36 million for 2025: the one such line its statement adds back |
| S&P Global, Intuit | Depreciation and the amortisation of intangibles, in one line of the answer | 1,179 and 846 for the newest year |
| CME Group | "Depreciation and amortization", under one tag in its yearly reports and another in its quarterly ones, and "Amortization of purchased intangibles" | 330.9 for 2025, where the first trial's plain reading had 107.5 |
| Coherent | Depreciation and its amortisation line, which has had three tags, split on two days | 521.9 for the year to June 2026 |
| PACCAR | Its depreciation of property and its line for equipment on operating leases and other assets, which has had three tags | 827.4 for 2025, with the reason that it is depreciation of what the company leases out |
| Ford | "Depreciation and tooling amortization", under two tags, in three lines | 7,834 for 2025. "Other amortization", which its statement takes off, is left out with a reason: discounts and premiums |
| Airbnb | One tag to 2024, and seven numbers quoted from pages from 2025 on | As above |
| Revolution Medicines | Its depreciation line under three tags and the amortisation of its intangibles, in seven lines; and the first quarter of 2025 quoted from a page | Refused: the tags give that quarter. Without the quote code keeps the lines, judged with no request |

19 of the 32 conversations end with the first reply. `beside` asked Ford about "Other amortization" under two tags, and the agent said why it is no part. `other` asked five times, of the one line that holds more at Amazon and HP and of PACCAR's line for leased equipment. `negative_quarter` asked once, at Yum! Brands, and the agent's reason is that the 36 weeks to September 2016 are 489 with its business in China, and its year 309 without it. No answer gave the figure below zero.

**What the runs read:** 1,687 periods: 1,340 quarters, 315 fiscal years and 32 newest twelve months. 77 of the quarters are inside a longer row, at 11 companies: Monster Beverage 13, Ford 12. Every fiscal year and every newest twelve months has an amount; Revolution Medicines' are of the answer that was refused. No amount is below zero.

### The quarter read from one line

Revolution Medicines' third quarter of 2026 was read blind as 2,959 thousand, and the first run had 300. Its cash-flow statement adds back depreciation and the amortisation of its intangible assets for the nine months. A note states that amortisation for the three months too, and nothing states the depreciation for them. An answer adds whichever of its lines a report states for a period (ADR 0140), so the three months were the one line.

A cash-flow statement states the year to date and no quarter. So for a figure that stands on it, a period for which the reports state fewer of an answer's lines than for the year to date that ends on the same day is no longer read as stated: it is worked out of the years to date (`pyvalue.poc.load`, in the part that only the second trial reaches). Judged again with no request:

| What | Before | After |
|---|---|---|
| The 604 saved answers on the six earlier figures of a period | | The same 32,924 lines, byte for byte |
| Quarters of the first run inside a longer row | 78 | 70 |
| Revolution Medicines' third quarter of 2026 | 0.3 million | 3.0 |
| Readings the first run agrees with | 152 | 154 |

The rule is limited to the cash-flow statement. Without the limit, quarters of PulteGroup's operating profit would have changed, and whether a figure of the income statement is held against its year to date so is not decided.

### Judged with no request before any run

| Answer tried at each of the 32 | Code |
|---|---|
| The lines the first trial read, made into an answer by code | Kept as it stands at 24. Asked for a reason at six: Amazon, HP and PACCAR for a line that holds more, Yum! Brands for a quarter two years to date make negative, Revolution Medicines for a line beside the ones read, Coherent for a note's line. Refused at two: Ford, whose lines the first trial read otherwise from year to year, and Airbnb, whose 2025 is in no tag |
| 'none' for every period | Refused at 32 |
| The same lines with the sign turned | Refused at 32: the figure would be below zero |
| Each of 26 lines left out by its name, added to the figure | Asked about, each of them |
| One line of the figure taken out, 20 times at seven companies | Not kept in any: the line is asked about as one that stands beside those read, or a period is left without an amount |

Of the 315 fiscal years, 308 agreed with the first trial within 0.5% by those answers, and 30 of the 32 newest twelve months.

What steps 3 and 4 changed, each found with no request, is in ADR 0159: a line named first as a charge of another kind, or one that speaks of depreciation in brackets only, is no line of the figure (Ford's write-down "including depreciation of $8,140"); and what a line holds besides the figure is told by its printed name, never by its tag.

### Depreciation and amortisation against the first trial

Of the 315 fiscal years both have, the runs agree with the first trial's figure within 0.5% on 312, and on 30 of the 31 newest twelve months that end on the same day. The four are Ford's:

| Period | The run | The first trial | Why |
|---|---|---|---|
| 2016 | 9,023 | 4,693 | The first trial read another tag; the blind reading is 9,023 |
| 2019 | 9,689 | 10,493 | The first trial read a note's total. The statement's line is 9,689 in each of the three reports that state the year |
| 2025 | 7,834 | 15,974 | The first trial read a tag that holds 8,140 of depreciation which the statement prints inside its write-down of electric-vehicle assets. As printed, that line is a write-down; the blind reading is 7,834, with 15,974 named as the second |
| Twelve months to September 2026 | 7,849 | 15,989 | The same |

CME Group's years agree: the first trial has both lines since ADR 0109.

### What depreciation and amortisation costs

| A company, on average | Operating cash flow, `ocf-picked-1` | `da-picked-1` | `da-drawn-1` |
|---|---|---|---|
| Requests | 2.0 | 2.4 | 2.4 |
| Tokens written by the model | 10,000 | 16,300 | 6,600 |
| Tokens read from the cache | 94,000 | 156,100 | 112,500 |
| Cost | USD 0.028 | USD 0.053 | USD 0.021 |

Three conversations are three quarters of the first run: Revolution Medicines' nine requests cost USD 0.59, Ford's ten USD 0.25 and Coherent's six USD 0.23. Each of the three prints the figure under tags that change from report to report. Sempra's one request cost USD 0.10: its opening is above 100,000 tokens. The blind readings took about 908,000 tokens, not on the ledger.

### What is not shown by this

- **Four readings were not blind.** The questions put to the author held the newest fiscal year of CME Group, Netflix, ADP and CoStar Group, and a reader started in the session is shown them (`docs/readings/README.md`). Every number of a reading stands on the page line named all the same.
- **Revolution Medicines' answer is refused, and was not asked again**: the first conversation cost more than the runs had left under their limit of USD 2.00. Its lines agree with all six of its readings.
- **`below_zero` and `below:<line>` refused and asked nothing in a live conversation.** Ford's agent left "Other amortization" out before code could ask about its sign. What they do is tested on made-up reports and on the answers tried before the runs.
- **Two runs were not held against each other**, as for operating cash flow.
- **No gate is worked out** by these runs. Gate 8 is not planned: what it says where the earnings are zero or below, or where cash is above debt, is not decided, and ten of the 32 companies have no debt, cash or operating profit read: the eight of gates 6 and 7, CME Group and Netflix.
- **The figure can stand on another basis than the operating profit it is added to.** A cash-flow statement may add back the depreciation of a business the company sold, and may stop doing so in the middle of a year: S&P Global's twelve months, and Yum! Brands' 2016.
- **Airbnb's figure from 2025 on is no line of its cash-flow statement.** It is quoted from a table of the report's discussion, 91 million where a note's parts make 78.
- **Ford's figure is half of the first trial's from 2025**: 8,140 million of depreciation stands inside a write-down line, which is left out as printed.
- **An amortisation left out here may be paid for among the changes in working capital**, as ADP's contract costs are. Owner earnings, for gates 12 and 14, have to hold the two together.
- **77 of 1,340 quarters have no amount of their own**, for the reason given for operating cash flow.

## Gate 8: leverage

Gate 8, `leverage`, is worked out by code from four saved runs, of operating profit, depreciation and amortisation, total debt and cash, with no conversation ([ADR 0160](adr/0160-the-second-trial-works-out-gate-8.md), which holds the rules and their small example): `pyvalue poc2 gates --operating-run op-5 --pretax-run pt-4 --tax-run tax-3 --debt-run debt-3 --cash-run cash-4 --equity-run equity-5 --revenue-run rev-2 --net-income-run ni-2 --operating-cash-flow-run ocf-1 --depreciation-run da-1 --name gates-30-leverage`, on 2026-12-31. A company's leverage, its total debt less its cash on the last day of the newest twelve months over their operating profit plus their depreciation and amortisation, is in `pyvalue.poc2.leverage`, and `leverage.csv` holds it with what it is made of: one row a company, 22 rows. The gate is in `pyvalue.poc2.gates`, and one file holds the eight gates of a company. No request was made: the ledger stands at USD 43.92 of 55.

The author's choices of that day. Asked on a made-up company with a debt of 100, a cash of 150 and earnings of -20: it passes gate 8, where the other answers were a fail and no verdict. And asked between the 22 companies that have all four figures, all 32 of depreciation and amortisation, and the 22 with seven more: the 22, with no conversation.

| Rule | In the periods the gate reads at the 22 companies |
|---|---|
| Gate 8 passes where the net debt is at most 2.5 times the earnings of the newest twelve months | 22 twelve months; 19 have net debt, and 14 of them owe 2.5 times their earnings or less |
| Where the cash is at or above the debt, the gate passes, whatever the earnings, and nothing is divided | Monster Beverage, which has no debt, Airbnb and Coeur Mining. All three have earnings above zero |
| Where there is net debt and the earnings are zero or below, the gate fails | None. Ford's operating loss of 7,136 million is less than its depreciation and amortisation of 7,849 |
| Where an amount is missing, or the twelve months of operating profit are, the gate is not worked out | None |

### The run `da-1`

Depreciation and amortisation was read in two runs, `da-picked-1` of 27 companies and `da-drawn-1` of five, and the command takes one run a figure. `da-1` holds the 32: the saved answers of the two runs were copied into it and replayed, as `ni-1` and `ocf-1` were made. 31 answers are kept and Revolution Medicines' is refused, as in `da-picked-1`; no row was added to the ledger, and the 1,687 rows of its `depreciation_amortization.csv` are those of the two runs. The replay was given a limit five cents above the ledger, USD 43.97, and one company at a time.

### The 22 companies

Millions of dollars: total debt and cash on the last day of the twelve months, operating profit and depreciation and amortisation of the twelve months. The other seven gates are those of `gates-30`.

| Company | Gate 8 | Leverage | Total debt | Cash | Net debt | Operating profit | Depreciation and amortisation | Earnings | Gates 1, 2, 5, 6, 7, 10 and 13 | All eight |
|---|---|---|---|---|---|---|---|---|---|---|
| Airbnb | passes | no net debt | 2,371 | 12,590 | -10,219 | 3,134 | 76 | 3,210 | 5 fails; 1, 2, 7 and 10 not worked out | |
| Monster Beverage | passes | no net debt | 0 | 4,631 | -4,631 | 2,732 | 122 | 2,854 | pass | pass |
| Coeur Mining | passes | no net debt | 702 | 1,173 | -471 | 1,068 | 691 | 1,758 | 1, 2, 5 and 10 fail | |
| PayPal | passes | 0.02 | 13,472 | 13,337 | 135 | 5,828 | 969 | 6,797 | pass | pass |
| Intuit | passes | 0.17 | 6,922 | 5,692 | 1,230 | 6,218 | 849 | 7,067 | pass | pass |
| ADP | passes | 0.25 | 5,178 | 3,522 | 1,656 | 5,946 | 594 | 6,541 | pass | pass |
| Chevron | passes | 0.32 | 33,534 | 12,804 | 20,730 | 40,216 | 24,046 | 64,262 | 1, 2, 5 and 10 fail | |
| PulteGroup | passes | 0.33 | 2,192 | 1,370 | 822 | 2,353 | 114 | 2,466 | 2, 6 and 7 fail | |
| Amazon | passes | 0.41 | 190,058 | 114,226 | 75,832 | 104,366 | 79,353 | 183,719 | 5 and 10 fail | |
| Insulet | passes | 0.54 | 962 | 584 | 378 | 588 | 106 | 693 | 1, 2, 5 and 10 fail | |
| CoStar Group | passes | 0.89 | 994 | 500 | 494 | 212 | 346 | 558 | 1, 2, 5 and 13 fail | |
| PACCAR | passes | 1.16 | 14,959 | 9,400 | 5,559 | 3,941 | 841 | 4,782 | 1 and 2 fail | |
| HP | passes | 1.18 | 9,275 | 4,506 | 4,769 | 3,107 | 944 | 4,051 | 13 fails | |
| S&P Global | passes | 1.28 | 13,062 | 2,441 | 10,621 | 7,301 | 981 | 8,282 | 2 and 13 fail | |
| Coherent | passes | 1.31 | 4,001 | 1,753 | 2,248 | 1,167 | 547 | 1,714 | 1, 2, 5, 6, 10 and 13 fail | |
| Caterpillar | passes | 2.00 | 45,201 | 11,923 | 33,278 | 14,254 | 2,424 | 16,678 | 2 and 10 fail | |
| Kroger | passes | 2.11 | 17,743 | 1,310 | 16,433 | 4,619 | 3,171 | 7,790 | 1, 5 and 13 fail | |
| McDonald's | fails | 2.52 | 39,820 | 1,193 | 38,627 | 13,043 | 2,274 | 15,317 | pass | |
| HCA Healthcare | fails | 3.11 | 50,493 | 908 | 49,585 | 12,185 | 3,739 | 15,924 | pass | |
| Deere | fails | 4.54 | 61,217 | 8,535 | 52,682 | 9,246 | 2,361 | 11,607 | 1, 2 and 13 fail | |
| Sempra | fails | 8.32 | 47,177 | 212 | 46,965 | 3,171 | 2,473 | 5,644 | 1, 2 and 13 fail | |
| Ford | fails | 180.89 | 163,082 | 34,107 | 128,975 | -7,136 | 7,849 | 713 | 1, 2, 5, 6, 10 and 13 fail | |

Gate 8: 17 pass and 5 fail. **Gate 8 takes two companies off the list of those that pass gates 1, 2, 5, 6, 7, 10 and 13**: McDonald's, at 2.52 against a limit of 2.5, and HCA Healthcare, at 3.11. Four pass all eight: Monster Beverage, ADP, Intuit and PayPal.

Deere and Ford fail with the debt of their lending arms in the figure; Caterpillar and PACCAR, which have one too, pass. Sempra, a utility, owes more than eight times what it earns before depreciation.

### The gate against what was counted before

| Measure | Found |
|---|---|
| The verdicts and the values of the 22 against the count made by hand before the code (ADR 0160) | The same at all 22 |
| The rows of `da-1` against `da-picked-1` and `da-drawn-1` | The same 1,687 rows |
| The rows of gates 1, 2, 5, 6, 7, 10 and 13 in `gates-30-leverage/gates.csv` against `gates-30`, and `returns.csv`, `margins.csv` and `conversions.csv` beside them, made from the same nine runs | The same rows, and the three files the same bytes |
| The same code on the first trial's figures of the same 22 (`data/poc/all-us-adr-0137/years.csv`: the twelve months and the newest balance, cash there being cash and short-term investments) | The same verdict at all 22, with Monster Beverage's debt, which the first trial has as answered "not printed", read as zero (ADR 0079). The value differs at eleven; the largest are named below |
| The command run twice | The same bytes in the five files |

Where the value differs from the first trial's most: Ford is 14.57 there, on a depreciation of 15,989 million, which holds the write-down line the second trial leaves out as printed (ADR 0159), and 180.89 here, on 7,849; Deere is 5.70 there, on an operating profit of 6,151 million and a debt of 55,714, and 4.54 here, on 9,246, pretax income with the interest added back (ADR 0145), and 61,217; PACCAR is 1.84 and 1.16, Caterpillar 2.23 and 2.00, and PayPal 0.47 and 0.02, each on a larger cash here, where long-term marketable securities count (ADR 0143); S&P Global's twelve months end in June 2026 there (ADR 0112) and in September here.

### The blind readings in place of the run's amounts

| Figure | Readings on the period the gate reads | Against the run | With each in place of the run's amount |
|---|---|---|---|
| Total debt, on the last day of the twelve months | 16 of the 22 companies | 15 the same, Monster Beverage's "none" among them. Sempra's is 47,751 million against 47,177 | No verdict changes. Sempra's value moves from 8.32 to 8.42 |
| Cash, on the same day | 18 | 14 the same. The run counts securities the reader left out: ADP's is 3,327 million against 3,522, the pledged long-term securities; HP's 4,466 against 4,506, those restricted to fund a benefit plan; Caterpillar's 9,501 against 11,923, more of its securities; Intuit's 5,321 against 5,692, long-term stakes in private companies, which the author left as they are on 2026-12-28 | No verdict changes. Caterpillar's value moves from 2.00 to 2.14, Intuit's from 0.17 to 0.23, ADP's from 0.25 to 0.28 and HP's from 1.18 to 1.19 |
| Operating profit, of the twelve months | None | | |
| Depreciation and amortisation, of the twelve months | All 22 | 20 the same. S&P Global's is 1,219 million against 981: the reader takes last year's nine months as the newest report restates them and the run as first reported, and neither is a figure on one basis (ADR 0159). The reader found Airbnb's not stated, where the run quotes 76 from a table of the report's discussion | No verdict changes. S&P Global's value moves from 1.28 to 1.25; Airbnb has no net debt, and passes without the figure |

### Verdicts that rest on a value near the limit

Within 5% of 2.5, from 2.375 to 2.625:

| Company | Gate | Value | Net debt and earnings | The first trial | A blind reading |
|---|---|---|---|---|---|
| McDonald's | 8, fails | 2.52 | 38,627 and 15,317 million | The same, 2.52 | Its total debt, its cash and its depreciation and amortisation were each read blind on the period, and each agrees to the unit. Its operating profit of the twelve months, 13,043 million, was not |

McDonald's would pass with a net debt 335 million lower, or with earnings 134 million higher. Its lease liabilities are not in its debt (ADR 0142). Kroger's 2.11 and Caterpillar's 2.00 are the next nearest below the limit.

### What is not shown by this

- **The twelve months of operating profit were never read blind.** They are worked out of quarters and fiscal years that were, in part; for gate 8 they are held against the first trial's twelve months and no page.
- **No company of the 22 has net debt with earnings of zero or below, or cash above debt with them.** Decision 3 of ADR 0160, and the author's choice for a company without net debt and without earnings, are tested on made-up amounts only. Of the first trial's 406 companies 13 have such earnings, eight with cash above their debt and five with net debt; each of the 13 fails gate 10.
- **No company of the 22 lacks an amount, or the twelve months of operating profit.** Decision 6 is tested on made-up periods only: the newest fiscal year in the twelve months' place (ADR 0092) is not built.
- **Ten of depreciation's 32 companies have no gate 8**: Altria, Archer-Daniels-Midland, Berkshire Hathaway, Blackstone, CME Group, Kimberly-Clark, Netflix, Revolution Medicines, T-Mobile and Yum! Brands have no debt, cash or operating profit read (the author's choice of 2026-12-31).
- **Six companies have no blind reading of the debt on the day, and four none of the cash**: Chevron, Coherent, HCA Healthcare and S&P Global of both, Insulet and PACCAR of the debt. Their balances were run after the readings (2026-12-30), and agree with the first trial at year ends. HCA Healthcare's 3.11 rests on them; the first trial's figures give 3.11 too.
- **Leases are not debt** (ADR 0142), and the amortisation a company prints apart from that of property and intangible assets is not in the earnings (ADR 0159): each makes the leverage of a company with many leases lower, and of one with such amortisation higher, than a reader who counts them would have it.
- **The debt of a lending arm is in the figure.** Deere and Ford fail on it; whether gate 8 means anything for a maker with a lending arm is not decided (ADR 0160).
- **A depreciation on another basis than the operating profit moves the value**: S&P Global's twelve months are made of a year with the business it is selling and of nine months without it, 981 million in the run and 1,219 in the reading, and its leverage is 1.28 or 1.25.
- **A company left out by its kind is not taken out of the files**, as for the other gates.
- **`da-1` is a replay**: it shows nothing of the agent that `da-picked-1` and `da-drawn-1` did not.

## The twelfth figure: interest expense

What a company is charged for the money it borrowed: the interest expense its income statement prints ([ADR 0161](adr/0161-the-second-trial-reads-interest-expense.md), which holds its rules, its doubts and what changed while it was built). Its description is `pyvalue.poc2.interest_expense`. Two runs on 2026-12-31, Claude Haiku 5.5 at high effort, USD 1.98; the ledger stands at USD 45.90 of 55. Gate 9 divides the operating profit of the newest twelve months by it, and was worked out the next day: see "Gate 9: debt service".

It stands on the income statement, as operating profit does, and it cannot be below zero, as depreciation and amortisation cannot (ADR 0152).

The author's choice of that day, and the earlier words it rests on:

| Choice | On a made-up statement |
|---|---|
| It is tried on 23 companies: the 22 gate 8 is worked out on, and Apple, which owes money and prints no interest line since its fiscal year 2024 | |
| A lending arm's interest is the company's, as its borrowings are its debt (ADR 0141, ADR 0145) | "Interest expense of the lending arm" 8 among the costs and "Interest expense excluding the lending arm" 7 further down: 15 |
| A net line serves where the statement prints only that (the first trial); a note's net figure is never read beside a statement that prints the interest gross (ADR 0107) | One line, "Interest expense, net" 10: 10 |
| The non-operating line is a figure of its own (ADR 0076) | "Interest and other, net" −12, and a note states an interest expense of 15: 15, from the note |

Claude's, approved with the plan: interest income is never taken off ("Interest expense" 15 beside "Interest income" 5 is 15); a line called an income is not the figure; a company without borrowings has none, which is zero; a company that owes money and prints no interest has no amount, never zero, because a zero passes gate 9.

### With no request, before the readings

An answer was made by code at each of the 23 companies from every line the first trial read for interest expense, or for net interest expense where it read no other, added up, and judged.

| What code made of it | Companies |
|---|---|
| Kept as it stands | 12: Deere, ADP, McDonald's, Amazon, Sempra, PACCAR, Coherent, S&P Global, HCA Healthcare, Chevron, Coeur Mining, Intuit |
| Asked for a reason | 6: PayPal, HP and PulteGroup, whose line stands in a note (`outside`); Caterpillar, whose two lines are added (`two`); Ford, where a second line of the statement is not read (`beside`); Insulet, where a note's line is added to the statement's (`two`) |
| Refused | 5: Monster Beverage, whose one line is joined and below zero; Airbnb, Kroger and Apple, whose newest years those lines do not reach; CoStar Group, where one amount stands under two tags |

Of the 205 fiscal years that answer and the first trial both have, 195 agree within 0.5%. The ten that differ are the answer's own: it adds every tag the first trial ever read, and at CoStar Group in eight years and at Insulet in two a note's interest on debt stands beside the statement's line. No sum of a report holds a note's line and the two amounts are not equal, so nothing raised it: that is why `two` asks about two lines of the whole company that one report states.

1,092 wrong answers were tried and none is kept: 'none' and every sign turned at each of the 23, each of 30 lines left out, and each of 254 lines of an income statement that are never the figure (an income, the line of other income and expenses), named alone and beside the lines with either sign. Two answers with a line left out are kept and are not wrong: at ADP and at Coeur Mining the line is a second spelling, and every period comes to the same amount.

### The runs

| Measure | `ie-picked-1` | `ie-drawn-1` |
|---|---|---|
| Version of the words | 1 | 1 |
| Companies | 18 picked | 5 drawn |
| Answers kept | 17 | 5 |
| Readings that agree | 96 of 108 | 30 of 30 |
| Of them newest twelve months | 15 of 18 | 5 of 5 |
| Readings that differ | 6 | 0 |
| Quarter inside a longer row | 3 | 0 |
| Twelve months without an amount in the run | 3 | 0 |
| Conversations that end with the first reply | 5 | 1 |
| Cost | USD 1.66 | USD 0.32 |

**No word was tuned.** No reading differs for a reason of the words, so the five drawn companies were run under the words as first written. The first run showed one check to be too narrow, which was mended in code before the drawn run: "A loan taken and paid back inside a year", below.

**The six readings that differ:**

| Period | The reading | The run | Why |
|---|---|---|---|
| Monster Beverage, 2025 | 6.6, from a sentence of the management discussion | None: 0 | It took a loan in 2024 and paid it back in April 2025. No statement and no note states the interest. The mended check now refuses this 'none' |
| Monster Beverage, second quarter of 2024 | 4.9, from the same kind of sentence | Not stated | The run looked for a line and found the loan's rate only |
| Monster Beverage, third quarter of 2026 | 0.5, from such a sentence | None: 0 | No borrowed money on the balance sheet, and no line of interest: the discussion states the half million all the same |
| Monster Beverage, first quarter of 2019 | Not stated: a note says a credit line was drawn, inside accounts payable | None: 0 | The balance sheet prints no line of borrowed money |
| Ford, fourth quarter of 2024 | 295: the company's line alone, the year less the nine months | 2,255 | The run adds Ford Credit's interest, which the report for 2025 states by segment for that quarter. The reader read the reports of 2024, whose third quarter states none for the nine months |
| PayPal, 2016 | None: the report for 2016 prints no interest expense and no borrowed money | 3 | The report for 2018 states the interest expense of 2016 in its note, and the run reads the newest report that states a year |

**What cannot be compared.** Three quarters are inside a longer row: Ford's fourth of 2016, for which no report states Ford Credit's nine months; HP's to April 2022; and Airbnb's first of 2020, where the line is a credit of 1.5 million, which the reader wrote down below zero and the run does not read. Three newest twelve months have no amount in the run: Airbnb's and Apple's, which the readers call `not_stated` too, and Monster Beverage's, read as 2.1 from the discussion.

**What the answers are:**

| Company | The answer | What it gives |
|---|---|---|
| Deere, ADP, McDonald's, HCA Healthcare, Chevron, Intuit | One line of the income statement under one tag | Deere's 2,849 million for the twelve months to November 2026 is with its financial services, on one line |
| Amazon, Sempra, Coherent | The one line, under one tag to 2023 or 2024 and another since | |
| Caterpillar | "Interest expense excluding Financial Products" and "Interest expense of Financial Products", under the company's own tags to 2019 and by part since | 1,967 for the twelve months to September 2026, with the reason that they are the two parts of its interest |
| PACCAR | "Interest and other borrowing expenses" of its financial services, by part to 2023 and for the company since | 735 |
| Kroger, Coeur Mining | The line under an expense tag to 2023, and since under a tag of interest income less interest expense, with a minus | Kroger's "Net interest expense" is 679, read whole |
| S&P Global | "Interest expense, net", with a plus under the expense tags and a minus under the net tag its quarterly reports of 2018 to 2021 use, in ten lines | 321 |
| Insulet | The line each year's own statement prints: "Interest expense" to 2018, "Interest expense, net" in 2019, 2020 and 2022, in six lines | 59 |
| Airbnb | The statement's line under the net tag, with a minus, to 2023 and in the quarterly reports of 2025 and 2026 | No amount for 2024 and 2025, and no twelve months: the yearly reports print "Other (income) expense, net" alone |
| HP, PayPal, PulteGroup | A note's interest expense, with the reason that the income statement prints none of its own | HP's 388 is the note's "Interest expense on borrowings". PulteGroup's 0.6 leaves the interest in its cost of sales where it is |
| CoStar Group | "Interest and other expense" to March 2020, with the reason that it is the one line; since, the debt note's interest expense, in five lines | 29, where the statement prints a net line that is an income |
| Apple | The note's interest expense to fiscal 2023 | No amount from the quarter to December 2023 on: twelve days are `not_stated`, and none is zero |
| Monster Beverage | 'none' to March 2024 and from April 2025, and four quarters `not_stated` between | Refused since the check was mended |
| Ford | The company's lines and Ford Credit's interest from the notes, by fiscal year to 2023 and by quarter since; the quarters of 2016 to 2023 `not_stated` | 8,375 for the twelve months, where the first trial's company line alone gave 1,440. Refused: one doubt was left without a reason |

Six of the 23 conversations end with the first reply. `beside` asked seven times, at Ford and Insulet; `outside` eight times, of a note's line at PayPal, HP, Apple, CoStar Group and PulteGroup; `two` once, at Caterpillar; `other` once, at CoStar Group; `zero` once, at Monster Beverage; `negative_quarter` once, at Airbnb. No answer gave the figure below zero.

### A loan taken and paid back inside a year

`interest:owes` refused a 'none' where a balance sheet shows borrowed money on the period's last day. Monster Beverage borrowed 750 million in May 2024 and had paid it back by the end of April 2025: its balance sheet at the end of 2025 shows no debt, and the answer said 'none' for the year. The blind reader found 6.6 million of interest in the management discussion. The check now looks at every balance sheet of the period, and at the one it opens on (`interest_expense_doubts.none_unproven`). The 18 saved answers were judged again with no request: Monster Beverage's is refused for the periods to 2025-06-30 and 2025-12-31, and the other 17 are judged as before. It was not asked again: the runs had USD 0.02 left under their cap.

### Against the first trial

`ie-1` holds the 23: the saved answers of the two runs were copied into it and replayed, as `da-1` was made, with no row added to the ledger. 21 answers are kept and two refused, and it has 1,206 rows: 227 fiscal years, 959 quarters and 20 newest twelve months.

| Measure, within 0.5% | Agree | The others |
|---|---|---|
| Fiscal years both have | 204 of 212 | Ford's 2016 and 2023 to 2025, where the run adds Ford Credit's interest and the first trial read the company's line; in 2017 to 2022 both read the total. Insulet's 2017, 2019, 2020 and 2022, where the run reads the line the year's own statement prints and the first trial the other of the two |
| Newest twelve months both have | 18 of 19 | Ford's, 8,375 against 1,440 |
| Only the run has | 10 | Nine years of Monster Beverage's, zero by 'none', and S&P Global's twelve months to September 2026, which the first trial ends in June |

### What it cost

| | `ie-picked-1` | `ie-drawn-1` |
|---|---|---|
| A company, on average | 9.2 cents | 6.4 cents |
| The costliest | Ford 50 cents, Sempra 31, Insulet 30 | CoStar Group 16 |

USD 1.61 of the 1.98 went to requests of more than 100,000 tokens, which cost five times as much. Sempra prints the figure on one line, and its opening alone is 141,000 tokens: every request of its conversation is above the limit. Without the three costliest a company cost four cents.

### What is left

- **Gate 9 was not worked out that day.** It needed a decision for a company with debt and no interest amount, which Apple and Airbnb are, and for a company without net debt (ADR 0161, "Not decided here"). Since 2027-01-01 it is: a company without net debt passes with its interest not read, the author's choice, and one that is not spared and has no interest amount is not worked out (ADR 0163).
- **Two answers are refused**: Ford's and Monster Beverage's. Neither was asked again, and since 2027-01-01 no gate reads their amounts (ADR 0162).
- **Interest that only a sentence of the management discussion states is not read.** Four of the six readings that differ are of it, all at Monster Beverage, and none is above seven million.
- **Ford's figure is on the basis of its lending arm from 2017 on in both trials, and now in every year.** Its fourth quarters of 2016 to 2023 have no amount: no report states Ford Credit's interest for nine months.
- **Caterpillar's printed operating profit is already after the interest of its financial products**, which the figure holds too. Whether gate 9 counts it twice is not decided.
- **The blind readers were given the author's rules.** They are no test of the rules themselves: 64 readings have a second reading.

## No gate reads a refused figure

The author's word of 2027-01-01, given with the request to plan gate 9: "no gate should use any refused figure" ([ADR 0162](adr/0162-a-gate-reads-no-figure-of-an-answer-that-was-not-kept.md), which holds the rule, its small example and what else was weighed).

A run writes the amounts code read from a refused answer's lines into the figure's file, so that the score can hold them against the blind readings. Until that day what works the gates out read the same file and never looked at how the conversation had ended. Now the one reader of what code works out of saved runs, `output.read_figure_with`, reads the run's `outcomes.csv` too, and hands out the rows of an answer that was not kept with no amount: the company stays in what is worked out, with the figure missing. The tax rate, the returns, the margins, the conversions, the leverage and the interest cover all read through it; `pyvalue poc2 score` reads a refused answer as before. `refused.csv`, in the folder of what is worked out, lists what was left unread.

Claude's, approved with the plan: an answer that ended `cannot_tell` or `not_settled` is left unread as a refused one is; a gate still says what is certain without the figure, and is otherwise not worked out, naming the figure as missing; a run that does not say how a company's conversation on the figure ended is refused whole; Ford and Monster Beverage are not asked for their interest expense again.

| Measure | Found |
|---|---|
| Answers not kept in the eleven runs the gates read | Three, all refused: Revolution Medicines' depreciation and amortisation in `da-1`, and Ford's and Monster Beverage's interest expense in `ie-1`. They are the three rows of `gates-30-service/refused.csv`. No conversation of the eleven ended `cannot_tell` or `not_settled`, and every company of every figure's file has a row in its run's `outcomes.csv` |
| The rows of gates 1, 2, 5, 6, 7, 8, 10 and 13 in `gates-30-service/gates.csv` against `gates-30-leverage`, and `returns.csv`, `margins.csv`, `conversions.csv` and `leverage.csv` beside them | The same rows, and the four files the same bytes: no verdict rested on a refused answer. Revolution Medicines is not among the 22 companies gate 8 reads depreciation for |
| What gate 9 would have made of the two refused answers on interest expense | Ford: a cover of -0.85 and a failure, on 8,375 million of interest beside an operating loss of 7,136. It is not worked out. Monster Beverage has no net debt and passes without its interest either way |
| A test on a made-up run (`tests/regression/test_poc2_a_refused_answer_reaches_no_gate.py`) | A refused interest of 10 beside a profit of 30 leaves gate 9 not worked out; with the rule switched off the same test fails, the gate reading a cover of 3 |

## Gate 9: debt service

Gate 9, `debt_service`, is worked out by code from the saved runs of operating profit and of interest expense, beside gate 8's leverage, with no conversation ([ADR 0163](adr/0163-the-second-trial-works-out-gate-9.md), which holds the rules and their small example): `pyvalue poc2 gates --operating-run op-5 --pretax-run pt-4 --tax-run tax-3 --debt-run debt-3 --cash-run cash-4 --equity-run equity-5 --revenue-run rev-2 --net-income-run ni-2 --operating-cash-flow-run ocf-1 --depreciation-run da-1 --interest-run ie-1 --name gates-30-service`, on 2027-01-01. A company's interest cover, the operating profit of its newest twelve months over their interest expense, is in `pyvalue.poc2.interest_cover`, and `interest_cover.csv` holds it with the two amounts: one row a company, 22 rows. The gate is in `pyvalue.poc2.gates`, and one file holds the nine gates of a company. No request was made: the ledger stands at USD 45.90 of 55.

The author's choice of that day, asked on two made-up companies with a debt of 100, a cash of 150 and an interest of 10, one with an operating profit of 30 and one with an operating loss of 20: both pass gate 9, and their interest is not read. The other answers were the first trial's rule, by which the second company's interest is read, and reading the interest whatever the net debt.

| Rule | In the periods the gate reads at the 22 companies |
|---|---|
| A company whose leverage is at most 1.5 passes, and its interest is not read | 12: PayPal, Intuit, ADP, Chevron, PulteGroup, Amazon, Insulet, CoStar Group, PACCAR, HP, S&P Global and Coherent |
| A company with no net debt passes whatever it earns, and its interest is not read (the author's choice) | Monster Beverage, Airbnb and Coeur Mining. All three have earnings above zero, so the first trial's rule gives the same |
| Otherwise the gate passes where the operating profit is at least 6 times the interest expense | Seven companies have a leverage above 1.5. Three pass, three fail, and Ford has no interest amount |
| An interest expense of zero passes, and nothing is divided | None of the seven |
| Not spared and no interest amount: the gate is not worked out | Ford, whose answer on interest expense was refused (ADR 0162) |
| Where the leverage is missing, a cover of 6 or more still passes and one below leaves the gate not worked out | None: gate 8 is worked out at all 22 |

### The 22 companies

Millions of dollars, of the newest twelve months. The cover is in `interest_cover.csv` for a spared company too; the gate does not read it. The other eight gates are those of `gates-30-leverage`.

| Company | Gate 9 | Leverage | Operating profit | Interest expense | Cover | Read by the gate | Gates 1, 2, 5, 6, 7, 8, 10 and 13 | All nine |
|---|---|---|---|---|---|---|---|---|
| Monster Beverage | passes | no net debt | 2,732 | none | | not read | pass | pass |
| Airbnb | passes | no net debt | 3,134 | none | | not read | 5 fails; 1, 2, 7 and 10 not worked out | |
| Coeur Mining | passes | no net debt | 1,068 | 34 | 31.17 | not read | 1, 2, 5 and 10 fail | |
| PayPal | passes | 0.02 | 5,828 | 486 | 11.99 | not read | pass | pass |
| Intuit | passes | 0.17 | 6,218 | 270 | 23.03 | not read | pass | pass |
| ADP | passes | 0.25 | 5,946 | 472 | 12.60 | not read | pass | pass |
| Chevron | passes | 0.32 | 40,216 | 1,362 | 29.53 | not read | 1, 2, 5 and 10 fail | |
| PulteGroup | passes | 0.33 | 2,353 | 1 | 4,077.74 | not read | 2, 6 and 7 fail | |
| Amazon | passes | 0.41 | 104,366 | 4,484 | 23.28 | not read | 5 and 10 fail | |
| Insulet | passes | 0.54 | 588 | 59 | 9.91 | not read | 1, 2, 5 and 10 fail | |
| CoStar Group | passes | 0.89 | 212 | 29 | 7.34 | not read | 1, 2, 5 and 13 fail | |
| PACCAR | passes | 1.16 | 3,941 | 735 | 5.36 | not read | 1 and 2 fail | |
| HP | passes | 1.18 | 3,107 | 388 | 8.01 | not read | 13 fails | |
| S&P Global | passes | 1.28 | 7,301 | 321 | 22.74 | not read | 2 and 13 fail | |
| Coherent | passes | 1.31 | 1,167 | 178 | 6.56 | not read | 1, 2, 5, 6, 10 and 13 fail | |
| McDonald's | passes | 2.52 | 13,043 | 1,627 | 8.02 | 8.02 | 8 fails | |
| Caterpillar | passes | 2.00 | 14,254 | 1,967 | 7.25 | 7.25 | 2 and 10 fail | |
| Kroger | passes | 2.11 | 4,619 | 679 | 6.80 | 6.80 | 1, 5 and 13 fail | |
| HCA Healthcare | fails | 3.11 | 12,185 | 2,362 | 5.16 | 5.16 | 8 fails | |
| Deere | fails | 4.54 | 9,246 | 2,849 | 3.25 | 3.25 | 1, 2, 8 and 13 fail | |
| Sempra | fails | 8.32 | 3,171 | 1,447 | 2.19 | 2.19 | 1, 2, 8 and 13 fail | |
| Ford | not worked out | 180.89 | -7,136 | none | | | 1, 2, 5, 6, 8, 10 and 13 fail | |

Gate 9: 18 pass, three fail and one is not worked out. **Gate 9 takes no company off the list of those that pass gates 1, 2, 5, 6, 7, 8, 10 and 13**: Monster Beverage, ADP, Intuit and PayPal pass all nine. Each fails or lacks nothing that the gate reads: three are spared by a leverage of at most 0.25, and Monster Beverage has no net debt.

McDonald's, which gate 8 fails by 0.02, earns eight times its interest. HCA Healthcare fails both gates. PACCAR is the one spared company whose cover is below 6, at 5.36, with the interest of its lending arm in the figure (ADR 0161); it fails gates 1 and 2. Monster Beverage and Airbnb have no interest amount, the first for a refused answer and the second because it owes money and prints no interest line, and neither needs one.

### The gate against what was counted before

| Measure | Found |
|---|---|
| The verdicts and the values of the 22 against the count made by hand before the code (ADR 0163) | The same at all 22 |
| The rows of gates 1, 2, 5, 6, 7, 8, 10 and 13, and the four other files, against `gates-30-leverage` | The same rows, and the same bytes (above) |
| The same code on the first trial's figures of the same 22 (`data/poc/all-us-adr-0137/years.csv`: the twelve months, its interest expense and its net interest expense where it has no other, cash there being cash and short-term investments) | The same verdict at 20. Ford fails there at -4.96, on 1,440 million of interest without Ford Credit's, and is not worked out here. PACCAR fails there at 5.36, its leverage being 1.84 on the smaller cash, and is spared here at 1.16, where long-term marketable securities count as cash (ADR 0143) |
| The command run twice | The same bytes in the seven files |

Where the value differs from the first trial's at a company whose interest is read: Deere is 2.16 there, on a printed operating profit of 6,151 million, and 3.25 here, on 9,246, pretax income with the interest added back (ADR 0145); Sempra is 2.63 there, on 3,806 million, and 2.19 here, on 3,171. Both fail in both.

### The blind readings in place of the run's amounts

| Figure | Readings on the period the gate reads | Against the run | With each in place of the run's amount |
|---|---|---|---|
| Interest expense | 22, one for the twelve months of each company | 20 agree: to the dollar at 18, within 0.4% at CoStar Group, and at Airbnb both have no amount. The other two are the refused answers, which the gate does not read: the reader has 8,375 million at Ford and 2.1 million at Monster Beverage | One verdict would change: Ford would fail at -0.85, on the amount of its refused answer. Monster Beverage passes either way |
| Operating profit | None is of the twelve months | | |
| Total debt, cash and depreciation and amortisation, which decide who is spared | Those of gate 8 (above): 56 readings, none changes gate 8's verdict | | The leverage nearest the sparing limit is Coherent's, 1.31 |

### Verdicts that rest on a value near the limit

None is within 5% of a limit. Of the covers the gate reads, Kroger's 6.80 is the nearest pass and HCA Healthcare's 5.16 the nearest failure; of the leverages that spare, Coherent's 1.31 is the nearest to 1.5.

### What is not shown by this

- **The rule for a company without net debt and without earnings is the author's, and no company of the 22 is one.** Eight of the first trial's 406 are, and each fails gate 10 (ADR 0160).
- **What gate 9 reads for a company that owes much and prints no interest line** is not decided: the non-operating line (ADR 0076) is not built. Apple would be one, were its debt, cash and operating profit read.
- **PACCAR passes on its cash.** With the first trial's cash it is not spared and fails at 5.36. Long-term marketable securities count as cash by the author's choice (ADR 0143); the gate follows it.
- **Caterpillar's printed operating profit is already after the interest of its financial products**, which the figure holds too (ADR 0161). It passes at 7.25 as it stands.
- **Ford's gate 9 waits for an answer on its interest that is kept.** It fails seven other gates.
- **No blind reading is of the twelve months of operating profit**, as for gates 6 and 8.
- **The newest fiscal year in the twelve months' place (ADR 0092) is not built**: no company of the 22 needs it.

## Short-term debt taken out

Decided and done on 2027-01-01 (ADR 0164), with no request and no database opened. No gate reads short-term debt: gates 1, 2, 8, 9 and 13 read total debt, and `pyvalue poc2 gates` takes no run of it. ADR 0141 had kept it in the code as a check at no cost.

| What | Now |
|---|---|
| The figure | Deleted from `pyvalue.poc2.figures`. `pyvalue poc2 run` and `pyvalue poc2 score` refuse `short_term_debt` as they refuse any figure the trial does not have. Eleven figures remain |
| The place "current liabilities" | Deleted, with `lines.current_lines` and `Line.is_current_total`. Which lines a balance sheet adds into its current liabilities is still told (`Line.under_current`): cash and equity read it |
| The rule "only what falls due within a year" | `FigureSpec.within_a_year` is deleted with what it switched in `pyvalue.poc2.place_doubts`: a line named long-term passed over, the doubt `note:<tag>` about a note's line that says it is due within a year, and the sentence that the screen adds short-term and long-term debt |
| The words that tell when a line is due | `borrowing.due_within_a_year` and `borrowing.due_later`, deleted |
| Total debt's words | Written out in `pyvalue.poc2.figures`, in place of a form the two figures of debt shared. The same bytes, still version 3 |
| The statements' figure of the same name, and the first trial | Not touched: the first trial adds short-term and long-term debt |
| The record | The sections above on its runs, its 80 blind readings (`docs/readings/poc2-short-term-debt-80.csv`) and the twelve saved runs that hold it stay. No command reads them: such a run can be neither scored nor judged again |

How it was checked:

| Check | Result |
|---|---|
| A hash of the words and the version of each of the eleven figures, before and after | The same |
| The 72 saved answers of the runs `debt-3`, `cash-4` and `equity-5`, 24 on each of total debt, cash and equity, judged by the code before and after | The same bytes: every verdict, each of 3,066 days with the lines it is read from, and each of 93 doubts in its words. All 72 are kept |
| The suite | 3,321 tests before and 3,309 after. Twelve tests of what only short-term debt had are deleted. The tests that used it as their example of what every figure shares run on total debt: an answer on the made-up company names its long-term debt too, so a day reads 450 where it read 50 |
| Each of the eight regression tests that were moved, with the line of its fix switched off | Fails, all eight |
| `pyvalue poc2 run --help` | Eleven figures |

### What is not shown by this

- **No conversation was held after the change.** What an agent is sent on total debt is made by the same code from the same words; the hash and the saved answers say so, and no run does.
- **The saved answers of the figures of a period were not judged again.** The code that was deleted is reached by a figure of a balance sheet only, and the three that remain were judged.

## The thirteenth figure: cost of revenue

What it cost a company to make, buy and deliver what it sold ([ADR 0165](adr/0165-the-second-trial-reads-cost-of-revenue.md), which holds its rules, its doubts and what changed while it was built). The gross profit of gates 3 and 4 is the revenue less it, worked out by code when those gates are built. Its description is `pyvalue.poc2.cost_of_revenue`, its doubts `pyvalue.poc2.cost_of_revenue_doubts`, and what a report's own sums say of its gross profit `pyvalue.poc2.gross_sums`. Twelve figures can be asked for; it is the thirteenth the trial has had, short-term debt being taken out. Three runs on 2027-01-01, Claude Haiku 5.5 at high effort, USD 3.28; the ledger stands at USD 49.18 of 55.

The author chose three things that day, each on a small example: a lending arm's interest is a cost of revenue where the statement prints it on a line of its own; a utility has none, whichever of its lines is the larger; and it is tried on revenue's 28 companies with UnitedHealth and FedEx. An answer 'none' is never a cost of zero: it says that no gross profit can be read, and the gates then read the operating margin.

### With no request, before the readings

An answer was made by code at each of the 30 companies from the lines the first trial read its cost of revenue from, year by year, and 'none' where the first trial had none. It was judged by the figure's code, and wrong answers were tried.

| What | Count |
|---|---|
| Kept as it stands | 9: Deere, Amazon, Monster Beverage, HP, Insulet, Kimberly-Clark, UnitedHealth, CoStar Group, and Altria with every spelling of its two lines |
| Asked for a reason | 21 |
| Refused | None. Altria's lines cut by fiscal year are refused for six quarters whose reports tag them otherwise than the year's report: the check of the gross profit at work |
| Fiscal years within 0.5% of the first trial's | 230 of 230 both have |
| Wrong answers tried | 240: 'none', every sign turned, each line left out, each line that is never the figure named beside the answer, each cost line named alone at the four companies without a cost |
| Wrong answers kept | None. One answer with a line left out is kept and not wrong: a second spelling at CoStar Group |

What the 21 are asked: `other` and `rest` where the cost is built from lines the page does not call a cost of sales (PayPal, McDonald's, S&P Global, Chevron, Yum! Brands, Kroger, Coeur Mining, FedEx); `arm` for a lending arm's interest left out (Ford, Caterpillar, PACCAR); `named` for a cost of sales or a spelling of it left out (ADP, Caterpillar, Coherent, PulteGroup); `small` (Airbnb, Intuit, FedEx); `no_cost` for each 'none' (HCA Healthcare, Berkshire Hathaway, Revolution Medicines, Blackstone). Sempra's first-trial lines, the gas it bought, are asked about six ways.

Three faults of the figure's own doubts showed on the real reports and on no made-up one, and each has a regression test: Chevron's "Purchased crude oil and products", under the tag of a cost of goods sold, was kept alone with nothing asked; Deere's "Finance and interest income" and Caterpillar's "Interest expense excluding Financial Products" were each asked about as a lending arm's interest left out.

### The blind readings

180 readings by six blind readers, `docs/readings/poc2-cost-of-revenue-180.csv`: 140 amounts and 40 `none`. `docs/readings/README.md` says how they were read and what the close calls are.

### The runs

| Measure | `rev-added-1` | `cor-picked-1` | `cor-drawn-1` |
|---|---|---|---|
| Figure | Revenue, version 1 | Cost of revenue, version 1 | Cost of revenue, version 1 |
| Companies | UnitedHealth, FedEx | 25 picked | 5 drawn |
| Answers kept | 2 | 23 | 3 |
| Refused, 'cannot_tell', not settled | 0 | Caterpillar refused, Blackstone 'cannot_tell' | PulteGroup and Intuit not settled |
| Readings that agree | Not read blind: 20 of 20 fiscal years within 0.5% of the first trial | 124 of 150 | 12 of 30 |
| Readings that differ | | 9 | 6 |
| Quarter inside a longer row | | 6 | 0 |
| Not in the run | | 11 | 12 |
| Cost | USD 0.03 | USD 2.33 | USD 0.92 |

Together the two runs of cost of revenue agree with 136 of 180 readings, 19 of them newest twelve months. 15 differ, six are quarters inside a longer row, and 23 are not in a run.

| Company | Readings | The run | The blind reader |
|---|---|---|---|
| S&P Global | 4 differ, 2 inside a longer row | Its "Operating-related expenses", as the first trial read and as ADR 0083 says | `none`, for a rating agency, with that line as the second reading |
| Yum! Brands | 5 differ, 6% to 50% below | The company restaurants' expenses alone; the franchise and advertising expenses left out with a reason | All three expense lines, as the first trial read |
| Coeur Mining | 6 differ, 7% to 10% above, 15% below in 2016 | "Costs applicable to sales" with the exploration line, a part of the same tag. **Wrong**: 985 million for 2025 where the page prints 898 | "Costs applicable to sales" alone |
| Blackstone | 6 not in the run | 'cannot_tell' in its first reply, with the note "Placeholder" | `none`: an asset manager |
| PulteGroup, Intuit | 12 not in the run | No answer: the limit ended one conversation, a reply cut off the other | Amounts |
| Sempra, HCA Healthcare, Berkshire Hathaway, FedEx | 4 twelve months not in the run | 'none' for every quarter and year, and no twelve months: code makes none of quarters without an amount | `none` |
| Revolution Medicines | 1 twelve months not in the run | 'none' to the first half of 2026 and "Cost of sales" since | An amount that rests on one printed number |

What the measure of ADR 0165 asked for on the pages: Sempra, FedEx and Berkshire Hathaway are 'none', each with its reason, and so is HCA Healthcare; Blackstone has no answer. UnitedHealth is read with both lines in one request. Caterpillar is read with the interest of Financial Products, and its amounts agree with all six readings; its answer is refused for a cost of sales under an older tag that it left without a reason. Deere and Ford are read without their lending arms' interest, which their statements do not print apart.

### The part named for exploration

The run of the drawn kept Coeur Mining's answer, and it is wrong. Coeur states its exploration expense under the tag of its cost of goods sold, as a part of the company, and the agent named that part with the part that is sold, saying that together they make the printed line. Code asked why a line not called a cost of sales is named, and took the reason. The first trial made the same mistake, and its prompt came to say that the parts of a cost of sales add up to the printed line (ADR 0105).

The check was mended in code after the runs, with no word changed: a named part that is called after exploration, depreciation, research, selling or administration is refused, whatever its tag. Judged again with no request, Coeur Mining's answer is refused, and the other 27 saved answers are judged as before, line for line. So of the five drawn, two answers are kept and right, one was kept wrongly and is now refused, and two were not given.

### Against the first trial

Of the fiscal years of the kept answers, 152 agree with the first trial's cost of revenue within 0.5%, and 55 differ, at six companies:

| Company | Years | Why |
|---|---|---|
| Chevron | 10, 4% to 13% above | "Taxes other than on income" added, as the blind reader read |
| Kroger | 10, 1% above | "Rent" added to the merchandise costs; the reader gave it as the second reading |
| McDonald's | 8, up to 5% above | "Other restaurant expenses" added, as the blind reader read |
| PACCAR | 8, 1% above | The interest of its financial services added, the author's choice |
| Yum! Brands | 9, 40% to 50% below | The franchise and advertising expenses left out |
| Coeur Mining | 10, 8% to 10% above | The exploration line added, wrongly |

### What it cost

USD 3.28 for the three runs, where they were to stop at USD 3.00: the limit stops new requests, and those under way when it was reached were paid for. The run of the 25 picked cost nine cents a company, where a figure of the income statement had cost two to five. Seven answers came in one request (Amazon, Monster Beverage, Insulet, HCA Healthcare, UnitedHealth, FedEx, CoStar Group). The costliest were Chevron (USD 0.43, eight requests), Coeur Mining (0.37, eleven), PACCAR (0.30), Intuit (0.26) and PulteGroup (0.25): a statement that lists its costs one by one, or by parts of the company, is asked about each line. The blind readings took about 1,060,000 tokens, not on the ledger.

### What is not shown by this

- **Five of the 30 companies have no kept answer**: Caterpillar and Coeur Mining are refused, Blackstone is 'cannot_tell', PulteGroup and Intuit were not given. No run holds all 30, so gates 3 and 4 have no one run to read.
- **The words were not tuned.** The run of the picked left no money for a second run, and no word was changed after it. Yum! Brands' reading is the one the words might have mended.
- **The drawn measure is three companies**, and one of the three was wrong.
- **A doubt that asks can be answered wrongly.** Coeur Mining's was. The doubts `other`, `rest`, `nature` and `small` ask; what they let through is found only by a reading of the page.
- **The blind readers were given the author's rules.** They are no test of the rules themselves: 118 readings have a second reading.
- **Revenue of UnitedHealth and FedEx was not read blind.**
- **FedEx changed its fiscal year and spun off its freight business on 1 June 2026**: its newest twelve months add a year with the business to quarters without it. It is 'none' in every period.

## A franchisor's cost of revenue

On 2027-01-01 the author decided that a franchisor's expenses of its franchise business, and the advertising it pays from its franchisees' contributions, are a cost of revenue ([ADR 0166](adr/0166-a-franchisors-franchise-and-advertising-expenses-are-a-cost-of-revenue.md), which holds the example the author was asked on: restaurant expenses 33, franchise expenses 4 and advertising 10 are 47). The franchise fees and the contributions are in the revenue (ADR 0153), and these lines are what they cost. It settles what the run of cost of revenue left open at Yum! Brands, and gate 4 turned on it: the saved answer, with the restaurants' expenses alone, gave a spread of 10.68 points.

The rule is a check in code that refuses, `franchise:<tag>`, and no sentence in the figure's words, which stay version 1. A saved answer's file is named by the version of its words: with new words every company would have been asked again. The check is told by the printed name: a line of an income statement, for the company as a whole, that the page names after a franchise and that is an expense. A line named after refranchising or after a tax is none, and a line the reports' own sums add to the profit is an income. A named franchise line is no longer asked about under `other`, nor listed under `rest` where it is left out.

| What | Found, with no request |
|---|---|
| The 28 saved answers judged again | Yum! Brands' is refused, for "Franchise advertising and other services expense", "Franchise and license expenses" and "Franchise and property expenses" |
| The other 27 | Every period has the amount, the lines and the state it had. McDonald's is asked three doubts fewer: why it names "Franchised restaurants-occupancy expenses". Coeur Mining's is refused by the check mended after its run, as recorded above |

Yum! Brands was then asked again, in the run `cor-1` below: kept in four requests, USD 0.17, with all three lines named from 2018 and the franchise expenses before.

| Measure | Yum! Brands in `cor-1` |
|---|---|
| Its six blind readings | Five agree to the dollar; the sixth is a quarter inside a longer row, as before |
| Its fiscal years against the first trial | Nine of ten within 0.5%. 2017 is 8.0% above: 3,191 million where the first trial had 2,954, without the franchise and property expenses of 237 |
| Gate 3 | 44.70%, where the saved answer gave 67.35%. It passes either way |
| Gate 4 | 2.20 points, where the saved answer gave 10.68: it passes |

### What is not shown by this

- **The name rule was tried on two franchisors**, Yum! Brands and McDonald's. A cable company's franchise fees, paid to a town, would be refused for too: no company of the 30 prints such a line.
- **A franchise line stated by a part of the company is still asked about** when it is named, as Yum! Brands' continuing operations of 2016 were.

## Gates 3 and 4: the gross margin

Gates 3 and 4, `gross_margin` and `gross_margin_steadiness`, are worked out by code from the saved runs of revenue, of cost of revenue and of operating profit, with no conversation ([ADR 0167](adr/0167-the-second-trial-works-out-gates-3-and-4.md), which holds the rules and their small examples): `pyvalue poc2 gates --operating-run op-5 --pretax-run pt-4 --tax-run tax-3 --debt-run debt-3 --cash-run cash-4 --equity-run equity-5 --revenue-run rev-3 --net-income-run ni-2 --operating-cash-flow-run ocf-1 --depreciation-run da-1 --interest-run ie-1 --cost-of-revenue-run cor-1 --name gates-30-gross`, on 2027-01-01. A period's two margins are in `pyvalue.poc2.gross_margin`, and `gross_margins.csv` holds them: one row a fiscal year and one for the newest twelve months of each of the 30 companies of revenue, 325 rows. The two gates are in `pyvalue.poc2.margin_gates`, beside gate 5, which moved there; what every gate shares moved to `pyvalue.poc2.gate_parts`, and the files of `gates-30-service` were the same bytes after the move. One file holds the eleven gates of a company.

The author's choice of that day: Intuit, whose reply on its cost of revenue had been cut off, is asked before the gates are worked out, and nobody else. The other answers were all five companies without a kept answer, those five with the operating profit of Berkshire Hathaway and FedEx, and nobody.

| Rule | In the periods the gates read at the 30 companies |
|---|---|
| The gross margin is the revenue less the cost of revenue, over the revenue | 21 companies, with Yum! Brands and Intuit |
| A period answered 'none' is read by its operating margin, against the same limits | Sempra and HCA Healthcare. Berkshire Hathaway and FedEx are 'none' too, and have no operating profit |
| A gate never mixes the two margins; the twelve months are 'none' where one of their quarters is | Revolution Medicines: 'none' to the first half of 2026 and a cost of sales since. Its gate 3 reads the operating margin, which it does not have |
| The spread of gate 4 is the population's standard deviation, held against the limit exactly | The widest that passes is Altria's, 5.66 points |
| A period whose revenue is zero or below fails either gate | None |
| Fewer than ten fiscal years: no verdict of gate 4 | Airbnb, seven years, and Revolution Medicines, eight |
| A missing amount leaves a gate not worked out | Seven companies, below |

### The runs `rev-3` and `cor-1`

The command takes one run a figure, and each of the two figures was read in more than one.

| Run | Made of | Result |
|---|---|---|
| `rev-3` | The 30 saved answers of `rev-2` and `rev-added-1` copied in and replayed | All 30 kept, no row added to the ledger, the 1,580 rows of the two runs |
| `cor-1` | 27 saved answers of `cor-picked-1` and `cor-drawn-1` copied in and replayed; Yum! Brands and Intuit asked; PulteGroup not named | 26 kept, Caterpillar and Coeur Mining refused, Blackstone 'cannot_tell'. 1,467 rows: 275 fiscal years, 1,169 quarters and 23 newest twelve months |

Intuit's answer came in six requests, USD 0.24, and is kept: the product and service lines of its cost of revenue. All six of its blind readings agree within 5%, and its ten fiscal years are the first trial's within 0.5%. The run stopped at USD 49.98 and cost USD 0.41 in ten requests; the ledger stands at USD 49.58 of 55. Held against the 180 blind readings, `cor-1` agrees with 147, where the two runs before agreed with 136: Yum! Brands' five and Intuit's six. Ten differ, S&P Global's four and Coeur Mining's six, whose answer is refused; six are quarters inside a longer row, and 17 are not in the run.

### The 30 companies

| Company | Read by | Gate 3, at least 35% | Gate 4, at most 7 points |
|---|---|---|---|
| Deere | Gross margin | Passes: 36.42% | Passes: 3.00 |
| Ford | Gross margin | Fails: 8.38% | Passes: 2.79 |
| PayPal | Gross margin | Passes: 40.55% | Passes: 3.10 |
| ADP | Gross margin | Passes: 46.60% | Passes: 1.79 |
| McDonald's | Gross margin | Passes: 57.62% | Passes: 4.99 |
| Amazon | Gross margin | Passes: 51.37% | Passes: 4.73 |
| Monster Beverage | Gross margin | Passes: 55.26% | Passes: 4.22 |
| HP | Gross margin | Fails: 19.16% | Passes: 1.33 |
| Airbnb | Gross margin | Passes: 83.12% | Not worked out: 7 fiscal years |
| CoStar Group | Gross margin | Passes: 78.31% | Passes: 1.45 |
| Kroger | Gross margin | Fails: 22.46% | Passes: 0.57 |
| PulteGroup | Gross margin | Not worked out: cost of revenue is missing | Not worked out: cost of revenue is missing |
| Coeur Mining | Gross margin | Not worked out: cost of revenue is missing | Not worked out: cost of revenue is missing |
| Intuit | Gross margin | Passes: 80.63% | Passes: 1.73 |
| Caterpillar | Gross margin | Not worked out: cost of revenue is missing | Not worked out: cost of revenue is missing |
| Sempra | Operating margin | Fails: 23.33% | Passes: 4.38 |
| PACCAR | Gross margin | Fails: 20.15% | Passes: 1.46 |
| Insulet | Gross margin | Passes: 71.88% | Passes: 4.29 |
| Coherent | Gross margin | Passes: 38.16% | Passes: 3.18 |
| S&P Global | Gross margin | Passes: 71.12% | Passes: 2.17 |
| HCA Healthcare | Operating margin | Fails: 15.48% | Passes: 1.67 |
| Chevron | Gross margin | Fails: 30.28% | Passes: 2.89 |
| Berkshire Hathaway | Operating margin | Not worked out: operating profit is missing | Not worked out: operating profit is missing |
| Kimberly-Clark | Gross margin | Passes: 36.48% | Passes: 2.65 |
| Yum! Brands | Gross margin | Passes: 44.70% | Passes: 2.20 |
| Revolution Medicines | Operating margin | Not worked out: operating profit is missing | Not worked out: 8 fiscal years |
| Altria | Gross margin | Passes: 63.35% | Passes: 5.66 |
| Blackstone | Gross margin | Not worked out: cost of revenue is missing | Not worked out: cost of revenue is missing |
| UnitedHealth | Gross margin | Fails: 19.84% | Passes: 1.88 |
| FedEx | Operating margin | Not worked out: operating profit is missing | Not worked out: operating profit is missing |

Gate 3: 15 pass, 8 fail, 7 are not worked out. Gate 4: 22 pass, none fails, 8 are not worked out. Fourteen companies pass both.

The four companies that passed the nine gates built before pass gates 3 and 4 too, so **four pass all eleven: PayPal, ADP, Monster Beverage and Intuit**. McDonald's passes ten, and fails gate 8 at a leverage of 2.52.

### The gates against what was counted before

| Measure | Result |
|---|---|
| The verdicts and the values of gates 3 and 4 | Those counted by hand before the code (ADR 0167), at every company. Intuit and Yum! Brands, asked since, pass both, as the first trial's figures had them |
| The rows of gates 1, 2, 5 to 10 and 13 | The same as in `gates-30-service` |
| `returns.csv`, `margins.csv`, `conversions.csv`, `leverage.csv`, `interest_cover.csv` | The same bytes as in `gates-30-service` |
| `refused.csv` | Six rows, three of them new: the cost of revenue of Coeur Mining, Caterpillar and Blackstone |
| The command run twice | The same bytes in all eight files |
| The same code on the first trial's figures of the 30 | The same two verdicts at 23. The seven: Caterpillar, Coeur Mining and PulteGroup have a cost there and no kept answer here; FedEx passed gate 3 there at 74.53% on a cost that left its salaries out, and is 'none' here; Revolution Medicines passed there at 99.83%; Sempra and HCA Healthcare had no cost and no operating profit there, and fail gate 3 here by their operating margin |

### The blind readings in place of the run's amounts

Each blind reading of cost of revenue that falls on a period the gates read, and differs from the run's amount, was put in the run's place and the two gates worked out again: 11 newest twelve months and 24 fiscal years.

No verdict of a company with a kept answer changes. Four companies without a verdict would get one for gate 3 with the reader's amount: Caterpillar, 32.92%, and PulteGroup, 26.33%, would fail; Coeur Mining, 56.55%, would pass; and Revolution Medicines would pass at 99.83% on the cost of its first two quarters of sales, which the rule for twelve months with a 'none' quarter keeps from happening.

### Verdicts that rest on a value near the limit

| Company | Gate | Value | Limit |
|---|---|---|---|
| Deere | 3 | 36.42% | 35%. Read without its lending arm's interest, which its statement does not print apart (ADR 0165) |
| Kimberly-Clark | 3 | 36.48% | 35% |

No verdict of gate 4 is within 5% of its limit.

### What is not shown by this

- **Seven of the 30 companies have no verdict of gate 3.** Caterpillar, Coeur Mining, Blackstone and PulteGroup have no kept cost of revenue; Berkshire Hathaway, FedEx and Revolution Medicines are read by an operating margin, and operating profit is read at 22 companies that they are not among.
- **Intuit's cost leaves out "Amortization of acquired technology"**, which its statement prints with its two cost lines under "Cost of revenue", and which the blind reader counts. The cost is 4% lower by the run, inside the 5% two amounts agree within; the first trial read the same lines. Gate 3 is 80.63% by the run and about 79.7% with the line.
- **S&P Global is read by a gross margin** where its blind reader says 'none' (ADR 0165). It passes both gates either way: by its operating margin at 48.71% and 6.82 points, which is within 5% of gate 4's limit, and would be 7.19 by the sample's standard deviation.
- **No twelve months of revenue or of operating profit was read blind**: the twelve months of cost of revenue were.
- **The fallback to the newest fiscal year** where no twelve months can be made (ADR 0092) is not built. No company of the 30 needs it.

## The fourteenth figure: the share count

How many shares a company's profit is divided among: the average diluted count a report states ([ADR 0168](adr/0168-the-second-trial-reads-the-share-count-the-average-diluted.md), which holds its rules, its doubts and what changed while it was built). Gate 11 asks whether a company keeps it down. Its description is `pyvalue.poc2.share_count`, its doubts `pyvalue.poc2.share_count_doubts`, the reading of its periods `pyvalue.poc2.stated_periods`, and the rule that puts the counts of a company's reports on one basis `pyvalue.poc2.share_basis` ([ADR 0169](adr/0169-share-counts-of-a-companys-reports-are-put-on-one-basis.md)). Thirteen figures can be asked for. Two runs on 2027-01-01, Claude Haiku 5.5 at high effort, USD 0.16; the ledger stands at USD 49.74 of 55.

The author chose three things that day. The figure is the average diluted count, asked on a made-up report that prints 100 shares on its balance sheet, 99 on its cover page and 104 as the diluted average: 104. The agent names its line, where Claude had recommended that code read the two standard tags with no conversation. And it is tried on all 35 companies the trial has read a figure for.

It is the one figure that is no amount of money, and two things follow.

- **A conversation on it is shown numbers of shares alone.** The company's reports are read a second time, in shares (`stated_periods.in_shares`, `Desk.counted`): the tables, the list of every tag and every tool hold counts, and no amount of money. An opening is 10,000 to 19,000 characters, a tenth of one on money.
- **It is never added or subtracted.** A fiscal year has the count a report states for the year, and a quarter the count a report states for the three months. The fourth quarter has none, nor a quarter no report counts shares for, and there are no twelve months.

### On one basis

A report counts its shares as they stand when it is filed. After a split of two for one every later report counts twice the shares, and states only the two years before it again. Code walks the reports from the oldest and takes the ratio at which each states an earlier period again; where every ratio of a report is one number, every count of the reports before it is multiplied by that number. A report that states its counts a thousand or a million times off is told the same way, and the larger count is right.

| Company | What code found in the reports | Periods of the run multiplied |
|---|---|---|
| Amazon | 20 for 1, first in the report of July 2022 | 20 by 20 |
| Apple | 4 for 1, October 2020 | 10 by 4 |
| CoStar Group | 10 for 1, July 2021 | 16 by 10 |
| Netflix | 10 for 1, January 2026 | 34 by 10 |
| Sempra | 2 for 1, November 2023 | 25 by 2 |
| PACCAR | 3 for 2, February 2023; three reports of 2019 a million times off | 19 by 3/2, 3 by 1,500,000 |
| Monster Beverage | 3 for 1, March 2017; 2 for 1, May 2023; 2 for 1, in the quarterly report of November 2026, which no yearly report has stated again | 23 by 4, 18 by 2 |
| McDonald's | Every report since February 2024 a million times off, twelve so far | 17 by 1,000,000 |
| Coherent | One quarterly report, of May 2020, a thousand times off | 1 by 1,000 |

39 of the 345 fiscal years and 147 of the 1,123 quarters are multiplied. The file of the run says by what, in its column `reason`. The blind readers found the same nine splits on the pages, with the same ratios.

### With no request, before the readings

An answer was made by code at each of the 35 companies from the standard tags it states: the diluted average, and the one line for the basic and the diluted average. It was judged by the figure's code, and wrong answers were tried. No number of shares was printed.

| What | Count |
|---|---|
| Kept as it stands | 29 |
| Asked for a reason | 5: `jump` at Airbnb and Revolution Medicines, in the year each went public, at Coeur Mining in 2025 and at Blackstone in three years; `two` at Altria, where one report states both standard tags with two counts |
| Refused | 1: Berkshire Hathaway, which states neither tag and prints its average by class |
| Fiscal years read | 335 of 345; the ten are Berkshire Hathaway's |
| Quarters read, inside their year, left empty | 1,090, 344 and 33 of 1,467; the 33 are Berkshire Hathaway's |
| Wrong answers tried | 105: the basic average, the basic and the diluted average together, and 'none', at each company |
| Wrong answers kept | None |

Five things showed on the real reports and on no made-up one, and each was mended in code before any request (ADR 0168, "What changed while it was built"): one count that a report states under two tags was read twice; a quarter no report counts shares for was left empty, at Yum! Brands and FedEx, which changed their fiscal calendars; a line in a note under its standard tag was asked about at six companies; a second line was told by another report's statement of the period; and a count typed without its millions was shown as 0.0. The rule for a fault of scale changed too (ADR 0169): the larger count is right, and not the scale most reports state, since every report of McDonald's since 2024 is off.

### The blind readings

175 readings by seven blind readers, `docs/readings/poc2-share-count-175.csv`, and the splits the pages state, `docs/readings/poc2-share-splits-35.csv`: five periods at each company, the newest fiscal year, the fifth before it, two more fiscal years and one quarter. All are amounts. `docs/readings/README.md` says how they were read, and what the second readings are.

### The runs

| Measure | `sc-picked-1` | `sc-drawn-1` | `sc-1` |
|---|---|---|---|
| Companies | The 30 picked | The 5 drawn, the words frozen | All 35, the saved answers judged again |
| Answers kept | 30 of 30 | 5 of 5 | 35 of 35 |
| Readings that agree within 5% | 150 of 150 | 25 of 25 | 175 of 175 |
| Readings that agree within 0.5% | 150 | 25 | 175 |
| Readings the run gives to the share | 148 | 25 | 173 |
| Requests | 53 | 6 | None |
| Cost | USD 0.14 | USD 0.01 | USD 0.00 |

No reading differs, so no word was changed: the words are version 1. The two readings that are not given to the share are McDonald's 2021 and 2025, 0.03% and 0.06% off: a report that states 716.4 million shares as 716 has lost the decimal, and a million times 716 is 716.0 million.

- **Periods.** 345 of 345 fiscal years have a count, and 1,123 of 1,467 quarters. The other 344 quarters are inside their year: 336 fourth quarters, and eight no report counts shares for, three of Yum! Brands' after its change of calendar in 2016 and five of FedEx's after it moved its year end in 2026. No period is left empty or said not to be stated, and no number is quoted from a page.
- **Against the two standard tags alone.** 335 fiscal years are the count code reads from them with no conversation. The other ten are Berkshire Hathaway's, which states neither: the agent read the average of its Class A shares to June 2016 and its "Average equivalent Class A shares outstanding" after, under the tag of a basic average and by class, and all five of its readings agree.
- **The lines.** 31 companies are read from the diluted average alone. Revolution Medicines and Insulet are read from it and from the one line for both averages. Altria is read in thirteen lines cut by day: its reports tag some periods under the one tag, some under the other, and some under both with two counts.
- **The doubts.** Six, all `jump`, each answered with a reason: Airbnb's 2021 and Revolution Medicines' 2020, whose preferred shares became common shares when they went public; Coeur Mining's 2025, shares given for a takeover; and Blackstone's 2017, 2018 and 2019.

### What it cost

USD 0.16 for 35 companies and 59 requests: half a cent a company, the least of any figure of a period. A conversation on it is shown a tenth of what one on money is, and 23 of the 35 took one request. The blind readings took about 1,250,000 tokens of the session, which are not on the ledger.

### What is not shown by this

- **Gate 11 was not worked out by these runs.** What it compares, and what it says of a company with fewer than six fiscal years, was decided afterwards (ADR 0170): see "Gate 11: the growth of the share count" below.
- **Blackstone's count is not one kind of count in every year.** Its diluted average holds about 530 million partnership units in 2016 and 2018 and leaves them out in 2017 and from 2019, as antidilutive: 1,195 million, 666, 1,207, 676. It is as printed, and a growth over the five years to 2025 does not cross it.
- **A year of loss counts fewer shares.** The diluted average is the basic one where options and convertible debt would make the loss per share smaller: Airbnb's 2019 and 2020, Ford's 2020 and 2025, Amazon's 2022, every year of Revolution Medicines. Each such company fails gate 10 already.
- **A report is followed where it differs from the year's own.** Archer-Daniels-Midland's 2020 is 565 million in the report of February 2023, which the run and the reading take, and 563 in the report of 2021, with the same earnings per share.
- **A split the reports never state again is not found**: where a report is missing between two others. `jump` asks only about a year more than one and a half times the year before, or under two thirds of it.
- **The readers were not blind on the splits as they were on the counts.** Each wrote down what it remembered before it opened a page, and most remembered their companies' splits. None remembered Monster Beverage's of 2026, which the pages and the rule both give.
- **Only five periods a company were read blind**, 35 of them quarters. The 1,088 other quarters and 205 other fiscal years are held against nothing but the two standard tags.

## Gate 11: the growth of the share count

Gate 11, `share_count_growth`, is worked out by code from the saved run of the share count, with no conversation and no request ([ADR 0170](adr/0170-the-second-trial-works-out-gate-11.md), which holds the rules and their small example): `pyvalue poc2 gates --operating-run op-5 --pretax-run pt-4 --tax-run tax-3 --debt-run debt-3 --cash-run cash-4 --equity-run equity-5 --revenue-run rev-3 --net-income-run ni-2 --operating-cash-flow-run ocf-1 --depreciation-run da-1 --interest-run ie-1 --cost-of-revenue-run cor-1 --share-count-run sc-1 --name gates-35-shares`, on 2027-01-01. The gate is in `pyvalue.poc2.gates`, beside gate 10, and one file holds the twelve gates of a company. No file of years is written: the counts are those of the run's `diluted_shares_average.csv`. The ledger stays at USD 49.74 of 55.

The author's choice of that day, asked on a made-up company whose year 2020 counts 100 shares and whose year 2025 counts 104, while its third quarter of 2021 counts 100 and its third quarter of 2026 counts 107: the gate holds the newest fiscal year against the fifth before it, 104 against 100. The other answers were the newest quarter against the same quarter five years before, and whichever of the two is the newest.

| Rule | In the years the gate reads at the 35 companies |
|---|---|
| The gate passes where the count of the newest fiscal year is at most 1.01 to the fifth power times that of the fifth fiscal year before it. Exactly 1% a year passes, and no root is taken for the verdict | 70 fiscal years, two at each company. 25 companies pass, and 21 of them count fewer shares than five years before |
| Only the two years are read | Every year between them has a count too |
| Both counts are on the basis of the newest report (ADR 0169) | Five of the 70 counts are multiplied by code, as the run's file says in its column `reason`: Monster Beverage's older year by 4 and its newest by 2, Sempra's older year by 2, Netflix's older year by 10, and McDonald's newest by a million, its report being off in scale |
| A company with fewer than six fiscal years that follow one another has no verdict | None: Airbnb has seven and Revolution Medicines eight |
| Where one of the two years has no count, or the answer was not kept, the gate is not worked out | None: all 35 answers of `sc-1` are kept |

### The 35 companies

The growth is a year's, between the two years named by their last days. The last column counts the company's other gates in `gates.csv`: passed, failed, not worked out.

| Company | From the year to | To the year to | Shares, in millions | Growth a year | Gate 11 | The other gates |
|---|---|---|---|---|---|---|
| Deere | 2021-10-31 | 2026-11-01 | 314.0 to 270.8 | -2.92% | Passes | 6, 5, 0 |
| Ford | 2020-12-31 | 2025-12-31 | 3,973.0 to 3,979.0 | 0.03% | Passes | 2, 8, 1 |
| PayPal | 2020-12-31 | 2025-12-31 | 1,187.0 to 968.0 | -4.00% | Passes | 11, 0, 0 |
| ADP | 2021-06-30 | 2026-06-30 | 428.1 to 403.3 | -1.19% | Passes | 11, 0, 0 |
| McDonald's | 2020-12-31 | 2025-12-31 | 750.1 to 716.0 | -0.93% | Passes | 10, 1, 0 |
| Amazon | 2020-12-31 | 2025-12-31 | 10,198.0 to 10,827.0 | 1.20% | Fails | 9, 2, 0 |
| Monster Beverage | 2020-12-31 | 2025-12-31 | 2,139.2 to 1,968.9 | -1.65% | Passes | 11, 0, 0 |
| HP | 2021-10-31 | 2026-10-31 | 1,220.0 to 926.0 | -5.37% | Passes | 9, 2, 0 |
| Airbnb | 2020-12-31 | 2025-12-31 | 284.0 to 623.0 | 17.01% | Fails | 5, 1, 5 |
| Caterpillar | 2020-12-31 | 2025-12-31 | 548.6 to 472.3 | -2.95% | Passes | 7, 2, 2 |
| Sempra | 2020-12-31 | 2025-12-31 | 584.5 to 653.8 | 2.27% | Fails | 5, 6, 0 |
| PACCAR | 2020-12-31 | 2025-12-31 | 521.2 to 526.8 | 0.21% | Passes | 8, 3, 0 |
| Insulet | 2020-12-31 | 2025-12-31 | 65.9 to 71.9 | 1.74% | Fails | 7, 4, 0 |
| Coherent | 2021-06-30 | 2026-06-30 | 115.0 to 195.4 | 11.18% | Fails | 5, 6, 0 |
| S&P Global | 2020-12-31 | 2025-12-31 | 242.1 to 305.1 | 4.73% | Fails | 9, 2, 0 |
| HCA Healthcare | 2020-12-31 | 2025-12-31 | 343.6 to 239.5 | -6.96% | Passes | 8, 3, 0 |
| Chevron | 2020-12-31 | 2025-12-31 | 1,870.0 to 1,856.0 | -0.15% | Passes | 6, 5, 0 |
| Berkshire Hathaway | 2020-12-31 | 2025-12-31 | 1.6 to 1.4 | -2.04% | Passes | 0, 3, 2 |
| Kimberly-Clark | 2020-12-31 | 2025-12-31 | 342.5 to 333.2 | -0.55% | Passes | 5, 0, 0 |
| Yum! Brands | 2020-12-31 | 2025-12-31 | 307.0 to 281.0 | -1.75% | Passes | 4, 1, 0 |
| Revolution Medicines | 2020-12-31 | 2025-12-31 | 54.9 to 190.1 | 28.21% | Fails | 0, 1, 4 |
| Altria | 2020-12-31 | 2025-12-31 | 1,859.0 to 1,683.0 | -1.97% | Passes | 4, 1, 0 |
| Blackstone | 2020-12-31 | 2025-12-31 | 697.3 to 780.2 | 2.27% | Fails | 1, 2, 2 |
| T-Mobile | 2020-12-31 | 2025-12-31 | 1,154.7 to 1,131.1 | -0.41% | Passes | 3, 0, 0 |
| Archer-Daniels-Midland | 2020-12-31 | 2025-12-31 | 565.0 to 484.0 | -3.05% | Passes | 2, 1, 0 |
| CME Group | 2020-12-31 | 2025-12-31 | 358.5 to 360.3 | 0.10% | Passes | None |
| Netflix | 2020-12-31 | 2025-12-31 | 4,542.1 to 4,343.9 | -0.89% | Passes | None |
| Apple | 2021-09-25 | 2026-09-26 | 16,864.9 to 14,720.3 | -2.68% | Passes | None |
| UnitedHealth | 2020-12-31 | 2025-12-31 | 961.0 to 911.0 | -1.06% | Passes | 1, 1, 0 |
| FedEx | 2021-05-31 | 2026-05-31 | 268.0 to 239.0 | -2.26% | Passes | 0, 0, 2 |
| CoStar Group | 2020-12-31 | 2025-12-31 | 383.3 to 420.7 | 1.88% | Fails | 7, 4, 0 |
| Kroger | 2021-01-30 | 2026-01-31 | 781.0 to 655.0 | -3.46% | Passes | 7, 4, 0 |
| PulteGroup | 2020-12-31 | 2025-12-31 | 269.4 to 199.5 | -5.83% | Passes | 6, 3, 2 |
| Coeur Mining | 2020-12-31 | 2025-12-31 | 242.5 to 614.7 | 20.44% | Fails | 5, 4, 2 |
| Intuit | 2021-07-31 | 2026-07-31 | 273.0 to 277.0 | 0.29% | Passes | 11, 0, 0 |

25 pass and ten fail; none is left without a verdict. The file holds 35 companies where `gates-30-gross` held 32: CME Group, Netflix and Apple have no other gate worked out, so gate 11 is their one row.

The four companies that passed the eleven gates built before pass gate 11 too, so **four pass all twelve: PayPal, ADP, Monster Beverage and Intuit**. McDonald's passes eleven, and fails gate 8 at a leverage of 2.52. Amazon, which failed two gates, fails a third.

### The gate against what was counted before

| Measure | Result |
|---|---|
| The verdicts and the values of gate 11 | Those counted by hand before the code (ADR 0170), at every company: 25 pass, ten fail |
| The rows of gates 1 to 10 and 13 | The same bytes as in `gates-30-gross` |
| `returns.csv`, `margins.csv`, `gross_margins.csv`, `conversions.csv`, `leverage.csv`, `interest_cover.csv`, `refused.csv` | The same bytes as in `gates-30-gross` |
| The command run twice | The same bytes in all eight files |
| The counts code reads from the two standard tags alone | The run reads 34 of the 35 companies from those two tags and nothing else (`lines.csv`), so their verdicts are the same. Berkshire Hathaway states neither tag: its count is the agent's, the equivalent of its Class A shares |

The first trial read no share count, so there is nothing of it to hold the gate against.

### The blind readings in place of the run's counts

The blind readings of the share count were made for this gate: at every company the newest fiscal year and the fifth before it are among the five periods read (ADR 0168, decision 12). With the readers' two counts in the run's place the gate comes to the same verdict at 35 of 35 companies. At 34 both counts are the run's to the share; McDonald's two are 0.03% and 0.06% off, and its growth is -0.92% by the readings and -0.93% by the run.

### Verdicts that rest on a value near the limit

The limit is a count 5.10% above that of five years before. These seven companies are within 5% of it: the last column says how far the newest count would have to move for the verdict to turn.

| Company | Growth a year | Gate 11 | The newest count to the limit |
|---|---|---|---|
| Amazon | 1.20% | Fails | 1.0% lower |
| Insulet | 1.74% | Fails | 3.6% lower |
| CoStar Group | 1.88% | Fails | 4.3% lower |
| Intuit | 0.29% | Passes | 3.6% higher |
| PACCAR | 0.21% | Passes | 4.0% higher |
| CME Group | 0.10% | Passes | 4.6% higher |
| Ford | 0.03% | Passes | 4.9% higher |

Every one of the fourteen counts agrees with its blind reading to the share. Amazon's verdict rests on 109 million shares of 10,827 million.

### What is not shown by this

- **The gate is up to a year behind.** It reads the newest fiscal year, and 32 of the 35 companies have a quarter after it. Held by the newest quarter against the same quarter five years before, which the author passed over, four companies that fail would pass: Airbnb, Sempra, Insulet and CoStar Group. None of the four passes its other gates. FedEx, which moved its year end, has no quarter five years back.
- **A year of loss counts fewer shares** (ADR 0168): its diluted average is the basic one. Ford's two years are both years of loss. Airbnb's older year, 2020, is one, and so are both of Revolution Medicines'; each fails by far more than the difference.
- **Blackstone's count is not one kind in every year** (ADR 0168). The five years to 2025 do not cross the change, so its 2.27% is of one kind of count.
- **Shares given for a takeover fail the gate as any other.** Coeur Mining's count grew by 20.44% a year, and the doubt the run raised on its 2025 was answered with shares given for a takeover. The gate asks whether the count was kept down, not why it rose.
- **The legacy screen read the shares outstanding on a day**, from EODHD. The gate is not held against it: the figure is another, by the author's choice (ADR 0168).
- **A young company is not met.** The rule for fewer than six fiscal years, and the one for a count that is missing, are shown on made-up years only.
