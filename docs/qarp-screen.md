# The QARP screen in plain words

- Status: written on 2026-12-17 for the proof of concept of ADR 0068. It says what each gate asks, how it is worked out and which figures it reads. The metrics themselves are not built yet; the limits are those of the legacy screen, kept as a reference. Gate 9 got a last reading and a rule for zero on 2026-12-20 (ADR 0076). Gates 3 and 4 read operating margin for a company that sells nothing at a cost since 2026-12-21 (ADR 0083), and gates 12 and 14 read working capital added from the cash-flow statement since the same day (ADR 0085). Since 2026-12-23 a gate reads the newest fiscal year where the trailing twelve months cannot be formed (ADR 0092), operating profit is worked out without an interest income the company does not print (ADR 0093), and a company whose debt is zero pays no interest (ADR 0094). Since the same day a health insurer's benefit expense counts as a cost of revenue (ADR 0102), and a gross profit made with a small part of a company's costs is asked about before gates 3 and 4 read it (ADR 0103).
- It names no source and no tag. The figures are the names of `docs/metric-inputs.md`, where each has one meaning.
- The ranking of the companies that pass is left out: it comes after the gates.
- `src/pyvalue/poc/screen.py` holds the same gates as a table that code reads, and a test holds the two together.

## What the screen is for

QARP means quality at a reasonable price. A company passes when it has earned high returns for years, with steady margins, profits that arrive as cash and little debt, and when its price is not too high for what it earns. A company has to pass every gate.

## Words used below

| Word | Meaning |
|---|---|
| Fiscal year | The company's own business year, whenever it ends |
| Trailing twelve months | The newest four quarters added up. It moves forward with every quarterly report, so it is newer than the last fiscal year |
| Operating profit | Profit from the business before interest and income tax. The operating line the company prints; where it prints none, pretax income with the interest taken back out: interest expense added, and interest income taken off where the company prints any (ADR 0093) |
| After-tax operating profit | Operating profit less the tax on it: operating profit times (1 less income tax divided by pretax income) |
| Invested capital | The money put into the business by lenders and owners, less the cash lying idle: debt plus equity less cash |
| Net debt | Debt less cash and short-term investments |
| Non-operating line | What a company books between its operating line and its pretax income, as the one net line it prints: interest together with gains and losses on investments, currency effects and the like. Positive where it adds to profit |
| Owner earnings | What the business earns for its owners after keeping itself going: after-tax operating profit, plus depreciation and amortisation, less the spending that only maintains its plant, less the working capital it had to add |
| Working capital added | The money a business tied up in its day-to-day operating assets and liabilities in a period, receivables, inventory and payables among them, as the cash-flow statement's changes in operating assets and liabilities give it. Positive where it tied more up, negative where it released some (ADR 0085) Where the company prints a total of its own, such as "Working capital changes", that line is the figure, and the lines beside it are not added (ADR 0108) |
| Enterprise value | What the whole business costs: the market value of its shares, plus debt, less cash |

## The gates

