# What the QARP screen reads

- Status: **The choices and the list of figures were decided by the author on 2026-12-07,** one at a time. The section "What the author decided" holds the decisions, and it overrides the draft tables above it wherever they differ; the tables are brought in line when the walk-through of the proposal is finished. What a metric has to deal with is collected in `docs/metric-design-notes.md`. It is phase A of the analysis of the SEC's filings (part 2 of step 5, ADR 0045): the list the tags are measured against. What is agreed becomes a decision record in part 3 and replaces the list of 28 figures of ADR 0029.
- It names no tag and no source. The same list is read from every source.

## Why this list is written first

The 28 figures we have were chosen from what EODHD's payload offered. The author's points of 2026-12-07 turn that round: the goal is to find quality companies at a reasonable price, the screen for now is QARP, and the normalised figures are designed for the metrics that read them. The legacy metrics are a reference, not a template.

So this document starts from the questions a QARP screen asks, lists what each needs from a company's statements, and gives every input one meaning. The census of the SEC's tags (`docs/sec-tags.md`) then measures how well the filings give each input.

## What a QARP screen asks

The legacy screen has 21 metrics: 16 in its 14 gates and 5 more in its ranking. They answer eight questions. The questions stay when the metrics are designed again.

| # | Question | How the legacy screen measures it | Reads |
|---|---|---|---|
| 1 | Does the business earn a high return on the capital in it, year after year? | Return on invested capital for each of ten years: how many years above 12%, the worst year, the median of seven | Operating income, income tax, pretax income; debt, equity, cash |
| 2 | Are its margins high and steady? | Gross margin now and its spread over ten years; the lowest operating margin of seven years and its spread over ten | Revenue, cost of revenue, gross profit, operating income |
| 3 | Do its profits arrive as cash? | Operating cash flow against net income, now and as the median of ten years | Operating cash flow, net income |
| 4 | Can it carry its debt? | Net debt against EBITDA; operating income against interest | Debt, cash, operating income, depreciation and amortisation, interest expense |
| 5 | Does it avoid losses? | Years with a loss among ten | Net income |
| 6 | Does it keep its share count down? | Growth of the share count over five years | Shares outstanding |
| 7 | Does it grow what it earns for its owners, and does new capital earn well? | Growth of owner earnings over ten years; the return on the capital added in five years | The inputs of question 1; capital expenditure, depreciation and amortisation; current assets and liabilities, cash, short-term debt |
| 8 | Is the price reasonable? | Operating income, free cash flow and owner earnings against enterprise value; dividends and buybacks against the market value | The inputs above; dividends paid, shares bought back and issued; and the price |

## The inputs

How to read the tables:

- **Needed as**: *years* is one value per fiscal year, for up to ten reports; *TTM* is the trailing twelve months, which needs the quarterly reports; *latest* is the newest balance sheet, yearly or quarterly.
- **Legacy**: whether a metric of the legacy screen reads it.
- **In the 28**: whether it is among the figures of ADR 0029.

### Income statement

| Input | Its one meaning | Needed as | Legacy | In the 28 |
|---|---|---|---|---|
| `revenue` | Sales to customers, after returns and sales taxes | Years, TTM | Yes | Yes |
| `cost_of_revenue` | The cost of the goods and services sold | Years, TTM | Yes | Yes |
| `gross_profit` | Revenue less cost of revenue | Years, TTM | Yes | Yes |
| `operating_income` | Profit from operations, before interest and tax. See choice 3 | Years, TTM | Yes | Yes |
| `interest_expense` | Interest charged on debt in the period | Years, TTM | Yes | Yes |
| `interest_income` | Interest earned on cash and investments | Years, TTM | In a fallback | No |
| `pretax_income` | Profit before income tax | Years | Yes | Yes |
| `income_tax` | Income tax charged to the period. Negative for a credit | Years | Yes | Yes |
| `net_income` | Profit of the whole group, minority shareholders' part included. See choice 4 | Years, TTM | Yes | Yes, but its meaning was not fixed |
| `net_income_to_parent` | The part of it that belongs to the parent company's shareholders | Years, TTM | In a fallback, as net income to common shareholders | No |

### Cash-flow statement

