# What the QARP screen reads

- Status: **Decided by the author on 2026-12-07,** one choice at a time, after a draft of the same day, and recorded in ADR 0048, which replaces the list of 28 figures of ADR 0029. One figure was added on 2026-12-20 (ADR 0076, choice 11) and one on 2026-12-21 (ADR 0085, choice 13). What a metric has to deal with is collected in `docs/metric-design-notes.md`; how the figures are read from the SEC's filings is in `docs/sec-tags.md`.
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

## The figures

45 figures: the 43 of ADR 0048, which replaced the 28 of ADR 0029, `nonoperating_income` since ADR 0076, and `working_capital_added` since ADR 0085. Each has one meaning, the same for every source. The names are working names; the decision record fixes them.

How to read the tables:

- **Found as**: *stated* is read from a tag, or from the parts of a line a company prints only split up. *Worked out* is a rule of the second pass of the load, which reads only normalised figures of the same period (`docs/sec-tags.md`, proposal 1), each as its row for the period or as the sum of its rows that make the period up (ADR 0065); a figure found so is marked as worked out.
- A flow figure is stored as in-period rows, and a balance-sheet figure on its date (`docs/sec-tags.md`, proposal 3). Every figure carries its currency.
- Where a figure is absent, the company did not state it. What an absent figure means is decided by each metric.

### Income statement