| # | Gate | It asks | How it is worked out | Passes when | Figures read | Periods |
|---|---|---|---|---|---|---|
| 1 | `return_on_capital_years` | Does the business earn a high return on the capital in it, year after year? | After-tax operating profit divided by the average invested capital, for each year | Above 12% in at least 7 of 10 years | Operating profit, income tax, pretax income, debt, equity, cash | 10 fiscal years |
| 2 | `return_on_capital_worst_year` | Does the return hold up in a bad year? | The lowest of the same ten yearly returns | At least 7% | As gate 1 | 10 fiscal years |
| 3 | `gross_margin` | Can it charge well above what its goods cost? | Gross profit divided by revenue; for a company that sells nothing at a cost, operating profit divided by revenue | At least 35%; for such a company, an operating margin of at least 35% | Revenue, gross profit; for such a company, operating profit in its place | Trailing twelve months |
| 4 | `gross_margin_steadiness` | Is that margin steady? | How far the yearly gross margins spread around their average (standard deviation); for a company that sells nothing at a cost, the yearly operating margins | At most 7 points; for such a company, a spread of the operating margin of at most 7 points | Revenue, gross profit; for such a company, operating profit in its place | 10 fiscal years |
| 5 | `operating_margin_floor` | Does the business stay profitable in its worst year? | Operating profit divided by revenue, the lowest of seven years | At least 5% | Operating profit, revenue | 7 fiscal years |
| 6 | `cash_conversion` | Do the profits arrive as cash? | Operating cash flow divided by net income | At least 0.90 | Operating cash flow, net income | Trailing twelve months |
| 7 | `cash_conversion_ten_years` | Have they done so over a full cycle? | The middle value of the same ratio over ten years, loss years left out | At least 0.90 | Operating cash flow, net income | 10 fiscal years |
| 8 | `leverage` | Is the debt small against what the business earns? | Net debt divided by operating profit plus depreciation and amortisation | At most 2.5 | Debt, cash, operating profit, depreciation and amortisation | Trailing twelve months |
| 9 | `debt_service` | Can it pay its interest with room to spare? | Operating profit divided by interest expense. A company whose gate 8 is at most 1.5 passes without it. Where the interest read is zero or below, the company has no debt service: it passes, and nothing is divided | At least 6 | Operating profit, interest expense; where a company prints no interest line, the non-operating line | Trailing twelve months |
| 10 | `no_loss_year` | Does it avoid losses? | Net income of each year | No year below zero | Net income | 10 fiscal years |
| 11 | `share_count_growth` | Does it keep its share count down? | Yearly growth of the shares outstanding over five years | At most 1% a year | Shares outstanding | 5 years |
| 12 | `reasonable_price` | Is the price reasonable for what the business earns? | Three yields on enterprise value: the middle value of five years' owner earnings, operating profit, and operating cash flow less capital expenditure | One of: 5%, 6.67%, 5% | Operating profit, income tax, pretax income, depreciation and amortisation, capital expenditure, working capital added, operating cash flow, debt, cash; and the price | 8 fiscal years and the trailing twelve months |
| 13 | `return_on_added_capital` | Does the money put back into the business earn well too? | The rise in after-tax operating profit over five years divided by the rise in invested capital | At least 12% | As gate 1 | 6 fiscal years |
| 14 | `owner_earnings_growth` | Do the owner earnings grow? | Yearly growth of owner earnings over ten years, between three-year averages at each end | At least 7% a year | Operating profit, income tax, pretax income, depreciation and amortisation, capital expenditure, working capital added | 10 fiscal years |

## How the figures are read