| Input | Its one meaning | Needed as | Legacy | In the 28 |
|---|---|---|---|---|
| `operating_cash_flow` | Cash from operating activities | Years, TTM | Yes | Yes |
| `depreciation_amortization` | Depreciation and amortisation, as added back in the cash-flow statement | Years, TTM | Yes | Yes |
| `capital_expenditure` | Cash paid for property, plant and equipment. See choice 5 | Years, TTM | Yes | Yes |
| `intangible_purchases` | Cash paid for intangible assets and capitalised software, where a company shows it apart | Years, TTM | No | No |
| `dividends_paid` | Cash dividends paid to the parent company's shareholders | TTM | Yes | Yes |
| `share_repurchases` | Cash paid to buy back shares | TTM | As one net line | No. The 28 have `net_share_sales` |
| `share_issuance` | Cash received for new shares | TTM | In a fallback | No |

### Balance sheet

| Input | Its one meaning | Needed as | Legacy | In the 28 |
|---|---|---|---|---|
| `total_assets` | Total assets | Years, latest | Yes | Yes |
| `current_assets` | Assets due within a year | Years | Yes | Yes |
| `cash` | Cash and cash equivalents. Restricted cash not counted | Years, latest | Yes | Yes |
| `short_term_investments` | Marketable securities and deposits shown as current. See choice 2 | Years, latest | Yes | Yes |
| `current_liabilities` | Liabilities due within a year | Years | Yes | Yes |
| `short_term_debt` | Borrowings due within a year, the current part of long-term debt included | Years, latest | Yes | Yes |
| `long_term_debt` | Borrowings due after a year | Years, latest | Yes | Yes |
| `lease_liabilities` | Lease obligations on the balance sheet, current and later. See choice 1 | Years, latest | No | Yes, as `lease_obligations` |
| `total_liabilities` | Total liabilities | Latest | In a fallback | Yes |
| `equity` | Equity that belongs to the parent company's shareholders | Years | Yes | Yes |
| `minority_interest` | Equity that belongs to minority shareholders of subsidiaries | Years, latest | In a fallback | Yes |
| `preferred_stock` | Preferred shares, where a company has them | Years, latest | In a fallback | No |
| `shares_outstanding` | Shares outstanding on the balance-sheet date, all classes together. See choice 6 | Years, latest | Yes | Yes |

### Worked out, not stored as an input

The legacy read these from the vendor. A metric can work each out from the inputs above, so I propose they are no inputs.

| Was | Now |
|---|---|
| `cash_and_short_term_investments` | `cash` plus `short_term_investments` |
| `total_debt_stated` | `short_term_debt` plus `long_term_debt`, unless the census shows many companies state a total only |
| `noncurrent_liabilities` | Not needed. The legacy used it as an upper limit for debt when the vendor gave no debt |
| `net_share_sales` | `share_issuance` less `share_repurchases` |
| The vendor's EBITDA | `operating_income` plus `depreciation_amortization` |

### Candidates: measured in the census, not proposed yet

No legacy metric reads these. Each would let a metric ask a better question. The census counts how often the filings give them, and the proposal at the end of part 2 says which are worth taking.

| Candidate | What it would allow |
|---|---|
| Goodwill, and other intangible assets | The return on tangible capital, which does not reward a company for having bought its growth |
| Stock-based compensation | Free cash flow after the cost of paying staff in shares |
| Long-term marketable securities | Net debt for a company that keeps its cash in securities due after a year |
| Inventory, receivables, payables | Working capital for a company whose balance sheet shows no current totals |
| The share count on the report's cover page | A count that is weeks old, not months, for the market value |
| The average diluted share count of the period | Figures per share |

## The choices that are yours

Each changes what a metric says. For each I give what the legacy did, the options, and what I would choose. The census measures what the filings support before you decide.

