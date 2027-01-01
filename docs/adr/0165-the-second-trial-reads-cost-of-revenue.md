# ADR 0165: The second trial reads cost of revenue, which gross profit is worked out from

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2027-01-01
- **Decided by**: The author, on 2027-01-01: decisions 1 to 3, each asked on a small example; and earlier, decisions 4, 5 and 10. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0153](0153-the-second-trial-reads-revenue-the-total-the-costs-are-taken-off.md), whose revenue the cost is taken off and whose reading of a report's own sums is the model for this one; [ADR 0161](0161-the-second-trial-reads-interest-expense.md), whose exchange is used and whose lending arm's interest is named here too; [ADR 0159](0159-the-second-trial-reads-depreciation-and-amortisation.md), whose doubts of a figure that cannot be below zero hold here.
- Carries over, for the second trial, the first trial's rules for the figure: [ADR 0078](0078-a-company-that-prints-its-costs-one-by-one-has-a-cost-of-revenue.md), [ADR 0083](0083-a-company-that-sells-nothing-at-a-cost-is-read-by-its-operating-margin.md), [ADR 0102](0102-a-benefit-expense-is-a-cost-of-revenue.md), [ADR 0103](0103-a-gross-profit-made-with-a-small-part-of-the-costs-is-a-doubt.md), [ADR 0105](0105-a-gross-profit-read-from-lines-that-are-not-the-companys-cost-of-sales-is-a-doubt.md) and [ADR 0115](0115-a-group-whose-large-businesses-print-one-line-of-expenses-is-read-by-its-operating-margin.md). Decision 4 of ADR 0105, which was Claude's, is now the author's.

## Context

The second trial reads eleven figures and works out gates 1, 2, 5, 6, 7, 8, 9, 10 and 13. Gates 3 and 4 (`gross_margin`, `gross_margin_steadiness`) read gross profit over revenue, and for a company that sells nothing at a cost the operating margin in its place (`docs/qarp-screen.md`). Revenue and operating profit are read, so gross profit is the one figure the two gates lack. No other unbuilt gate needs fewer.

A wrong cost makes a margin that is too high, and gate 3 asks for a high margin. The first trial passed companies on it with nothing raised, and needed six records of rules before it stopped: a health insurer read by the cost of the drugs it sells alone, a carrier by its purchased transportation alone, a utility by its fuel.

Measured that day on the first trial's output (`data/poc/all-us-adr-0137/years.csv`), with no request and with no amount written down before the blind readings:

| What, at the 30 companies of decision 3 | Found |
|---|---|
| A cost of revenue in the first trial | 25. None at Berkshire Hathaway, Blackstone, HCA Healthcare, Revolution Medicines and Sempra |
| A gross profit under its own tag in some fiscal year | Six: Altria, CoStar Group, HP, Insulet, Kimberly-Clark, Monster Beverage |
| The sets of tags the cost was read under | 35. At 17 companies the set changed over the years |
| A cost stated by part of the company only, in some years | Deere, PulteGroup and PACCAR: a cost of sales for one business, with the other business's costs beside it |
| A lending arm beside the goods sold | Deere, Ford, Caterpillar and PACCAR: the finance income is in the revenue by the author's choice (ADR 0153) |
| The cost of a conversation on a figure of the income statement | Two to five cents a company in the runs of revenue, net income and interest expense |
| The ledger | USD 45.90 of 55 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **A lending arm's interest is a cost of revenue where the statement prints it on a line of its own.** One interest line for the whole company is a mixed line and is left out | The author, asked between this and the cost of sales alone |
| 2 | **A utility has no gross profit, whichever of its lines is the larger**: gates 3 and 4 read its operating margin | The author, asked between this, fuel as the cost, and both lines as the cost. It was Claude's decision in ADR 0105 |
| 3 | **It is tried on 30 companies**: revenue's 28, with UnitedHealth, a health insurer, and FedEx, a carrier that lists its costs by their nature | The author, asked between this, the 28 alone, and 35 |
| 4 | **The meaning** (ADR 0078): what it costs to make or buy what is sold and deliver it. A cost of sales the statement prints is read whole. Where the costs are listed one by one, it is the lines that are wholly such a cost. Never selling, marketing, administration, research, or depreciation on a line of its own | The author, earlier |
| 5 | **A business that sells nothing at a cost has none** (ADR 0083). **A group whose left-out businesses make a tenth of its revenue has none** (ADR 0115). **A health insurer's benefit expense is a cost** (ADR 0102) | The author, earlier |
| 6 | **The agent is asked for the cost of revenue, not for the gross profit.** Gross profit is revenue less it, worked out by code with gates 3 and 4 | Claude's proposal: one form of answer for every company, the revenue named once, and the doubts of a figure that cannot be below zero hold |
| 7 | **It is as printed.** Where a statement prints a gross profit, the cost is everything its own sum takes off the revenue to reach it, an excise tax above that line too | Claude's proposal: the author's choice for every figure of the second trial so far |
| 8 | **Costs listed by their nature**: the lines wholly a cost are the figure where they are the larger part; where the lines left out are the larger part, the answer is 'none', as for a carrier | Claude's, from the first trial's blind sample (ADR 0103) |
| 9 | **'none' is never a cost of zero.** It says that no gross profit can be read, and needs one of four reasons: the company sells nothing at a cost; it is a utility; its costs are listed by their nature and the larger part is left out; it is a group of decision 5. Code refuses it where a report prints a gross profit | Claude's proposal: a cost of zero is a gross margin of 100%, which passes gate 3 |
| 10 | **Cost of revenue cannot be below zero** (ADR 0052, ADR 0152). **The latest report wins** where a year was restated, and a quarter worked out of two reports is on one basis (ADR 0147). **Nothing is committed or pushed without the author's word** | The author, earlier |
| 11 | **The exchange is interest expense's**: its own conversation, the lines once with their amounts by quarter and fiscal year, every tag below them, at most 12 requests | Claude's proposal |
| 12 | **One pass**: the 25 picked to tune the words, then the 5 drawn with the words frozen. The runs stop at USD 3.00. Revenue is asked first of the two added, with its words as they are | Claude's proposal |
| 13 | **It is read blind before its first run**: five periods and the newest twelve months at each of the 30 companies, 180 readings. Every brief and every question holds made-up numbers only | Claude's proposal: gate 3 reads the twelve months alone |

### The figure on a small example

| What a made-up income statement prints | Cost of revenue |
|---|---|
| Sales 100, "Cost of sales" 60, "Gross profit" 40 | **60**. By code, 100 less 60 is the printed 40 |
| Net revenues 100, "Cost of sales" 30, "Excise taxes" 15, "Gross profit" 55 | **45**: what the statement takes off to its gross profit |
| Sales 100, "Food" 30, "Restaurant labor" 30, "Restaurant expenses" 15, "Marketing" 5, "Administration" 8 | **75**: the three lines that are wholly a cost |
| Sales 100 and finance income 10; "Cost of sales" 70; "Interest expense of the lending arm" 6 | **76**: the arm's interest too (decision 1) |
| Premiums 90 and products 10; "Medical costs" 75, "Cost of products sold" 8 | **83**: both lines |
| Revenue 100, "Fuel and purchased power" 40, "Operation and maintenance" 30 | 'none': a utility (decision 2) |
| Revenue 100, "Salaries" 45, "Purchased transportation" 25, "Fuel" 10 | 'none': the larger part is left out |
| Fees 100, "Compensation" 30, "Technology" 10 | 'none': nothing is sold at a cost |

### The doubts of cost of revenue

Those of any figure of a period hold: `empty`, `stated`, `unknown`, `unused`, `twice`, `quoted`, `adds`, `outside`, `same`, `uneven`. So do the three of a figure of a period that cannot be below zero (ADR 0159): `below_zero`, `below:<line>` and `negative_quarter`. Its own, as planned; three more were added while it was built (below):