| Figure | Its one meaning | Found as |
|---|---|---|
| `revenue` | Sales to customers, after returns and sales taxes | Stated; in the second trial, the total the income statement takes its costs off, as printed: a lending arm's income and other income a statement adds into that total are in it, an excise tax printed among the costs is not taken off, and a line printed after a deduction of the statement's own is the figure (ADR 0153, the author's choices of 2026-12-31) |
| `cost_of_revenue` | The cost of making or buying what is sold and delivering it: materials and goods, the labor that makes or serves it, and the running costs of the sites where it is made or sold. A cost of sales the company prints, as one line or a total, is read as printed. Where the statement lists such costs one by one with no total, it is the sum of the lines that are wholly such a cost; a line that mixes them with other costs, or that holds the whole company's staff, is left out. Never selling, marketing, general and administrative costs, research, or depreciation and amortisation on a line of its own. Absent only where the business has no such cost, as a bank or an asset manager (choice 9, choice 12) | Stated; in the trial, built by the agent where the costs are printed one by one (ADR 0078), and with a health insurer's benefit expense added to the cost line beside it (ADR 0102) |
| `gross_profit` | Revenue less cost of revenue | Stated; else worked out as revenue less cost of revenue |
| `operating_income` | The operating line the company prints. Never worked out (choice 3) | Stated |
| `ebit` | Earnings before interest and tax | Worked out as pretax income plus interest expense less interest income; where those are not all there, as pretax income plus net interest expense (ADR 0066) |
| `interest_expense` | Interest charged on debt in the period | Stated |
| `interest_income` | Interest earned on cash and investments. Never a wider line that holds dividends, gains or other income (ADR 0056) | Stated |
| `net_interest_expense` | Interest expense less interest income, where a company prints only the net figure. Never the cash paid for interest (ADR 0056). Read only from a line of the income statement: in a note the tag is often another interest line (ADR 0060) | Stated |
| `nonoperating_income` | What a company books between its operating line and its pretax income, as the one net line it prints: interest, gains and losses on investments, currency effects and the like. Positive where it adds to profit, negative where it takes away. Read only where a company prints no interest line at all (ADR 0076) | Stated |
| `pretax_income` | Profit before income tax | Stated. No rule: net income plus tax is wrong for a company with a discontinued business |
| `income_tax` | Income tax charged to the period. Negative for a credit | Stated |
| `net_income` | Profit of the whole group, the minority shareholders' part included (choice 4) | Stated; else the parent's part, where the company has no minority shareholders |
| `net_income_to_parent` | The part of it that belongs to the parent company's shareholders | Stated; else the income left to common shareholders, with the company's own preferred dividends added back (ADR 0056, ADR 0057); else the group's, where the company has no minority shareholders |

### Cash-flow statement

| Figure | Its one meaning | Found as |
|---|---|---|
| `operating_cash_flow` | Cash from operating activities | Stated |
| `depreciation_amortization` | Depreciation and amortisation, as added back in the cash-flow statement. Where a company prints it only so, with accretion or with write-downs, and the mapping row says so (ADR 0056) | Stated; else depreciation plus amortisation of intangibles, or depreciation where the statement shows no amortisation line. Where the report's own sum adds the amortisation of intangibles beside the stated line, the two together (ADR 0062) |
| `capital_expenditure` | Cash paid for property, plant and equipment; the combined line where a company prints it together with intangibles (choice 5) | Stated |
| `intangible_purchases` | Cash paid for intangible assets, where a company prints it apart: capitalised software and development, licences, bought product rights | Stated |
| `dividends_paid` | Cash dividends paid to the parent company's shareholders | Stated |
| `share_repurchases` | Cash paid to buy back shares | Stated |
| `share_issuance` | Cash received for new shares | Stated |
| `stock_based_compensation` | Pay in shares, as added back in the cash-flow statement | Stated |
| `working_capital_added` | The money the business tied up in its operating assets and liabilities in the period, as the cash-flow statement's changes in operating assets and liabilities give it: receivables, inventory, payables, accrued and deferred items. Positive where it tied more up, negative where it released some. Not the buying and selling of consolidated funds' investments, and not restricted cash. Owner earnings subtract it (ADR 0085) | The lines the report's own sum of operating cash flow adds, a company's own tags included, each with the opposite of its sign there (ADR 0086); where the report has no such sum, the total it tags, or the sum of its standard lines |

### Balance sheet

| Figure | Its one meaning | Found as |
|---|---|---|
| `total_assets` | Total assets | Stated |
| `current_assets` | Assets due within a year | Stated |
| `cash` | Cash and cash equivalents (choice 2). With restricted cash only where the balance sheet's own cash line includes it (ADR 0056) | Stated |
| `short_term_investments` | Securities and deposits due within a year | Stated |
| `long_term_marketable_securities` | Marketable and debt securities due after a year. Never a general line of long-term investments | Stated |
| `goodwill` | Goodwill | Stated |
| `other_intangible_assets` | Intangible assets other than goodwill | Stated |
| `current_liabilities` | Liabilities due within a year | Stated |
| `short_term_debt` | Borrowings due within a year, the current part of long-term debt included (choice 1) | Stated |
| `long_term_debt` | Borrowings due after a year. A debt note's long-term debt with its current part is not it (ADR 0056) | Stated |
| `total_debt` | All borrowings, where a company prints one total on its balance sheet (ADR 0056) | Stated; else worked out as short-term plus long-term debt |
| `finance_lease_liabilities` | Lease liabilities charged as depreciation and interest: finance leases under US rules, every lease under international standards | Stated |
| `operating_lease_liabilities` | Operating lease liabilities, under US rules only | Stated |
| `total_liabilities` | Total liabilities | Stated; else worked out from liabilities and equity |
| `equity` | Equity that belongs to the parent company's shareholders | Stated; else worked out as total equity less minority interest |
| `minority_interest` | Equity that belongs to minority shareholders of subsidiaries | Stated |
| `preferred_stock` | Preferred shares, where a company has them | Stated |
| `total_equity` | The group's equity, minority interest included. Read by the rules | Stated; else worked out as equity plus minority interest (ADR 0056) |
| `liabilities_and_equity` | The total of liabilities and equity. Read by the rules | Stated |
| `temporary_equity` | The line some US companies print between liabilities and equity, such as redeemable interests. Read by the rules | Stated |

### Share counts

Kept in a table of their own: they come by class of share, the cover page has its own date, and an average cannot be added across periods (`docs/sec-tags.md`, proposal 4). Stored as filed; splits and classes are handled by the metrics (`docs/metric-design-notes.md`).

| Figure | Its one meaning |
|---|---|
| `shares_outstanding` | Shares outstanding on the balance-sheet date |
| `shares_outstanding_cover` | Shares outstanding on the date the report's cover page gives, a few weeks after the year end |
| `diluted_shares_average` | The average diluted share count of the period, from the income statement |

### Left out

| Figure | Why |
|---|---|
| Inventory, receivables, payables | No metric in sight reads them. Adding a figure later is a row of the mapping file and a new run of the load |
| Net income for common shareholders | Belongs with a per-share metric, if one is designed |
| The 28's `net_share_sales`, `cash_and_short_term_investments`, `total_debt_stated`, `lease_obligations`, `noncurrent_liabilities` and the single share count | Replaced by the figures above, or worked out by a metric from them |

## The choices, as the author decided them

Each choice was put to the author with what the filings show, on 2026-12-07.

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
| 11 | A 44th figure, the non-operating line. Apple has printed no interest expense since fiscal 2024, in no page and under no tag, so its debt-service gate could not be worked out. The gate now falls back on the one net line a company prints between its operating line and its pretax income, and passes without a division where the interest it reads is zero or below. The line is a figure of its own, because read as net interest expense it would have given that figure an amount that is not net interest at most companies. It holds more than interest: a one-off gain can hide real interest, and a one-off loss can fail a sound company. Recorded in ADR 0076 | 2026-12-20 |
| 12 | Cost of revenue for a company that prints its costs one by one. Darden prints food and beverage, restaurant labor and restaurant expenses one by one and no cost of sales; the trial's agent read Darden's tag for cost of goods sold, which leaves labor out, and its gross profit came out 146% too high. Every company that sells goods or services has costs of making and delivering them, so such a company now has a cost of revenue: the sum of the lines that are wholly such a cost, labor included. A line that mixes them with other costs is left out. This replaces, for the trial, the sentence of choice 9 that nothing is constructed for a company that prints no cost of sales: the figure is absent only where the business has no such cost, as a bank or an asset manager. The statements load is unchanged. Recorded in ADR 0078 | 2026-12-21 |
| 13 | A 45th figure, working capital added, read from the cash-flow statement. Owner earnings subtract the working capital a business has to add, and the balance sheet could not give it for a company without a split between current and non-current items (asset managers, home builders, Berkshire Hathaway), counted a takeover's receivables as working capital added, and leaned on a short-term debt no gate's list named. The cash-flow statement prints the change itself: 560 of 567 companies tag its lines, 58 a total. Decided by the author on 2026-12-21 (ADR 0085) |
| 14 | The share count of the dilution gate is the average diluted count, in the second trial. Choice 6 expected it. Of the three counts it is the one nearly every report states for the company as a whole: in the 381 yearly reports of 35 companies the average is one number in 370, the cover page's count in 313 and the balance sheet's in 231, and six companies never state the last. It is also the one a later report states again after a split, for two years back, which gives the ratio the earlier years are multiplied by: seven of the 35 companies split their shares in the ten years (ADR 0169). The cover page's count is still the one the market value needs. Decided by the author on 2027-01-01 (ADR 0168) |
| 15 | The dilution gate holds the average diluted count of the newest fiscal year against that of the fifth fiscal year before it, in the second trial: not the newest quarter against the same quarter five years before, and not whichever of the two is newest. A fourth quarter has no count of its own, a company that moved its year end has no quarter five years back, and both years were read blind at all 35 companies. By quarters four of the 35 would pass that fail by fiscal years. Decided by the author (ADR 0170) | 2027-01-01 |

## Not from the statements

| Input | State |
|---|---|
| The share price | Not designed yet (ADR 0042). Every measure of question 8 waits for it |
| An exchange rate, where a company reports in one currency and trades in another | With prices |
| The sector | The legacy ranked a company within its sector, from the vendor's label. That source is gone. The SEC states an industry code for every company it knows; whether the ranking stays within a sector is decided with the screen |

## What follows

- ADR 0048 to ADR 0053 record the figures, the mapping, the periods, the facts kept, the tables and the checks; part 3 builds them.
- What each metric reads among the figures kept apart is decided when the metrics are designed; `docs/metric-design-notes.md` holds what was found for that step.