| # | Choice | The legacy | Options | I would choose |
|---|---|---|---|---|
| 1 | **Does debt count leases?** | Whatever the vendor had folded into its total | Borrowings only. Or with finance leases. Or with every lease on the balance sheet | Keep borrowings and leases as separate inputs, and decide per metric. Leases came onto the balance sheet in 2019 under both sets of rules, so a ten-year series that counts them jumps in that year. And the two sets of rules treat the cost differently: under international standards rent no longer lowers operating income, under US rules it still does for most leases |
| 2 | **Does cash count short-term investments?** | Yes for enterprise value, no for invested capital | Cash alone. Or with short-term investments. Or also with marketable securities due after a year | One meaning in every metric: cash plus short-term investments. Whether long-term securities belong is measured first |
| 3 | **Which operating income?** | The vendor's line, else three different fallbacks | The line the company prints. Or one worked out the same way for every company: pretax income plus interest expense less interest income | The printed line first. The worked-out one where a company prints none, marked as such. International standards define no such line until 2027, so companies under them choose their own |
| 4 | **Which net income?** | The vendor's, without saying which | The group's. Or the parent shareholders' part | Both as inputs. Cash conversion compares cash flow of the whole group with the group's profit. Loss years and anything per share read the parent's part |
| 5 | **What is capital expenditure?** | The vendor's line | Property, plant and equipment only. Or with intangible assets and capitalised software | Both as inputs, and the metric adds them. A software company's spending on its product is as real as a factory |
| 6 | **Which share count?** | Chosen among three of the vendor's series | The balance sheet's. Or the cover page's, which is newer | The balance sheet's for the history of the count, the cover page's for the market value. Classes of share are added up; where one class is a fraction of another, a decision row says so |
| 7 | **Which statement of a year, when a later report restates it?** | The vendor's latest | As first reported. Or as the latest report states it | Measured first: how often it happens and by how much. Both stay stored as facts whatever is chosen |
| 8 | **How many years?** | Thirteen balance sheets for the growth of owner earnings | Ten reports, as ADR 0040 decided, which give eleven balance sheets | Stay with ten until a metric is designed that needs more |

### What the author decided

Taken one choice at a time, from 2026-12-07. A choice not listed here is still open.