| Key | When | What code does |
|---|---|---|
| `gross:<tags>` | A report's own sum to a gross profit it prints takes other lines off than the answer reads for the period, and the amounts differ | Refuses |
| `gross:none` | 'none' for a period a report prints a gross profit for | Refuses |
| `named:<tag>` | The income statement prints a line called a cost of sales, of revenue, of goods, of products, of services or of merchandise, for the company as a whole, that the answer does not read | Asks |
| `never:<tag>` | A named line is called selling, marketing, administration, research, depreciation alone, or income tax | Refuses |
| `other:<tag>` | A named line is not called a cost of what is sold | Asks for a reason |
| `interest:<tag>` | A named line of interest is not a lending arm's own | Asks: right only by decision 1 |
| `nature:<tag>` | The statement prints a line of the company's staff or of operation and maintenance that the answer leaves out (ADR 0105) | Asks: 'none', or why the line is no such cost |
| `small` | No gross profit is printed, and the cost is under 30% of what the statement takes off to its operating line (ADR 0103) | Asks |
| `sign:<tag>` | A named line has another sign than the report's own sum shows | Refuses |
| `no_cost` | 'none' | Asks which of the four reasons of decision 9 holds |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author:

| What | Why |
|---|---|
| `named:<tag>` also asks about what an insurer pays for those it covers, told by the printed name: "Medical costs", "Benefit expense", "Losses and loss adjustment expenses" | A health insurer's cost of products sold named alone was the first trial's largest false pass (ADR 0102), and no line of it is called a cost of sales |
| A new doubt, `arm:<tag>`: the income statement prints a lending arm's interest, on a line of its own or for the arm as a part, and the answer leaves it out | Decision 1 had a check for an interest line that is named and none for one left out. A line that holds all the arm's expenses, as Ford's, is answered with that reason |
| A new doubt, `rest`: the cost is built from lines the page does not call a cost of sales, and the statement prints other costs beside them that the answer leaves out. It lists them once, each with its amount | A restaurant's food named without its labor was kept on a reason for the one line: Darden's 69% where 22% is right (ADR 0078). That a line is a cost is told by the reports' own sums, which take it away from the income before tax |
| A named line is a cost of sales by what the page calls it, and by its tag only where no page names it | Found in step 4: Chevron prints "Purchased crude oil and products" under the standard tag of a cost of goods sold, beside "Operating expenses". Named alone it was kept with nothing asked: 46% where 32% is right (ADR 0105) |
| A line the statement's own sums make a cost of what is sold is neither refused under `never` nor asked about under `other`: one the statement takes off to the gross profit it prints, and one a report's sum adds into a line the page calls a cost of sales | Altria's excise taxes stand above its gross profit (decision 7); ADP prints depreciation and research inside its total of costs of revenues |
| `sign:<tag>` also refuses a line the reports add to their profit, with either sign | An income taken away would make the cost smaller than it is, and every other check let it through |
| A lending arm's line is told by its printed name or by the part it is stated for, and has to be an interest expense by its name. A line that names the arm it leaves out is not the arm's | Found in step 4: Deere's "Finance and interest income" and Caterpillar's "Interest expense excluding Financial Products" were each asked about as the arm's interest left out |
| `small` looks at fiscal years only, and holds the cost against the revenue less the operating line, or less the income before tax where the statement prints no operating line | A quarter prints the same lines as its year; HCA Healthcare and Chevron print no operating line |
| `FigureSpec.none_means`: the form of the answer and the view of what an answer gives say that 'none' is never a cost of zero. For every other figure the words are as they were, and the hash of their tools holds | The form told the model that 'none' is zero, for any figure |
| A run's file writes a period answered 'none' with the state `none` and the amount 0, as for every figure | Nothing was changed for it: gates 3 and 4 have to read the state, and never the amount |
| `never:<tag>` also refuses a named part of the company that is called after exploration, depreciation, research, selling or administration, whatever its tag. Mended after the runs, with no word changed | Found by the run of the drawn and the blind readings. Coeur Mining states its exploration expense under the tag of its cost of goods sold, as a part, and the agent named it with the part that is sold: 985 million for 2025 where the page prints 898. Code asked why, under `other`, and took the reason. The first trial made the same mistake (ADR 0105). Judged again with no request, Coeur Mining's answer is refused and the other 27 saved answers are judged as before, line for line |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2027-01-01 |
| 2 | What the shared load does to the figure by itself is read before anything is written. What two figures now share is moved and not copied. Every saved answer of a figure whose code is touched is judged before and after and must be the same | Done on 2027-01-01. The shared load adds nothing to cost of revenue by itself: only operating cash flow has a line added by code. What interest expense and cost of revenue share is in `pyvalue.poc2.period_lines`, moved out of `interest_expense_doubts`: the lines a period is read from, whether a line stands beside them, the lines an answer names, and the sign a report's sums give a line. The 46 saved answers of the runs `ie-picked-1`, `ie-drawn-1` and `ie-1` on interest expense, judged by the code before and by the code after steps 2 to 4, give the same 2,500 lines, byte for byte |
| 3 | Cost of revenue: its words, names, companies and doubts, tested on made-up reports and a scripted model | Done on 2027-01-01: `pyvalue.poc2.cost_of_revenue`, `pyvalue.poc2.cost_of_revenue_doubts` and `pyvalue.poc2.gross_sums`, 107 tests of its own, and two more with the check mended after the runs. 3,418 tests |
| 4 | The 30 openings and answers made by code, judged with no request: the first trial's lines kept or asked about, every wrong answer tried refused or asked about; the fiscal years held against the first trial's | Done on 2027-01-01, with no request. An answer made by code from the lines the first trial read is kept as it stands at nine companies, asked for a reason at 21 and refused at none. Altria is among the nine with every spelling of its two lines in one line; cut by fiscal year as the first trial read it, it is refused for six quarters whose reports tag the lines otherwise than the year's report, which is the check of the gross profit at work. The four companies the first trial had no cost for are answered 'none' and asked why. All 230 fiscal years both have agree with the first trial within 0.5%. 240 wrong answers were tried and none kept: 'none' and every sign turned at each of the 26 companies with lines, each line of an answer left out, each line of an income statement that is never the figure named beside the answer, and each cost line named alone at the four without. One answer with a line left out is kept, and is not wrong: the line is a second spelling at CoStar Group, and every year comes to the same amount. Three faults of the doubts were found on the real reports and mended (below) |
| 5 | The blind readings, before any run | Done on 2027-01-01: 180 readings, `docs/readings/poc2-cost-of-revenue-180.csv`, by six blind readers. 140 are amounts and 40 `none`: all six periods of Sempra, HCA Healthcare, FedEx, Berkshire Hathaway, Blackstone and S&P Global, and four of Revolution Medicines, whose newest reports print a cost of sales for the first time. 34 are made of numbers from two reports, 13 fourth quarters and 21 newest twelve months; 59 add two or more lines; 118 have a second reading. Code found each of the 324 numbers on the line its reader named, and the numbers make the amounts. No reader's context held an amount of the figure; all six had been shown the three questions put to the author (above) |
| 6 | The runs: revenue on the two added; then the 25 picked to tune the words, then the 5 drawn with the words frozen; recorded in `docs/poc2.md` | Done on 2027-01-01, in part: the money ran out in the run of the five drawn. Revenue of UnitedHealth and FedEx is kept, and its 20 fiscal years agree with the first trial within 0.5%. The run of the 25 picked kept 23 answers, refused Caterpillar's, which left one doubt without a reason after its three answers, and had Blackstone's as 'cannot_tell', a placeholder the model sent in its first reply. No reading differs for a reason the words would mend within what the runs could still cost, so no word was changed. The run of the 5 drawn kept CoStar Group's, Kroger's and Coeur Mining's; PulteGroup's conversation was ended by the limit and Intuit's by a reply cut off. Together the runs agree with 136 of 180 readings, 19 of them newest twelve months. 15 differ: S&P Global's four, read from the line the first trial read where the reader says `none`; Yum! Brands' five, read from the company restaurants' expenses alone; and Coeur Mining's six, which are wrong: the agent added the exploration line, a part of the cost tag. A check was mended in code for it after the runs (above), and Coeur Mining's answer is refused when judged again. Six are quarters inside a longer row, and 23 are not in a run: the three companies without an answer, and five twelve months. Of the fiscal years of the kept answers, 152 agree with the first trial within 0.5% and 55 differ at six companies, each explained in `docs/poc2.md`. USD 3.28 for the three runs, 28 cents over the USD 3.00 they were to stop at: the requests that were under way when the limit was reached. No run of all 30 was made: two companies have no answer |

