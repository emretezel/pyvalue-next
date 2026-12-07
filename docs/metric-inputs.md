# What the QARP screen reads

- Status: **Draft of 2026-12-07, for the author to correct.** Nothing here is decided. It is phase A of the analysis of the SEC's filings (part 2 of step 5, ADR 0045): the list the tags are measured against. What is agreed becomes a decision record in part 3 and replaces the list of 28 figures of ADR 0029.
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

## Not from the statements

| Input | State |
|---|---|
| The share price | Not designed yet (ADR 0042). Every measure of question 8 waits for it |
| An exchange rate, where a company reports in one currency and trades in another | With prices |
| The sector | The legacy ranked a company within its sector, from the vendor's label. That source is gone. The SEC states an industry code for every company it knows; whether the ranking stays within a sector is decided with the screen |

## What follows

- The census counts, for each input and each candidate, in how many company-years the filings state it directly, give it as a sum of parts, give it only under the company's own tag, or do not give it.
- The proposal at the end of part 2 turns this draft into the list of normalised figures, with the choices settled by the author.