| # | Decided | On |
|---|---|---|
| 1 | Debt and leases are three separate figures, and each metric says which it counts. **Debt** is the lines a company prints as debt, finance leases included where the company folds them in (132 of 487 US companies do). **Lease liabilities charged as depreciation and interest**: finance leases under US rules, every lease under international standards. **Operating lease liabilities**: US rules only, where the whole rent stays an operating cost. Which of them a metric counts is decided when the metrics are designed | 2026-12-07 |
| 2 | Cash and investments are three separate figures, and each metric says which it counts. **Cash** and cash equivalents. **Short-term investments**: securities and deposits due within a year. **Long-term marketable securities**: read only from tags that say marketable or debt securities, never from a general line of long-term investments, which holds stakes in other companies. Which of them a metric counts is decided when the metrics are designed | 2026-12-07 |
| 3 | Operating income and EBIT are two separate figures, never blended under one name, and each metric says which it reads. **Operating income** is only ever the line a company prints; one company in six prints none. **EBIT** is worked out as pretax income plus interest expense less interest income, wherever those are stated. Where a report has both, they are more than 10% apart in a quarter of the reports, because EBIT takes in what a company books below its operating line: gains on investments, its share of associates' profits, currency effects. This replaces the draft's proposal of the printed line with the worked-out one as its fallback. The rule for EBIT has two weak spots to handle when it is built: a report that states no interest income, and a company with a financing arm | 2026-12-07 |
| 4 | The group's net income and the parent shareholders' part are two separate figures, and each metric says which it reads. Where a report states both, they are more than 5% apart in 605 US reports of 138 companies and in 148 international reports of 38 companies. A company that states one figure has no minority shareholders, and the same number then counts as both. Cash conversion is expected to read the group's figure, because the cash-flow statement covers the whole group, and loss years the parent's part; that is settled when the metrics are designed. Net income for common shareholders, after dividends on preferred shares, is not a figure for now: it belongs with a per-share metric | 2026-12-07 |
| 5 | Capital expenditure and purchases of intangibles are two separate figures, and each metric says which it counts. **Capital expenditure** is cash paid for property, plant and equipment; where a company prints one line for it together with intangibles (93 of 487 US companies, 13 of 79 international), the figure holds that line. **Purchases of intangibles** is cash paid for intangible assets where a company prints it apart: capitalised software and development, licences such as spectrum, bought product rights. Both are cash paid, before any proceeds from selling old assets, and never the purchase of a business. Free cash flow is expected to subtract both, because capitalised spending is in neither operating cash flow nor capital expenditure; that is settled when the metrics are designed | 2026-12-07 |
| 6 | The share count is three separate figures, stored as filed, and each metric says which it reads. **The balance sheet's count** on the year end (one count in 61% of the reports, by class only in 21%, none in 18%). **The cover page's count**, a few weeks after the year end (86%, 13%, 0.3%). **The average diluted count** of the period, from the income statement (stated in 94%). The market value is expected to read the cover page's count and the dilution gate the average diluted count, in place of the draft's balance-sheet count; that is settled when the metrics are designed. Two things are still to be designed before the dilution gate works: share splits (about 60 of 494 companies split in the ten years; the factor can be read from a later report's restated count) and classes of share with unequal rights, which need a row that states the ratio | 2026-12-07 |
| 7 | **The newer report wins** (the author's decision, in place of the proposal to keep every report's statement as a normalised figure). When a later report states a period's figure again, the normalised figure of that period is the later report's; an amended report counts as a later report. There is one normalised figure per period. The earlier statement stays a reported fact, with the document that states it (ADR 0041), so it is not lost, but no metric reads it. The rule is applied figure by figure: a figure the later report does not state again keeps its earlier statement, so the figures of one period can rest on different reports. The load reports every change of more than 5%, because a report restates only two years back and a history therefore keeps a step where a business was sold | 2026-12-07 |
| 8 | Ten fiscal years is the window for every metric, as ADR 0040 decided; the screen only narrows the universe, and anything longer belongs to the author's own analysis before a purchase. No older reports are downloaded. The load still stores every period the saved reports state, the comparative years of the oldest report included: it costs nothing and supplies the one earlier balance sheet that ten years of return on capital need. Only one legacy metric read more than ten years, the growth of owner earnings (10 to 13); it is designed to fit ten when the metrics are built | 2026-12-07 |
| 9 | Gross profit, a point the measurements added to the eight choices. Cost of revenue and gross profit are stored only where a company prints them: parts printed apart are added up, and gross profit is worked out as revenue less cost of revenue where only the cost is printed. Nothing is constructed for a company that prints no cost of sales (Visa, Mastercard, Union Pacific, the utilities); the figure is absent and the load says so. In the newest reports 242 of 566 companies print gross profit, 161 give it through the cost line and 163 give neither, of which about a quarter print the cost split up and get it once the parts are added. What the screen does with a company that has no gross margin is decided when the screen is designed; a gate that fails on a missing value would keep such companies out for good. A cost line that leaves out depreciation is stored as printed, and its mapping row records which kind of line it is | 2026-12-07 |
| 10 | The list of figures: 43 in place of the 28 of ADR 0029. **As in the draft (17):** revenue, interest expense, interest income, pretax income, income tax, operating cash flow, depreciation and amortisation, dividends paid, share repurchases, share issuance, total assets, current assets, current liabilities, total liabilities, the parent shareholders' equity, minority interest, preferred stock. **From choices 1 to 9 (18):** short-term debt, long-term debt, the two lease figures, cash, short-term investments, long-term marketable securities, operating income, EBIT, the two net incomes, capital expenditure, purchases of intangibles, the three share counts, cost of revenue, gross profit. **Read by the rules only (3):** total liabilities and equity, the group's total equity, the line between liabilities and equity. **New from the measurements (2):** net interest expense (548 US and 21 international reports print interest only net) and total debt (100 US and 36 international reports print debt as one total; elsewhere it is worked out as short-term plus long-term debt). **Candidates taken (3):** stock-based compensation, goodwill, other intangible assets. **Candidates left until a metric asks:** inventory, receivables, payables. **Worked out in the second pass:** gross profit, EBIT, total liabilities, the parent's equity, total debt, and the second net income where a company states one. Pretax income gets no rule: net income plus tax is wrong for a company with a discontinued business. **Dropped from the 28:** net share sales, cash and short-term investments as a sum, the stated total of debt under its old name, lease obligations, non-current liabilities, the single share count | 2026-12-07 |

## Not from the statements

| Input | State |
|---|---|
| The share price | Not designed yet (ADR 0042). Every measure of question 8 waits for it |
| An exchange rate, where a company reports in one currency and trades in another | With prices |
| The sector | The legacy ranked a company within its sector, from the vendor's label. That source is gone. The SEC states an industry code for every company it knows; whether the ranking stays within a sector is decided with the screen |

## What follows

- The census counts, for each input and each candidate, in how many company-years the filings state it directly, give it as a sum of parts, give it only under the company's own tag, or do not give it.
- The proposal at the end of part 2 turns this draft into the list of normalised figures, with the choices settled by the author.
