# ADR 0048: A company's statements are normalised to 43 figures, each with one meaning, and a figure read two ways is kept as two

- Status: Accepted. Nothing of it is built yet: the figures replace the 28 in the code and the schema with part 3 of step 5 (ADR 0045, ADR 0052).
- Date: 2026-12-07
- Supersedes: the list of 28 figures of ADR 0029. ADR 0040 stands: ten fiscal years.
- Goes with: ADR 0049 (how tags become these figures), ADR 0050 (their periods), ADR 0051 (the facts kept), ADR 0052 (their tables), ADR 0053 (what the load reports). The list with every figure's meaning is `docs/metric-inputs.md`; the measurements are in `docs/sec-tags.md`; what a metric has to deal with is collected in `docs/metric-design-notes.md`.

## Decision

The 28 figures were chosen from what EODHD's payload offered. On 2026-12-07 the author turned that round, before the analysis of the SEC's filings began:

> "Big picture, in principa, we are trying to identify companies that are quality companies at a reasonable price. For that we use QARP screening at the moment. This screening could change in the future. [...] When normalising financial facts / statements, we should keep in our mind also how they are going to be consumed by metrics."

So the figures were designed from both ends: from what a QARP screen reads, and from what the filings state. The author then decided them one choice at a time the same day.

| # | Decision |
|---|---|
| 1 | A company's statements are normalised to **43 figures**, the same for every source. Each has one meaning, written in `docs/metric-inputs.md` |
| 2 | **A figure that can be read two ways is kept as two figures**, and each metric says which it reads. No figure blends two meanings, and no figure falls back to another under the same name |
| 3 | **A figure the company does not print is absent.** Nothing is constructed in its place. What an absent figure means is decided by each metric |
| 4 | **Ten fiscal years** is the window for every metric, as ADR 0040 decided |

### The figures

| Statement | Figures |
|---|---|
| Income statement (12) | `revenue`, `cost_of_revenue`, `gross_profit`, `operating_income`, `ebit`, `interest_expense`, `interest_income`, `net_interest_expense`, `pretax_income`, `income_tax`, `net_income`, `net_income_to_parent` |
| Cash-flow statement (8) | `operating_cash_flow`, `depreciation_amortization`, `capital_expenditure`, `intangible_purchases`, `dividends_paid`, `share_repurchases`, `share_issuance`, `stock_based_compensation` |
| Balance sheet (20) | `total_assets`, `current_assets`, `cash`, `short_term_investments`, `long_term_marketable_securities`, `goodwill`, `other_intangible_assets`, `current_liabilities`, `short_term_debt`, `long_term_debt`, `total_debt`, `finance_lease_liabilities`, `operating_lease_liabilities`, `total_liabilities`, `equity`, `minority_interest`, `preferred_stock`, `total_equity`, `liabilities_and_equity`, `temporary_equity` |
| Share counts (3) | `shares_outstanding`, `shares_outstanding_cover`, `diluted_shares_average` |

Three of the balance-sheet figures are read only by the rules of ADR 0049: `total_equity`, `liabilities_and_equity` and `temporary_equity` (the line some US companies print between liabilities and equity). They are figures so that every rule reads figures, never tags.

### The figures kept apart

| Choice | The figures | What the author said |
|---|---|---|
| 1. Debt and leases | `short_term_debt` and `long_term_debt` (finance leases included where a company folds them in), `total_debt` where a company prints one total, `finance_lease_liabilities` (leases charged as depreciation and interest: finance leases under US rules, every lease under international standards), `operating_lease_liabilities` (US rules only) | "option 3" |
| 2. Cash | `cash`, `short_term_investments`, `long_term_marketable_securities` (only from tags that say marketable or debt securities, never a general line of long-term investments) | "option 3" |
| 3. Operating income | `operating_income`, only ever the line a company prints; `ebit`, worked out as pretax income plus interest expense less interest income | "agree with option 4", after asking where the screen reads operating income and whether Warren Buffett would look at it |
| 4. Net income | `net_income` of the whole group; `net_income_to_parent`, the parent shareholders' part | "Option 3" |
| 5. Capital expenditure | `capital_expenditure`, cash paid for property, plant and equipment (the combined line where a company prints one); `intangible_purchases`, where a company prints it apart | "Agree with option 3", after asking whether capitalised software is cash or "just showing a paper loss" |
| 6. Share counts | `shares_outstanding` on the balance-sheet date, `shares_outstanding_cover` on the cover page's date, `diluted_shares_average` of the period; all stored as filed | "option 3" |

### Gross profit

`cost_of_revenue` and `gross_profit` are stored only where a company prints them: parts printed apart are added up (ADR 0051), and `gross_profit` is worked out as revenue less cost of revenue where only the cost is printed (ADR 0049). A company that prints no cost of sales, such as Visa, Mastercard, Union Pacific or a utility, has neither. A cost line that leaves out depreciation is stored as printed; its mapping row says which kind of line it is.

### What was left out and what was dropped

