# Notes for the design of the metrics

- Status: **working notes, started on 2026-12-07.** This is not a design. It collects what the SEC's filings showed, and what the author decided about the figures, that a metric has to deal with. It is read when the metrics are designed, and added to whenever a later step finds more.
- The figures and the author's decisions on them are in `docs/metric-inputs.md`. The measurements are in `docs/sec-tags.md`. Where a number here is not in one of those, it was measured during the walk-through of 2026-12-07 on the saved yearly reports, with one-off scripts.
- "Newest reports" means the newest yearly report of each company: 566 companies, 487 under US rules and 79 under international standards.

## The frame

| Point | What it means for a metric |
|---|---|
| The screen narrows the universe to a limited number of companies. The author analyses each one further before a purchase, outside this project | A metric has to sort well, not to be exact. A simple measure that holds for every company beats a fine one that fails for many |
| The screen for now is QARP. It may change, and others may follow | A metric reads figures by name and says which it reads. No figure blends two meanings to suit one metric |
| The legacy metrics are a reference, not a template | Each metric is designed again. The legacy's definition is the starting point of the discussion, not its end |
| Ten fiscal years is the window for every metric (ADR 0040) | No metric may require more. The legacy's growth of owner earnings read 10 to 13 years and has to fit ten |

## What every metric has to handle