- **A flow is stored by quarter**, never for the year to date (ADR 0050, ADR 0068). A fiscal year is the sum of its four quarters, and the trailing twelve months the sum of the newest four.
- **Where the newest four quarters cannot be formed, the twelve months are formed from the years to date** (ADR 0095): the newest fiscal year, plus this year to date, less the same stretch of the year before. A quarter cut out of two years to date is lost where a later report states a half year a thousand dollars off, or where a year is stated below its first nine months; the three stretches are each printed. Only where neither way gives twelve months does a gate read the newest fiscal year.
- **Where the trailing twelve months cannot be formed, a gate reads the newest fiscal year** (ADR 0092). A company may print a line once a year and one combined line in its quarterly reports: an airline's changes in working capital, a builder's interest. No four quarters of it exist, and the newest figure there is is the last fiscal year's, at most three quarters old. A gate reads it input by input, and says which inputs it read so: operating profit may be of the twelve months and the interest beside it of the year. The twelve months come first wherever they can be formed.
- **A balance-sheet figure is the state on one day**: a year's last day, or the newest quarter's. A company's first yearly report shows three years of income and two balance sheets, so the oldest year's last day is on no balance sheet. Its balances are read from where the report prints them beside it: the statement of equity, the cash-flow statement, the selected data of five years (ADR 0097).
- **Where a figure can be read two ways, either serves a gate**: operating profit is the printed operating line or the worked-out one; equity is the group's or, for a company without minority shareholders, the parent's; interest expense is the printed expense or, where a company prints only one net line, that line.
- **Interest has a last reading** (ADR 0076). A company may print no interest line at all, as Apple has since fiscal 2024. Gate 9 then reads the non-operating line with the reverse sign: a line of −10 is read as interest of 10, and a line of +10 as interest of −10, which is below zero, so the gate passes. The line holds more than interest: a one-off gain can hide real interest, and a one-off loss can fail a sound company. So it is read last, and only where the company prints neither of the other two, for the twelve months or for the newest fiscal year (ADR 0092).
- **Operating profit without an interest income that is not printed** (ADR 0093). A company that prints no operating line has its operating profit worked out: pretax income plus interest expense less interest income. Where the agent has answered that the company prints no interest income, none is taken off. It holds only on that answer, and only where the company prints no net interest line, which would hold the income.
- **A figure worked out from others** counts like a printed one: gross profit as revenue less cost of revenue, debt as short-term plus long-term debt.
- **The screen is not for financial companies.** Banks, insurers and other lenders (ADR 0039), and custody banks, investment banks and brokers (ADR 0082), are not in the universe: their income is interest, their balance sheet is their business, and the gates cannot read them. A screen of their own may come later. Asset managers are in (ADR 0084), except those that carry a life insurer: their operating profit is their business's, and their gross-margin gates read operating margin (ADR 0083).
- **An absent figure is not zero.** A company that prints its costs one by one, with no cost of sales, has a gross margin: its cost is the lines that are wholly a cost of what it sells (ADR 0078).
- **A health insurer's cost is its benefit expense too** (ADR 0102). It prints what it pays for its members' care on one line and the cost of the drugs its pharmacy sells on another, and both are a cost of what it sells. With the second alone UnitedHealth's gross margin was 89%; with both it is 19%.
- **A gross margin far above the operating margin is asked about** (ADR 0103). Where no line states the gross profit and the cost it is made with is under 30% of what the company spends to operate, the check raises a doubt, `small_cost`, and gates 3 and 4 wait for the agent. A software company or a drug maker prints such a cost of revenue, and the agent answers that the figure is right. A carrier that lists salaries, fuel and purchased transportation prints no cost of revenue: the answer is "not printed", and the gates read its operating margin.
- **A gross profit read from lines the company does not call its cost of sales is asked about too** (ADR 0105). The same doubt is raised where the statement prints a line of the company's staff or of operation and maintenance that the cost leaves out, whatever the cost's size, and where a cost under 60% of what the company spends is read from lines called something else, or for a part of the company. Berkshire Hathaway's cost of sales without its insurance losses gave 57%, a coffee chain's product costs without its stores' running costs 68%.
- **A utility is read by its operating margin** (ADR 0105). An electric, gas or water utility, a pipeline and a power producer list the fuel, the purchased power or the gas they bought beside a line of operation and maintenance, which holds the running of the plants together with the administration. What it costs to deliver the energy cannot be told from those lines, so the answer is "not printed" for every one of them, whichever line is the larger, and gates 3 and 4 read the operating margin. No utility passes on the price of its fuel.
- **A company that sells nothing at a cost is read by its operating margin** (ADR 0083). A payment network, an exchange, a rating agency or an insurance broker has no cost of goods or services, and the agent answers that it prints no gross profit. Gates 3 and 4 then read its operating margin in place of its gross margin, against the same limits: at least 35%, and a spread of at most 7 points. Operating margin is never above gross margin, so the gates are not made easier. A gate never mixes the two margins: where the answer holds for some of the years a gate reads and the others have a gross profit, the gate reads the operating margin for every one of them (ADR 0100), as for Booking, which printed a cost of revenues to 2017 and none since. Where a year has neither a gross profit nor the answer, gate 4 stays open. A gross profit that is absent with no answer is still a question for the agent.
- **Debt answered "not printed" is zero** (ADR 0079). A company without borrowings prints no debt line, and the agent answers that none is printed: its debt is zero for every gate that reads debt, and net debt is minus its cash. It holds only on that answer; a debt that is absent with no answer is still a question for the agent. Such a company pays no interest either (ADR 0080): where it prints no interest line and gate 9 has nothing else to read, its interest is zero, and the gate passes. The same holds for a company whose balance sheet prints its borrowings as zero (ADR 0094). An interest line it prints is read as printed. The answer is doubted where the company paid interest of a million or more in the period that ends on the day (ADR 0106): it then had borrowings, and the answer says only that no balance sheet shows the day. The agent quotes the debt from the selected data of an old yearly report, or says that the interest is on a lease.

## Left open for the metrics

These choices are the author's (ADR 0048) and are not made here. The proof of concept reads the figures either way.

| Choice | Open |
|---|---|
| Operating profit | Whether a gate reads the printed line first or the worked-out one |
| Debt | Whether lease liabilities count |
| Cash | Whether short-term investments and long-term securities count beside cash |
| Net income | The group's or the parent shareholders' part |
| Capital expenditure | Whether purchases of intangible assets count |

## Not in the proof of concept

| Gate | Why |
|---|---|
| 11, the share count | Share counts need the handling of splits and of classes of share, which is not designed |
| 12, the price | Prices are not designed (ADR 0042). The gate's figures from the statements are checked; the price is not |
