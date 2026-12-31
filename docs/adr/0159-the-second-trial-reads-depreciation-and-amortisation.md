# ADR 0159: The second trial reads depreciation and amortisation, of property and intangible assets

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: The author, on 2026-12-31: decisions 1 and 2, each asked on a small example; and earlier, decisions 3 and 4. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0157](0157-the-second-trial-reads-operating-cash-flow-as-printed.md), whose exchange is used and whose statement the figure stands on; [ADR 0062](0062-amortization-of-intangibles-beside-depreciation-is-part-of-the-figure.md) and [ADR 0109](0109-a-line-the-mapping-names-that-stands-beside-the-one-read-is-left-out.md), whose rule for a second line holds here; [ADR 0152](0152-a-figure-that-cannot-be-below-zero-is-never-kept-below-zero.md), which this record carries over to a figure of a period; [ADR 0099](0099-a-quarter-two-years-to-date-make-negative-is-a-doubt.md).

## Context

The second trial reads ten figures and works out gates 1, 2, 5, 6, 7, 10 and 13. Gate 8 (`leverage`) is net debt over operating profit plus depreciation and amortisation, of the trailing twelve months (`docs/qarp-screen.md`). Debt, cash and operating profit are read already, so depreciation and amortisation is the one figure the gate lacks. Gates 12 and 14 read it too, inside owner earnings.

It stands on the cash-flow statement, among the lines that lead from the net income to the cash of operating activities. A cash-flow statement states the year to date and no quarter, which the reading of operating cash flow handles already (ADR 0157).

Measured that day on the saved reports and on the first trial's output, with no request:

| What | Found |
|---|---|
| How the 30 companies of operating cash flow print the figure on their cash-flow statements | One line at 20. Two or three lines at S&P Global, Intuit, Coherent, PACCAR, Revolution Medicines and CoStar Group. Ford prints "Other amortization" below zero beside its depreciation. Airbnb's 2025 is in no tag. Blackstone prints the amortisation of intangibles alone |
| Lines named amortisation that are no depreciation of property and no amortisation of intangible assets, newest year, million | ADP's deferred contract costs 1,200 beside 586. CoStar Group's deferred commissions 141 beside 263. Kroger's operating lease assets 588 beside 3,332. Berkshire Hathaway's discount on Treasury bills 11,964 beside 13,476. Debt costs at HCA Healthcare, Insulet, Coherent and Airbnb |
| Two companies outside the 30 | CME Group prints "Amortization of purchased intangibles" 223 beside "Depreciation and amortization" 108: the first trial read 108 where 331 is right, the one wrong figure of its first random sample (ADR 0109). Netflix adds back 16,422 of content amortisation beside 333 of depreciation and amortisation |
| One line that holds more than the figure | HP's "Depreciation, amortization and impairment"; Amazon's "Depreciation and amortization of property and equipment and capitalized content costs, operating lease assets, and other" |
| The first trial's figure | A fiscal year and the newest twelve months at all 30 |
| The load the second trial reads through (`pyvalue.poc.load`) | Adds no line to this figure by itself. For a figure that cannot be negative it leaves a year to date below zero unused, and joins a quarter that the difference of two years to date makes negative with its neighbour (ADR 0064); it reports both (`Loaded.negatives`) |
| The ledger | USD 42.38 of 55 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The figure is the depreciation of property and the amortisation of intangible assets that the cash-flow statement adds back** | The author, asked between this, with the costs of contracts paid earlier, and every line named depreciation or amortisation |
| 2 | **It is tried on 32 companies**: operating cash flow's 30, and CME Group and Netflix | The author, asked between this, the 30 alone, and the 22 whose debt, cash and operating profit are read |
| 3 | **The amortisation of intangibles a statement prints beside a line that states the figure is part of it** (ADR 0062) | The author, on 2026-12-09 |
| 4 | **A figure that cannot be below zero is never kept below zero** (ADR 0152). **The latest report wins** where a year was restated, and a quarter worked out of two reports is on one basis (ADR 0147). **Nothing is committed or pushed without the author's word** | The author, earlier |
| 5 | **Depreciation and amortisation cannot be below zero**, as the list of ADR 0052 has it. It is the first figure of a period of that kind | Claude's proposal: ADR 0152 leaves the kind to be decided when a figure is planned |
| 6 | **It is as printed.** A line that holds more than the figure is read whole: depletion, an impairment or an accretion a statement prints in the same line, Amazon's content and lease assets. Lines a statement prints apart are added, in one line of the answer | Claude's proposal: the first trial's meaning (ADR 0056), and the author's choice for every figure of the second trial so far |
| 7 | **Not the figure, where a statement prints it as a line of its own**: the amortisation of contract costs and commissions, of debt costs and discounts, of discounts and premiums on investments, of operating lease assets, of content; accretion; an impairment or write-down; stock compensation | Follows decision 1 |
| 8 | **A note's line serves only for a period no cash-flow statement prints the figure for.** Blackstone's figure is the amortisation its statement adds back, alone, as in the first trial | Claude's proposal |
| 9 | **'none' is refused.** A company that owns anything depreciates it; where no report prints the figure for a period, the period is 'not_stated', never zero | Claude's proposal |
| 10 | **The exchange is operating cash flow's**: its own conversation, the lines once with their amounts by quarter and fiscal year, every tag below them, at most 12 requests | Claude's proposal |
| 11 | **Code asks about a second line** a report's cash-flow statement adds beside one that is read (`beside`), about a named line that speaks of what decision 7 leaves out (`other`), and about a quarter two years to date make negative (`negative_quarter`) | Claude's proposal |
| 12 | **One pass, as for operating cash flow**: the 27 picked, then the 5 drawn with the words frozen. The runs stop at USD 2.00 | Claude's proposal |
| 13 | **It is read blind before its first run**: the 150 periods operating cash flow was read in, five each at the two companies added, and the newest twelve months of each of the 32: 192 readings | Claude's proposal. No blind reading was of twelve months when gate 6 was measured (ADR 0158), and gate 8 reads the twelve months alone |