| Case | What the filings showed | What a metric has to do |
|---|---|---|
| **A figure is absent for a real reason** | A company that prints no cost of sales has no gross profit. One that prints no operating line has no operating income. A balance sheet without a debt line shows a company without debt | Say what an absent figure means for this metric. A gate that fails on every missing value keeps whole kinds of company out for good |
| **EBIT is absent in four years in ten** | EBIT is pretax income plus interest expense less interest income, where all three are there (ADR 0049); where that gives nothing, it is pretax income plus the net interest line of the income statement (ADR 0066). Where one input has only a longer row, most often interest income stated once for the year, EBIT is worked out for that longer period (ADR 0065). Of the 6,749 closed fiscal years of the companies loaded, 3,885 have a yearly EBIT, 934 of them by the second way. Of the 2,864 without, operating income has the year in 2,409; 455 years, in 58 companies, have neither. In 375 of those the company prints interest expense and no interest income, which is never counted as none; in 65 pretax income is absent | Decide what a measure built on EBIT returns where it is absent: operating income in its place, or nothing. A gate that needs EBIT itself keeps four years in ten out |
| **EBIT of a company whose business is earning interest** | The net interest line of a custody bank or a broker is its net interest income, a line of its revenue. EBIT takes it out, by either way: Northern Trust's 2025 is pretax income of 2,340 million less net interest income of 2,411, so minus 72. The second way gives such years to Northern Trust (13), Goldman Sachs (8), Robinhood (3) and Morgan Stanley (1); the first way gives others to Goldman Sachs, Morgan Stanley, Robinhood and LPL Financial. Morgan Stanley's two ways are far apart, 40,848 and 3,583 million for 2023, because the interest income line that is read is narrower than its net line | Do not read EBIT for such a company. The universe keeps custody banks, brokers, exchanges and asset managers (ADR 0039), so a measure built on EBIT has to know them, or to read pretax income for them |
| **EBIT that rests on "net finance costs"** | Under international standards the net line is finance income less finance costs, which can hold currency effects and the unwinding of provisions. 42 years of EBIT rest on it, in 7 companies (Equinor, Ferrovial, Gildan, Nokia, Suncor, Magnum Ice Cream, argenx). Where both ways to EBIT can be formed with this line, they are more than 5% apart in 55 of 245 years; with the net lines of US reports, in 34 of 377 | Nothing yet: whether the line is read as net interest is a question for the mapping file, still to be decided |
| **A figure is left out because its line is negative** | A figure that cannot be negative is left out where a report types it negative (ADR 0053). On the first full run that is 292 amounts in 36 companies, after the sign rows. Most are a net line that can be negative: shares issued net of the tax withheld on employees' awards (ConocoPhillips in 41 reports, Caterpillar in 27, Trimble in 17), and depreciation net of accretion at two asset managers (Ameriprise in 20 reports, KKR in 16). Cheniere's cost of sales is negative for real in three quarters of 2023, after gains on its derivatives | Share issuance, depreciation and cost of sales are absent for those periods, not zero. A measure of buybacks net of issuance, and EBITDA, say what they return then |
| **Depreciation and amortization is too low in some reports of a company** | A report may show the amortization of intangibles as a line of its own beside depreciation and amortization. The load adds the two where the report's own sum does (ADR 0062), which it does in 25 companies. Where a company's yearly report keeps the second line in a note, or under a tag of its own, the year stays too low while the quarters are right: Broadridge has eight fourth quarters that would be negative for that reason, each now joined with the quarter before it (ADR 0064), and Verisk, Hilton and Jacobs have years and quarters that disagree | EBITDA inherits the figure. A company with a `subtracted_negative` or a `restated` finding on it has a series that mixes the two readings, until a row for its own tag settles it |
| **A year's rows can add up to slightly more than the year's amount** | A quarter is the difference of two rounded year-to-date amounts. Where that difference is negative but within their rounding, and the figure cannot be negative, the load stores zero (ADR 0063): 60 rows in 46 companies. CVS's four quarters of buybacks of 2023 add up to 2,013 million, where the yearly report says 2,012 | Never compare the sum of a year's rows with a yearly amount to the last unit |
| **A year can have fewer rows than quarters, with every quarterly report there** | A quarter is the difference of two year-to-date amounts. Where the later amount is the lower one, by more than the rounding, and the figure cannot be negative, the load makes no row for that quarter: it is joined with the quarter before it into one longer row, and reported as `subtracted_negative` (ADR 0064). CF Industries' interest expense of 2022 is 241 and 82 million for two quarters and 21 for the second half. That is 248 years of a company and figure in 126 companies, most often share issuance, depreciation and capital expenditure; 46 of those years are a single row. The reports disagree there for a reason still to be found: two reports that read a line differently, two tags, a net line | Trailing twelve months falls back to the fiscal year where the rows do not land on 12 months. A figure worked out from such a row is worked out for the longer period (ADR 0065): CF Industries' EBIT of 2022 is two quarters and one half-year |
| **Absent is not zero** | A stated zero is common: 354 reports state zero repurchases, 270 zero short-term debt. No dividend line is found in 23% of US reports, no repurchase line in 18% | Treat a stated zero as a fact. Decide per figure whether no line can be read as zero. The likely answer is yes for debt, dividends and repurchases, because the statement's lines add up to its totals, and no for revenue or operating income |
| **A figure was worked out, not stated** | Gross profit, EBIT, total liabilities, the parent's equity and total debt can come from a rule. A figure under a company's tag that carries a wrong sign is turned by an approved mapping row and marked as corrected; without such a row it is absent (34 figure-years in 14 companies, such as Disney's interest expense from 2023). The load also turns a sign that a report's own arithmetic shows to be reversed, and marks it the same way: income tax, pretax income and net income (ADR 0059), and net interest expense (ADR 0061). Total liabilities is worked out for a third of US reports | The stored figure says how it was found. Where a metric falls back from one figure to another, its output shows which one a company got |
| **The reporting currency changes** | 7 of 585 companies changed it in the ten years: Diageo, CRH, Rentokil, argenx, Genmab and Nebius to US dollars, Fresenius Medical Care to euros. Nothing is converted, so their history is in two currencies. A change restates the two years before it in the new currency: Diageo's report of 2023 states its year to June 2023 at 23,515 million pounds, its report of 2024 at 28,270 million dollars. With the newer report winning, a history switches currency two years before the change, and a figure the newer report does not state again keeps the old currency | A ratio within one year is safe. A measure across years (growth, a spread, a median of amounts) must check that the years share a currency, and otherwise convert or stop at the change. Exchange rates come with prices |
| **Two currencies in one report** | 20 reports of 6 companies state their figures again in US dollars | Nothing: the load reads only the report's own currency |
| **A later report changed an earlier year** | The newer report wins (the author's decision). Revenue changed by more than 5% in 4.7% of the periods stated twice, operating income in 6.8% | Know that a history can have a step. A report restates only two years back, so after a business is sold the older years still include it. IBM's revenue of 2020 was 73,620 million as first reported and 55,179 million a year later. The load reports every change above 5% |
| **The figures of one period rest on different reports** | A later report restates the main statements, not every note | Nothing in most cases. A ratio of two figures of one year may mix a restated and an unrestated figure |
| **A figure's rows span other periods than its neighbours'** | Some figures are stated in the yearly report but not in every quarterly one. Of 85 quarterly reports, interest income is missing from 20 (7 companies), stock-based compensation from 11 (4), share repurchases from 9 (3). Such a figure gets one longer row where revenue has four of 3 months | Never assume that two figures of one company have rows for the same periods. Trailing twelve months is formed figure by figure. An absent line in a quarterly report may also mean zero for the period, which the load has to decide figure by figure |
| **A year is not 12 months** | 135 yearly reports cover a 53-week year. 13 cover a shorter period, down to 98 days: a change of year end, or a first report | Read a 53-week year as a year. Skip a short period in a ten-year series, and do not let it break the chain of years |
| **Shares were split** | About 60 of 494 companies split their shares in the ten years, most often 2, 3, 4, 5 or 10 for 1. Counts are stored as filed. A later report restates the earlier count, which gives the factor | Put a history of share counts on one basis before measuring its growth |
| **Classes of share with unequal rights** | Counts come by class in 13% to 21% of reports. Classes add up where rights are equal (Alphabet), not where they are not (Berkshire Hathaway: one A share is 1,500 B shares) | Read a total that respects the ratio. How many such companies there are is not counted yet |
| **A count is a thousand times off** | In about 10 companies one report states a share count a thousand or a million times off from another's for the same period | Nothing if the load's scale check catches it. A growth of the share count is the measure most exposed |
| **Negative equity** | Equity is negative in 285 reports, minority interest in 111. Both are real | A return on equity or on capital is meaningless on a negative base. Say what the metric returns then |
| **Fewer than ten years** | 84 of 566 companies have fewer than ten fiscal years: young listings, spin-offs, earlier reports under a former SEC number, foreign companies that began tagging late | Say how many years a measure needs at least, and what a shorter history gets |

## Figure by figure: what was left to the metric

Each decision kept figures apart and left the choice among them to the metric. The leaning is what was said when the figure was decided; it is not agreed.

| Figures | What a metric has to decide | Leaning | To watch |
|---|---|---|---|
| **Debt; lease liabilities charged as depreciation and interest; operating lease liabilities** | Which of the three count as debt, in net debt, enterprise value and invested capital | Count the first two. Leave out operating leases, which exist under US rules only: their rent is still an operating cost, so the capital then matches how operating income was charged | Leases came onto the balance sheet in 2019, so a history that counts them steps up there. 132 of 487 US companies print debt and finance leases as one line. Leases are at least a quarter of borrowings for 87 of 426 US companies and larger than borrowings for 24 |
| **Cash; short-term investments; long-term marketable securities** | Which count as cash | All three, with the same meaning in every metric. The legacy used two meanings | Apple has net debt of 43,806 million on cash alone and net cash of 56,824 million on all three. For 43 US companies the cash figure found includes restricted cash. International standards have no clean tag for short-term investments. Client money at brokers and exchanges may sit in cash; not measured |
| **Operating income; EBIT** | Which one a measure of operations reads | The printed operating income; EBIT where a company prints none, shown as such | One company in six prints no operating line. Where both exist they are more than 10% apart in a quarter of the reports, because EBIT takes in gains on investments and associates' profits. EBIT is absent where a company prints interest expense and no interest income and no net line (ADR 0066), and it is not a measure of operations for a company with a financing arm or one whose business is earning interest. International standards define an operating line from years that begin in 2027 |
| **Net income of the group; the parent shareholders' part** | Which one a measure reads | The group's against operating cash flow, which covers the whole group. The parent's part for loss years and anything per share | More than 5% apart in 605 US reports of 138 companies and 148 international reports of 38. One is a profit and the other a loss in 18 reports |
| **Capital expenditure; purchases of intangibles** | Whether a measure subtracts the second | Free cash flow subtracts both: capitalised spending is in neither operating cash flow nor capital expenditure. For owner earnings, decide with its maintenance spending | The intangible line mixes routine spending (capitalised software and development) with lumpy purchases (spectrum, drug rights). 93 of 487 US companies and 13 of 79 international ones print one combined line, which is then in capital expenditure |
| **Three share counts: balance sheet, cover page, average diluted** | Which count a measure reads | The cover page's for the market value: newest, and stated in 99.7% of reports. The average diluted count for dilution: stated in 94%, and restated for two years back | Splits and classes, above |
| **Cost of revenue; gross profit** | What happens to a company without them | **Decided for gates 3 and 4 (ADR 0083):** where the agent has answered that a company prints no gross profit, for every period a gate reads, the gate reads its operating margin against the same limits, 35% and a spread of 7 points; a company that prints its costs one by one has a gross margin of the lines wholly a cost of what it sells (ADR 0078). The ranking's gross profit to assets is still open for such a company | 163 of 566 newest reports give neither; adding up parts printed apart recovers about a quarter. Over ten years 354 companies have gross profit in every report, 98 in some, 114 in none. 27 companies print a cost line that leaves out depreciation |
| **Interest expense; net interest expense; interest income** | What interest cover reads when only a net figure exists, and what it returns for a company without debt | Not discussed yet | Of 4,978 US reports 894 state no interest expense: 548 state a net figure, 182 only the interest paid in cash, 164 nothing. Net interest expense is stored only where the income statement prints the line (ADR 0060): in a note the tag is often the company's interest income. So 62 of the 250 companies that had a net figure have none, and 26 have it for fewer periods; FedEx's yearly reports keep the line in a note, so nine of its years have three quarters and no fourth. Interest expense is stored for the same period for 1,028 of the 1,257 rows that went, and interest income as well for 468. A measure works the net figure out from the two where both are stored, and says what it returns where they are not. A net-interest line that a report types with the reverse sign is turned where the report's own sum shows it (ADR 0061); one such figure is known to stay wrong, Burlington's fiscal 2019, stored as −50.8 million |
| **Current assets; current liabilities** | What a working-capital measure does without them | **Decided for owner earnings (ADR 0085):** gates 12 and 14 read working capital added, the change the cash-flow statement prints, and no gate reads current assets or current liabilities. How a metric averages the yearly change (the legacy screen subtracted a three-year average with a floor) is still the metric's | 341 US reports of 48 companies print a balance sheet without the split: brokers, home builders, Berkshire Hathaway. Inventory, receivables and payables were left out of the figures until a metric asks for them |
| **Stock-based compensation; goodwill; other intangible assets** | Whether to use them | They were taken so a metric can: free cash flow after pay in shares, and the return on tangible capital | Stock-based compensation is stated in 93% of US reports and 79% of international ones. The legacy dropped its gate only because the vendor had the figure for 15% of companies |

## Periods and trailing twelve months

The author decided the convention on 2026-12-07 (`docs/sec-tags.md`, proposal 3): the statement tables hold in-period figures for every source, made by the load.

| Point | What a metric has to know |
|---|---|
| A flow figure's rows | Never overlap, and together cover the time line. A year known only from its yearly report is one row of 12 months; with quarterly reports four rows of 3; with half-yearly reports two of 6 |
| Trailing twelve months | Add the newest rows until their months make 12. One function does it for every metric |
| When the rows do not land on 12 | A missing report makes a longer row (3, 6 and 3 months), and so does a quarter that would be negative where the figure cannot be (ADR 0064). Trailing twelve months then falls back to the last fiscal year, and the result says so |
| A fiscal year's figure | Read from the view that adds the rows of each fiscal year. Most gates read fiscal years |
| A balance-sheet figure | The newest balance sheet, quarterly or yearly |
| A single row is weaker than a sum | The newer report always wins, so a row is the newest statement of its period or the difference of two years to date. A cash-flow statement states no three months, so a cash-flow row can take up a restatement it cannot see and be off, even negative, while the sum is right. Where the figure cannot be negative, such a row is joined with the one before it (ADR 0064). A restated stretch that a newer report does not split is one longer row: a first half of 6 months in place of two quarters. No QARP metric reads a single row; one that ever does has to know this |
| Two bases in one sum | In the year a business is sold, the rows of the running year can be without it while the last quarter of the year before is still with it. The report of changes above 5% shows it; a measure can then fall back to the fiscal year |
| Twelve months from the years to date | Found in the proof of concept on 2026-12-23 (ADR 0095). Where the rows do not land on 12, the fiscal year plus this year to date less the same stretch of the year before gives the twelve months before the fall-back to the fiscal year does: every report prints those three stretches. It formed 25 amounts at 18 of the 407 US companies that the rows could not. After a business is sold the two years to date are on the new basis and the fiscal year on the old one, as at Honeywell in 2026: the sum is the best there is until the next yearly report, and it mixes two bases |
| A quarter that would be negative says nothing about the year | West Pharmaceutical's interest of 2025 is 0.5 million for the year and 0.7 for nine months, net of what it capitalised; Neurocrine's capital expenditure 34.0 and 36.4. The year and the twelve months are right as printed. In the proof of concept it is a doubt the agent settles after reading both reports (ADR 0099) |
| A gate's two margins | In the proof of concept the gross-margin gates read the operating margin where a company prints no gross profit, for every period of a gate once one of its years is so (ADR 0083, ADR 0100). The gate of the newest period and the gate of ten years can then read two different margins at one company. A metric has to say which it read |
| The average diluted share count | Is not a flow: it cannot be added or subtracted across periods. It is kept for the period a report states it for |
| Companies without interim reports | Foreign companies at the SEC file no quarterly report in this form, and Europe has no tagged interim data. Their trailing twelve months is the fiscal year |
| Quarterly reports | Not downloaded yet. Until they are, every measure reads the fiscal year |

The arithmetic was tested on 85 quarterly reports of 29 companies: the sum over twelve months could be built in every case where the figure was found.

## Two sets of rules

79 of the 566 companies report under international standards. A metric compares them with companies under US rules, so the differences matter.

| Difference | Effect |
|---|---|
| Leases | Under international standards every lease is charged as depreciation and interest. Under US rules that holds for finance leases only; the rent of an operating lease stays an operating cost. Operating income and EBITDA of two like companies differ for that reason alone |
| The operating line | International standards define none before 2027, so each company draws its own |
| Development costs | International standards make a company capitalise them when conditions are met; US rules mostly charge them as a cost. Purchases of intangibles are stated apart by 34 of 79 international companies and by 66 of 487 US ones, which fits that |
| Depreciation with impairment | Some international companies tag depreciation, amortisation and impairment as one line (85 reports in the draft mapping) |
| Where interest paid is shown | International standards let a company show it under operating or under financing activities, which changes operating cash flow. Both tags occur in the filings; how many companies use each is not measured |

## What the legacy screen reads

For reference when each metric is designed again. Operating income is in 8 of the 14 gates and 5 of the 7 ranking measures.

| Legacy metric | Gate or ranking | Reads | Fiscal years |
|---|---|---|---|
| ROIC years above 12%; ROIC minimum | Gates | Operating income after tax, over invested capital | 10, plus one earlier balance sheet |
| ROIC median | Ranking | The same | 7 |
| Gross margin | Gate | Gross profit over revenue | Trailing twelve months |
| Gross margin spread | Gate | The same, per year | 10 |
| Operating margin minimum | Gate | Operating income over revenue | 7 |
| Operating margin spread | Ranking | The same | 10 |
| Cash conversion; its median | Gates | Operating cash flow over net income | Trailing twelve months; up to 10 |
| Net debt to EBITDA | Gate | Debt less cash, over operating income plus depreciation and amortisation | Trailing twelve months |
| Interest coverage | Gate, one of two arms | Operating income over interest expense | Trailing twelve months |
| Loss years | Gate | Net income | 10 |
| Share count growth | Gate | Shares outstanding | 5, plus one earlier year |
| Reasonable price | Gate, any of three arms | Owner earnings, operating income, or free cash flow, each over enterprise value | 5 for owner earnings; trailing twelve months for the others |
| Incremental ROIC | Gate and ranking | Change in operating income after tax over change in invested capital | 5, plus one earlier year |
| Growth of owner earnings | Gate | Operating income after tax, plus depreciation and amortisation, less maintenance spending | 10 to 13 |
| Gross profit to assets | Ranking | Gross profit over average total assets | Trailing twelve months |
| Enterprise value to EBIT | Ranking | Operating income | Trailing twelve months |
| Shareholder yield | Ranking | Dividends and net buybacks over the market value | Trailing twelve months |

Three things to know about the legacy screen:

- **A missing value failed a gate.** With the vendor's data few values were missing. With filings, absence is often a fact about the company.
- **EBITDA is used once**, in net debt to EBITDA, as a lender's measure of how much debt a business can carry. It is not used as a measure of earnings.
- **The ranking was within a sector**, from the vendor's label. That source is gone.

## Not from the statements

| Input | State |
|---|---|
| The share price | Not designed (ADR 0042). Every measure on enterprise value or market value waits for it |
| Exchange rates | With prices. Needed where a company reports in one currency and trades in another, and where its reporting currency changed |
| The sector | The SEC states an industry code for every company it knows. Whether the ranking stays within a sector is decided with the screen |
| A depositary receipt's ratio to the ordinary share | Needed for the market value of a company whose only line is a receipt. With prices |

## Not measured yet

- How many companies have classes of share with unequal rights.
- Whether client money sits in the cash figure of brokers, exchanges and payment processors.
- How many international companies show interest paid under financing activities.
- The SEC's figures against the European store's, for the 79 European companies in both (the author's worry of 2026-12-07; it has its own plan in part 2).
- The 391 yearly reports without tagged statements, which shorten some companies' histories until an agent has read them.