## How it is measured

| Measure | Against |
|---|---|
| The figure in 150 periods and 30 newest twelve months, within 5%; the five drawn companies counted apart | The blind readings |
| Fiscal years and the newest twelve months, within 0.5%, each difference explained | The first trial's cost of revenue, in `data/poc/all-us-adr-0137/years.csv` |
| 'none' at Sempra, FedEx, Blackstone and Berkshire Hathaway; UnitedHealth with both lines; Caterpillar with its lending arm's interest | The pages |

Two runs are not held against each other, as for the last four figures. The ledger stood at USD 45.90 of 55 before the runs, which were to stop at USD 3.00. It stands at USD 49.18 after them: USD 3.28 was spent.

## Consequences

- **Gates 3 and 4 can be planned.** They divide the revenue less this figure by the revenue, and read the operating margin where the answer is 'none'.
- **A maker with a lending arm has a lower gross margin than by its cost of sales alone**, where its statement prints the arm's interest apart. Where it prints one interest line for the whole company, the finance income stays in the revenue with no cost against it.
- **Every utility is read by its operating margin**, on the author's word now.
- **The figure is not the one a company tags** where its statement lists its costs one by one: the lines are the agent's reading, held against the statement by the doubts.
- **It costs more to ask than any figure before it**: nine cents a company in the run of the picked, where a figure of the income statement took two to five. The doubts ask more, and a conversation that lists costs one by one takes four to eleven requests.
- **A wrong answer was kept with a reason**, at one company of the five drawn. A doubt that asks can be answered wrongly; only a refusal holds, and the blind readings found what the doubt let through.