### Decisions 1, 3 and 7 on a small example

| Line a made-up cash-flow statement adds back to net income | Amount | Depreciation and amortisation |
|---|---|---|
| Depreciation and amortization | 100 | Yes |
| Amortization of acquired intangibles | 20 | Yes: of an intangible asset |
| Amortization of deferred contract costs | 30 | No: a selling cost paid earlier |
| Amortization of debt issuance costs | 5 | No: a cost of borrowing |
| The figure | | **120** |

The author passed over 150, with the contract costs, and 155, with every line named amortisation.

### Decision 6 on a small example

| Line a made-up cash-flow statement adds back | Amount | Depreciation and amortisation |
|---|---|---|
| Depreciation, amortization and impairment | 90 | **90**: one line, read whole |

Where the statement prints "Depreciation and amortization" 80 and "Impairment of assets" 10 on two lines, the figure is 80.

### The doubts of depreciation and amortisation

Those of any figure of a period hold: `empty`, `stated`, `unknown`, `unused`, `twice`, `quoted`, `adds`, `outside`, `same`, `uneven`. Three hold for any figure of a period that cannot be below zero, of which this is the first:

| Key | When | What code does |
|---|---|---|
| `below_zero` | The lines give a fiscal year, or a year to date a period is made of, below zero (ADR 0152) | Refuses |
| `below:<line>` | A line the answer reads is stated below zero for a year to date, whichever sign the answer gives it, and the figure may be above zero all the same: Ford's "Other amortization" (ADR 0152) | Asks for a reason |
| `negative_quarter` | The difference of two years to date makes a quarter below zero. The load joins it with its neighbour and writes no such quarter (ADR 0064): the two reports may print different lines (ADR 0099) | Asks for a reason |

Three are its own:

| Key | When | What code does |
|---|---|---|
| `beside:<tag>` | A report's cash-flow statement states, for a year to date the answer reads, a line the answer does not name; its name speaks of depreciation, depletion or amortisation and of nothing decision 7 leaves out; and a sum of that statement adds it with the same sign as a line that is read (ADR 0062, ADR 0109). Never a line under a total that is read | Asks: name it too, or say why it is not the figure |
| `other:<tag>` | The answer names a line whose name speaks of what decision 7 leaves out | Asks for a reason: right where the statement prints one line for it all |
| `depreciation:none` | The answer says 'none' for a period | Refuses |

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| A line named first as a charge of another kind is no line of the figure, and neither is one that speaks of depreciation in brackets only | Ford prints "EV asset impairment/program cancellation asset write-downs (including depreciation of $8,140)" and "Brazil manufacturing exit non-cash charges (excluding accelerated depreciation of $145)": code asked about both as a second line of the figure |
| What a line holds besides the figure is told by its printed name alone, never by its tag | Revolution Medicines prints "Depreciation and amortization" under a standard tag whose name ends in accretion |
| The lines of a cash-flow statement that are called an amortisation of something else are shown in the opening, in the second table, with their amounts | So that the agent sees what stands beside the figure, and what it comes to, before it answers |
| `beside` does not ask whether the report's sum adds up | The sum only says that two lines stand beside each other. A second line left out for want of a sum that adds up would be the first trial's fault again, and a question costs one reason |
| A period of a figure of the cash-flow statement is held against every longer one that ends on its last day: where the reports state fewer of an answer's lines for it than for the year to date that ends with it, it is not read as stated, and is worked out of the years to date (`pyvalue.poc.load`, in the part only the second trial reaches) | Found by the first run and a blind reading. Revolution Medicines' reports state the amortisation of its intangible assets for three months, in a note, and its depreciation for the year to date alone: its third quarter of 2026 was read as 0.3 million, the one line, where the two make 3.0. The 604 saved answers on the six earlier figures are judged the same with the rule, byte for byte: of them only operating cash flow stands on that statement. Without the limit to that statement, quarters of PulteGroup's operating profit would have changed, which is a decision of its own |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | ADR 0152 for a figure of a period: the reading of a period hands on what the load found below zero, and the three doubts above are asked of a figure that cannot be below zero. Every saved answer on the six figures of a period is judged before and after and must be the same | Done on 2026-12-31: `flows.PeriodsRead.negatives`, and `periods_below_zero`, `lines_below_zero` and `negative_quarters` in `pyvalue.poc2.flow_doubts`. The 604 saved answers of every run on operating profit, pretax income, income tax, revenue, net income and operating cash flow, judged by the code before and by the code after steps 2 and 3, give the same 32,924 lines, byte for byte |
| 3 | Depreciation and amortisation: its words, names, companies and doubts, tested on made-up reports and a scripted model | Done on 2026-12-31: `pyvalue.poc2.depreciation` and `pyvalue.poc2.depreciation_doubts`. 3,155 tests |
| 4 | The 32 openings and answers made by code, judged with no request: the first trial's lines kept or asked about, every wrong answer tried refused or asked about; the fiscal years held against the first trial's | Done on 2026-12-31, with no request. An answer made by code from the lines the first trial read is kept as it stands at 24 companies, asked for a reason at six and refused at two (Ford, whose lines the first trial read otherwise from year to year, and Airbnb, whose 2025 is in no tag). 308 of 315 fiscal years and 30 of 32 newest twelve months agree with the first trial within 0.5%. 110 wrong answers were tried and none kept: 'none' and the sign turned at each of the 32, each of 26 lines left out named beside the figure, and each of 20 lines of the figure taken out. The tables are in `docs/poc2.md`, "The eleventh figure: depreciation and amortisation" |
| 5 | The blind readings, before any run | Done on 2026-12-31: 192 readings, `docs/readings/poc2-depreciation-amortisation-192.csv`, by eight blind readers. 188 are amounts, 70 of them quarters worked out of two years to date and 31 newest twelve months; 37 add two or more lines, at 7 companies. Four say that the cash-flow statement prints no line of the figure: Airbnb's fiscal 2025, its third quarter of 2026 and its newest twelve months, and Ford's fourth quarter of 2016, whose third-quarter report prints a condensed statement. Code found every number on the line its reader named. Six have a second reading. **Four readings were not blind**: the questions put to the author that day held the newest fiscal year of CME Group, Netflix, ADP and CoStar Group, and a reader started in the session is shown its questions. The readers of CME Group and Netflix said so; those of ADP and CoStar Group said they had seen no amount |
| 6 | The runs: the 27 picked to tune the words, then the 5 drawn with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-31: the run of the 27 kept 26 answers and refused Revolution Medicines', which quoted from a page a quarter the tags give. It showed a fault of the reading, mended in code (below), and no reading differs for a reason of the words, so no word was changed. The run of the 5 drawn kept every answer. Together they agree with 182 of 192 readings, 30 of them newest twelve months. Six differ and none is a line misread: Airbnb's three, which its cash-flow statement no longer prints and the run quotes from the table the readers gave as their second reading; S&P Global's newest quarter and twelve months, which stand on two bases; and Coeur Mining's 2016, restated later. Four are quarters that cannot be compared. 312 of 315 fiscal years agree with the first trial within 0.5%; the three are Ford's. USD 1.54 for the two runs |