| | Figures | Why |
|---|---|---|
| Not taken | Inventory, receivables, payables | No metric in sight reads them. Adding one later is a mapping row and a new run of the load: the files are saved and every whole-company fact is kept (ADR 0041) |
| Not taken | Net income for common shareholders, after preferred dividends | It belongs with a per-share metric, if one is designed |
| Dropped from the 28 | `net_share_sales`, `cash_and_short_term_investments`, `total_debt_stated`, `lease_obligations`, `noncurrent_liabilities`, the single `shares_outstanding` of ADR 0029 | Each blended two meanings, or is a sum a metric can make from the figures above |

## Why

- **The screen will change, and the figures with it** (the author's points 2 and 7). A figure with one meaning can be read by any future metric; a figure shaped for one metric's fallback cannot.
- **The two readings differ by more than the screen's margins.** Where a report has both, the printed operating income and EBIT are more than 10% apart in a quarter of the reports. Apple's net debt is 43,806 million dollars on cash alone and a net cash of 56,824 million counting all its securities. Blending either pair would move companies across a gate without anyone seeing why.
- **The legacy blended them silently.** It took the vendor's net income without knowing whose, counted short-term investments as cash in one metric and not in another, and took debt as the larger of two readings because leases were sometimes inside one.
- **A constructed figure is a vendor's guess.** Two vendors show two gross margins for Visa because each decides for itself which expenses are a cost of sales. The filings say what the company prints, and the screen decides what to do where it prints nothing.
- **Ten years is enough to narrow the universe.** The author: "Remember we are only trying to narrow down the investable universe to a limited number. Before any purchase I will do more bespoke analysis which is not the scope of this project." Only one legacy metric read more than ten years, the growth of owner earnings (10 to 13); it is designed to fit ten.

## Evidence

Measured on 2026-12-07 on the 5,638 original yearly reports with tagged statements, and on each company's newest report (566 companies: 487 under US rules, 79 under international standards). Details in `docs/sec-tags.md`.

| Figure | What the filings show |
|---|---|
| Debt and leases | A lease liability is stated by 474 of 487 US companies and 68 of 79 international ones. Leases are at least a quarter of borrowings for 87 of 426 US companies and larger for 24. 132 US companies print debt and finance leases as one line. 100 US and 36 international reports print debt only as one total |
| Cash | Short-term investments are at least a quarter of cash for 90 US companies and larger for 42. Long-term marketable securities are larger than cash for 10. Microsoft's 36,348 million of long-term investments are mostly stakes in other companies, not securities |
| Operating income and EBIT | 130 US companies print no operating line (871 reports), among them Exxon, IBM and General Electric. Where both exist (3,338 US reports, 529 international), EBIT is within 5% in 60% to 61% and more than 10% away in 25% to 28%. Alphabet 129,039 against 155,225 million |
| Net income | Both stated and more than 5% apart in 605 US reports of 138 companies and 148 international reports of 38 companies. Marathon Petroleum: 5,878 million for the group, 4,047 for the parent's shareholders |
| Capital expenditure | 93 of 487 US companies and 13 of 79 international ones print one line with intangibles. Purchases of intangibles are printed apart by 66 US and 34 international companies, and are larger than capital expenditure for 18 and 6. ADP: 196.6 million of capital expenditure, 468.5 million of additions to intangibles |
| Share counts | The balance sheet states one count in 61% of the reports, the cover page in 86%, the average diluted count in 94%. Counts by class only: 21% and 13% |
| Gross profit | In the newest reports 242 of 566 companies print it, 161 give it through the cost line, 163 give neither; about a quarter of those print the cost split up and get it once the parts are added. Over ten years 354 companies have it in every report and 114 in none |
| Net interest | 548 US and 21 international reports print interest only net of interest income |
| Years | 482 of 566 companies have at least ten fiscal years in the saved reports, 446 at least eleven |

## Consequences

- **The code's list of figures changes from 28 to 43** in part 3, with the checks' lists (ADR 0053) and the schema (ADR 0052). A test keeps holding the code's list and the schema's together.
- **Every metric names the figures it reads,** and says what an absent figure means for it. `docs/metric-design-notes.md` records what was leaned towards for each choice; none of it is decided.
- **The screen has to handle companies without a gross margin.** A gate that fails on a missing value would keep Visa, Mastercard and Union Pacific out for good.
- **Share counts need splits and classes handled** before the dilution gate works: about 60 of 494 companies split their shares in the ten years, and some classes carry unequal rights.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep the 28 | Chosen from a vendor's payload. They blended meanings, and lacked figures the screen reads: interest income, the parent's net income, share repurchases |
| One figure per concept, with fallbacks, as the legacy did | Two meanings under one name; a metric cannot tell which a company got |
| My draft for operating income: the printed line, else EBIT, under one name | Proposed first. Measured after: the two are more than 10% apart in a quarter of the reports. The author chose two figures |
| My draft for the share count: the balance sheet's count only | Missing in one report in six; the cover page's and the average diluted count are stated far more often |
| Construct a gross profit for every company | A vendor's guess, different from the next vendor's |
| More than ten years | Not needed to narrow the universe; it would mean downloading about 1,500 older filings |

## Not decided here

- **Which figure each metric reads** among those kept apart. With the design of the metrics.
- **EBIT's two weak spots:** a report that states no interest income, and a company with a financing arm, whose interest sits inside its operations. With the rule's code (ADR 0049).
- **Share splits and classes of share with unequal rights.** With the dilution metric.
- **Inventory, receivables and payables,** until a metric asks for them.