## Said to the blind readers before they read

The three questions put to the author that day held made-up numbers only. They did say that UnitedHealth is a health insurer, that FedEx lists its costs by their nature, and that those two kinds of company passed gate 3 wrongly in the first trial. A reader started in the same session is shown them.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The cost of sales alone for a maker with a lending arm | The author's choice went the other way: the finance income would stand in the revenue with no cost against it |
| A utility's fuel and purchased power as its cost | The author's choice went the other way: it would pass gate 3 on the price of fuel |
| A utility's fuel and its operation and maintenance as its cost | The author's choice went the other way: a line that mixes costs with administration is left out (ADR 0078) |
| Revenue's 28 companies alone | The author's choice went the other way: no health insurer and no carrier would be tried |
| The 35 companies of every figure so far | The author's choice went the other way |
| The gross profit asked for, in place of the cost | Where none is printed the answer would name the revenue a second time, with signs to turn, and a company that prints it in some years only would need its answer split by year |
| A cost of zero for a business that sells nothing at a cost | A gross margin of 100%, which the author refused in ADR 0083 |
| The figure by code from the standard tags, with no conversation | The first trial did so, and 35 sets of tags at 30 companies did not keep a health insurer, a carrier or a utility from passing gate 3 |

## Not decided here

- Whether PulteGroup and Intuit are asked, Blackstone and Caterpillar asked again, and Coeur Mining asked again now that its answer is refused. About 15 to 40 cents a company by what the runs cost.
- Whether S&P Global has a cost of revenue. The run reads its "Operating-related expenses", as the first trial did and as ADR 0083 says; the blind reader says `none`, for a rating agency, and gives that line as its second reading. It passes gate 3 either way by the first trial's margins.
- Whether a franchisor's expenses of its franchise business, and the advertising it pays from its franchisees' contributions, are a cost of revenue. At Yum! Brands the run leaves both out and the blind reader and the first trial count both: the cost is 40% to 50% lower by the run. Decided by the author on 2027-01-01: both are a cost ([ADR 0166](0166-a-franchisors-franchise-and-advertising-expenses-are-a-cost-of-revenue.md)).
- Whether a company answered 'none' has twelve months. Code makes none of quarters without an amount, so the four such companies have no row for the period gate 3 reads.
- Whether a lending arm's depreciation of what it leases is a cost of revenue, as PACCAR's "Depreciation and other expenses": left out by the run and by the reader, who gave it as the second reading, 3% to 5% more.
- Gates 3 and 4: how the gross margin is worked out, what a gate reads where only some of its years are 'none' (ADR 0100, which was Claude's), what twelve months on a revenue of zero or below mean, and whether operating profit is read at the companies outside its 22. Decided on 2027-01-01 ([ADR 0167](0167-the-second-trial-works-out-gates-3-and-4.md)), with Intuit asked and kept.