## How it is measured

| Measure | Against |
|---|---|
| The figure in 160 periods and 32 newest twelve months, within 5%; the five drawn companies counted apart | The blind readings |
| Fiscal years and the newest twelve months, within 0.5%, each difference explained | The first trial's depreciation and amortisation, in `data/poc/all-us-adr-0137/years.csv` |
| CME Group with both lines; ADP, Netflix, Kroger and CoStar Group without the line decision 7 leaves out | The pages |

Two runs are not held against each other, as for operating cash flow. The ledger stood at USD 42.38 of 55 before the runs, which stop at USD 2.00. It stands at USD 43.92 after them.

## Consequences

- **Gate 8 can be planned.** Its earnings are operating profit plus this figure, both of the newest twelve months.
- **The figure is smaller than every amortisation a statement adds back.** ADP's is 586 million and not 1,786. Net debt over the earnings is then larger, and gate 8 harder to pass, than with the lines left out.
- **A figure of a period can now be one that cannot be below zero.** The three doubts of ADR 0152 for a period wait for interest expense, capital expenditure and cost of revenue too.

## Alternatives considered

| Alternative | Why not |
|---|---|
| With the amortisation of contract costs paid earlier, 150 of the example | The author's choice went the other way: a selling cost, and it would triple ADP's figure |
| Every line named depreciation or amortisation, 155 | The author's choice went the other way: debt costs are interest, and Berkshire Hathaway would gain 11,964 million of discount on Treasury bills |
| The 30 companies alone | The author's choice went the other way: neither CME Group's second line nor Netflix's content would be tried |
| The 22 companies whose debt, cash and operating profit are read | The author's choice went the other way: gates 12 and 14 want the others later |
| The figure by code from the standard tags, with no conversation | The first trial did so and read a third of CME Group's figure; six of the 30 print it on two or three lines, under tags that change over the years |
| A depreciation a note states added to the statement's amortisation, at Blackstone | No quarterly report prints it, so the twelve months could not be made; it is 98 million a year beside an operating profit of 8,216 |

## Not decided here

- Gate 8: what it says where the earnings are zero or below, or where cash is above debt; and whether debt, cash and operating profit are read at the companies that lack them.
- Owner earnings, for gates 12 and 14: an amortisation left out here whose payments stand among the changes in working capital, as ADP's contract costs do, has to be held together with the working capital added when that figure is planned.
- Whether the years to date that a later quarterly report restated should make quarters again (shared with operating cash flow).
- Whether Revolution Medicines is asked again. Its lines are right, and its answer is kept once the page quote is taken out, judged with no request; asking again cost USD 0.59 the first time, more than the USD 0.46 the runs had left.
- Whether a quarter of a figure of the income statement is held against its year to date in the same way.
- Whether the figure follows the operating profit where a company sold a business: a cash-flow statement may add back the depreciation of the business sold, which the operating profit of the same period leaves out. S&P Global's newest twelve months are the year 2025 with the business and the nine months of 2026 without it.
