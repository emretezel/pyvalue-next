# ADR 0161: The second trial reads interest expense, the interest a company is charged on what it borrowed

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: The author, on 2026-12-31: decision 1, asked between three samples; and earlier, decisions 2 to 5. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0145](0145-the-second-trial-reads-operating-profit-asked-directly-by-quarter.md), whose statement the figure stands on and whose worked-out profit adds the same interest back; [ADR 0159](0159-the-second-trial-reads-depreciation-and-amortisation.md), whose doubts of a figure that cannot be below zero hold here; [ADR 0060](0060-net-interest-expense-is-read-only-from-the-income-statement.md) and [ADR 0107](0107-a-net-interest-figure-beside-an-income-statement-that-prints-interest-gross-has-no-amount.md), on a net interest line; [ADR 0076](0076-a-figure-for-the-non-operating-line-and-the-debt-service-gate-falls-back-on-it.md), [ADR 0080](0080-interest-is-zero-where-debt-is-answered-not-printed.md) and [ADR 0094](0094-a-company-whose-debt-total-is-zero-pays-no-interest.md), on a company that prints no interest.

## Context

The second trial reads eleven figures and works out gates 1, 2, 5, 6, 7, 8, 10 and 13. Gate 9 (`debt_service`) is operating profit over interest expense, of the trailing twelve months, at least 6; a company whose gate 8 is at most 1.5 passes without it (`docs/qarp-screen.md`). Operating profit is read and gate 8 is worked out, so interest expense is the one figure the gate lacks. No other gate reads it.

It stands on the income statement, below the operating profit at most companies and among the costs at some. The first trial read it as three figures, one after another: interest expense, then a net interest line, then the non-operating line (ADR 0076). The second trial asks for one figure in one conversation.

Measured that day on the saved reports and on the first trial's output, with no request and with no amount written down before the blind readings:

| What | Found |
|---|---|
| How the 22 companies gate 8 is worked out on print it | One line of interest expense on the income statement at Deere, ADP, McDonald's, Amazon, Sempra, Coherent, HCA Healthcare, Chevron and Intuit. A line called net at S&P Global ("Interest expense, net"), Kroger since 2025 ("Net interest expense"), Insulet in its early years and Coeur Mining ("net of capitalized interest"). Two lines, a lending arm's and the rest, at Caterpillar; a lending arm's interest inside a joined line at Ford and PACCAR. No interest line on the statement and one in a note at HP, PayPal, PulteGroup and CoStar Group since 2020. None at all at Monster Beverage, and at Airbnb in its newest years |
| Whose gate 9 reads interest today | Seven of the 22, whose gate 8 is above 1.5: Deere, Ford, McDonald's, Kroger, Caterpillar, Sempra and HCA Healthcare. Each fails another gate already |
| The name test of operating profit, `speaks_of_interest` | Drops every tag that begins `InterestIncome`, by its word "interestin": it does not see a net interest tag. The figure needs a test of its own |
| The load the second trial reads through (`pyvalue.poc.load`) | Treats interest expense as a figure that cannot be below zero (ADR 0052): a year to date below zero is left unused, and a quarter two years to date make negative is joined with its neighbour (ADR 0064) |
| The cost of a conversation on a figure of the income statement | Two to five cents a company in the runs of operating profit, revenue and net income |
| The ledger | USD 43.92 of 55 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **It is tried on 23 companies**: the 22 gate 8 is worked out on, and Apple, which has debt and prints no interest line since fiscal 2024 | The author, asked between this, the 22 alone, and the seven whose gate 9 reads interest today |
| 2 | **A lending arm's interest is the company's**, as its borrowings are the company's debt (ADR 0141) and as a worked-out operating profit adds it back (ADR 0145) | The author, earlier |
| 3 | **A net line serves where the income statement prints only that** (the first trial, `docs/qarp-screen.md`). A note's net figure beside a statement that prints the interest gross is never read (ADR 0107) | The author, earlier |
| 4 | **The non-operating line is a figure of its own** (ADR 0076, decision 4) and is never named here. What gate 9 reads for a company without an amount is decided with gate 9 | The author, earlier |
| 5 | **Interest expense cannot be below zero** (ADR 0052, ADR 0152). **The latest report wins** where a year was restated, and a quarter worked out of two reports is on one basis (ADR 0147). **Nothing is committed or pushed without the author's word** | The author, earlier |
| 6 | **It is as printed.** A line that holds a little more is read whole where it is the line the statement prints for its interest: "Interest expense, net of capitalized interest", "Interest and other borrowing expenses". Interest income is never taken off. A builder's interest inside its cost of sales stays there | Claude's proposal: the author's choice for every figure of the second trial so far |
| 7 | **A note's line serves only for a period the income statement prints no interest line of its own for**, and only where it is stated for quarters as well as years | Claude's proposal: a line stated once a year makes a fourth quarter that is wrong, as for the interest income of ADR 0145 |
| 8 | **'none' is zero, and is for a company without borrowings.** Code refuses it where a report states an interest line for the period, or where a balance sheet shows a borrowing above zero in it. A company that owes money and prints no interest has no amount: 'not_stated', never zero | Claude's proposal: a zero passes gate 9 (ADR 0076, decision 3), so a silent zero would put a company on the shortlist |
| 9 | **A period whose one net line is an income** is below zero as an expense, and is refused as any amount below zero is: the agent names a note's expense for it, or says 'not_stated' | Follows decision 5 |
| 10 | **The exchange is operating profit's**: its own conversation, the lines once with their amounts by quarter and fiscal year, every tag below them, at most 12 requests | Claude's proposal |
| 11 | **One pass**: the 18 picked, which are the 17 picked of the 22 and Apple, to tune the words; then the 5 drawn with the words frozen. The runs stop at USD 2.00 | Claude's proposal |
| 12 | **It is read blind before its first run**: five periods and the newest twelve months at each of the 23 companies, 138 readings. Every brief and every question holds made-up numbers only | Claude's proposal: gate 9 reads the twelve months alone; four readings of ADR 0159 were not blind for an amount in a question |

### The figure on a small example

| What a made-up income statement prints | Interest expense |
|---|---|
| "Interest expense" 15, "Interest income" 5 | **15**: the income is not taken off |
| One line, "Interest expense, net" 10 | **10**: the one line, whole |
| "Interest expense of the lending arm" 8 among the costs, "Interest expense excluding the lending arm" 7 further down | **15**: both lines |
| "Interest and other, net" −12, and a note states interest expense 15 for quarters and years | **15**, from the note. The joined line is never the figure |
| No interest line, and no borrowings on the balance sheet | 'none': **zero** |
| No interest line, and borrowings on the balance sheet | 'not_stated': **no amount** |

### The doubts of interest expense

Those of any figure of a period hold: `empty`, `stated`, `unknown`, `unused`, `twice`, `quoted`, `adds`, `outside`, `same`, `uneven`. So do the three of a figure of a period that cannot be below zero (ADR 0159): `below_zero`, `below:<line>` and `negative_quarter`. Its own:

| Key | When | What code does |
|---|---|---|
| `beside:<tag>` | An income statement prints, for a period the answer reads from a line of the statement, another line that is an interest expense alone by its name, which the answer does not name for the period. Never the same amount under another tag, the whole of a line read by parts or a part of one read whole, a part of the company read under another tag, or a line a report's sum adds into one that is read | Asks: name it too, or say why it is not the figure |
| `two:<tags>` | One report states two lines of the company as a whole for a period, and the answer adds them up | Asks: two parts of the interest, such as a lending arm's and the rest's, or one amount twice |
| `other:<tag>` | The answer names a line whose name joins interest with something else, or is not that of an interest expense | Asks for a reason: right only where the line is still an expense of borrowing |
| `never:<tag>` | The answer names a line that is called an income, or a statement's line of other income and expenses, with whichever sign | Refuses |
| `sign:<tag>` | A named line has another sign than the report's own sum to its income before tax shows: a line the report adds to its profit is named with '-'. Where no sum holds the line, as in a note, a standard tag's name says the sign | Refuses |
| `note:<tag>` | A period is read from no line of an income statement, and an income statement prints an interest expense for it that the answer does not name (ADR 0107). A line under a tag of income less expense counts only where it is an expense in the period | Refuses |
| `interest:none` | 'none' for a period a report states an interest line for | Refuses |
| `interest:owes` | 'none' for a period in which a balance sheet shows a line of borrowing above zero | Refuses: the period is 'not_stated' |
| `zero` | 'none' otherwise | Asks where the reports show that the company owed no borrowed money |

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| The second-line check of depreciation is not shared, and stays as it was. Only the sign a line has under a total moved, to `sums.signs_under` | Depreciation tells a second line by one sum of the cash-flow statement that adds both with one sign. An income statement prints a lending arm's interest among its costs and the rest below the operating profit, in two sums, and since 2018 Caterpillar states both by part only. So interest expense tells a second line by the names of the statement's lines, parts included, and a shared walk had one user |
| `net:<tag>` is `note:<tag>`, and refuses only a period read from no statement line at all | A note's line beside the statement's is right at a company whose lending arm's interest only a note states apart. It is asked about as any line outside the statement is (`outside`) |
| A new doubt, `two:<tags>`: two lines of the whole company that one report states and a period adds | An answer made by code from every tag the first trial ever read doubled CoStar Group's interest in eight years and Insulet's in two: a note's interest on debt beside the statement's line. No sum of a report holds a note's line, and the amounts were not equal, so nothing raised it |
| A new refusal, `never:<tag>`: a named line called an income, or the statement's line of other income and expenses | Interest income named with a minus gave a net figure that every other check let through. The non-operating line is a figure of its own (decision 4) |
| Where a line stands is told by the line over all the reports, not by the report a period is read from | Ford's and Insulet's later reports state in a note what earlier ones printed on the income statement: the same line was refused as a note's |
| A line the answer names for a period is no second line there | A line that changed its tag is named under both; a restated quarter is a few dollars off under the other tag (S&P Global) |
| What a hedge moved into the interest expense, stated by part under the interest tag, is no line of the figure | Caterpillar and PACCAR state it by kind of hedge in the statement of comprehensive income. The opening listed those parts and `beside` asked about each |
| A line under a tag of interest income less interest expense, taken away, is not asked about for standing below zero (`FigureSpec.turned_by_its_tag`) | An expense is below zero under such a tag by what the tag means: Kroger's, Airbnb's, Coeur Mining's and Insulet's lines. `sign` holds the sign against the report's own sum, so the question of ADR 0152 would be asked of every such company for nothing |
| A lease's or a deposit's interest is told by its tag alone, not by the printed name | A statement's own line "Interest expense, including finance leases" is still the figure; a note's "Finance lease, interest expense" is not |
| `interest:owes` looks at every balance sheet of the period, the one it opens on too, and not at its last day alone. Mended after the first run and before the second, with no word changed | Found by the first run and the blind readings. Monster Beverage took a loan in 2024 and paid it back in 2025: its balance sheet at the end of 2025 shows none, the answer said 'none' for the year, and the management discussion states an interest expense for it. Judged again with no request, that answer is refused for the periods to 2025-06-30 and 2025-12-31, and the other 17 are judged as before |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | Two checks are shared and not copied: the second-line check of depreciation takes the statement and the name test, and the sign a report's sums give a line under a total stands beside the other helpers of a sum. Every saved answer on depreciation and on operating profit is judged before and after and must be the same | Done on 2026-12-31, in part: `sums.signs_under`, from `operating_profit_doubts`. The second-line check is not shared (above). The 208 saved answers of every run on depreciation and on operating profit, judged by the code before and by the code after steps 2 and 3, give the same 12,816 lines, byte for byte |
| 3 | Interest expense: its words, names, companies and doubts, tested on made-up reports and a scripted model | Done on 2026-12-31: `pyvalue.poc2.interest_expense` and `pyvalue.poc2.interest_expense_doubts`, 81 tests of its own. 3,276 tests |
| 4 | The 23 openings and answers made by code, judged with no request: the first trial's lines kept or asked about, every wrong answer tried refused or asked about; the fiscal years and the newest twelve months held against the first trial's | Done on 2026-12-31, with no request. An answer made by code from every line the first trial read is kept as it stands at 12 companies, asked for a reason at six and refused at five: Monster Beverage, whose one line is joined and below zero; Airbnb, Kroger and Apple, whose newest years the first trial's lines do not reach; and CoStar Group, where it counts one amount twice. Of the 205 fiscal years both have, 195 agree with the first trial within 0.5%, and the ten that differ are the answer's own doubling at CoStar Group and Insulet, which `two` asks about; 22 years have no amount by that answer, at the four companies refused for it. The newest twelve months agree at 17 of 19. 1,092 wrong answers were tried and none kept: 'none' and every sign turned at each of the 23, each of 30 lines left out, and each of 254 lines of an income statement that are never the figure, named alone and beside the lines with either sign. Two answers with a line left out are kept, and are not wrong: the line is a second spelling, and every period comes to the same amount. The tables are in `docs/poc2.md`, "The twelfth figure: interest expense" |
| 5 | The blind readings, before any run | Done on 2026-12-31: 138 readings, `docs/readings/poc2-interest-expense-138.csv`, by six blind readers. 129 are amounts, two `none` and seven `not_stated`; 30 are made of numbers from two reports, 11 fourth quarters and 19 newest twelve months; ten add two lines, at Caterpillar and Ford; 64 have a second reading. Code found every number on the line its reader named. No reader's context held an amount of the figure from the session; the question put to the author, which held none, had told Apple's reader that Apple owes money and prints no interest line |
| 6 | The runs: the 18 picked to tune the words, then the 5 drawn with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-31: the run of the 18 kept 17 answers and refused Ford's, which left one doubt without a reason after its three answers. No reading differs for a reason of the words, so no word was changed; one check was mended in code (above). The run of the 5 drawn kept every answer and agrees with 30 of 30 readings. Together they agree with 126 of 138, 20 of them newest twelve months; at two more twelve months, Airbnb's and Apple's, the reading is `not_stated` and the run has no amount. Six differ: four of Monster Beverage's, whose interest only sentences of the management discussion state; Ford's fourth quarter of 2024, read by the run with Ford Credit's interest and by the reader without; and PayPal's 2016, which a later report states. Three are quarters that cannot be compared, and Monster Beverage's twelve months have no amount in the run. 204 of 212 fiscal years and 18 of 19 newest twelve months agree with the first trial within 0.5%; the others are Ford's, with its lending arm's interest, and four years of Insulet's, read from the line the year's own statement prints. USD 1.98 for the two runs |

## How it is measured

| Measure | Against |
|---|---|
| The figure in 115 periods and 23 newest twelve months, within 5%; the five drawn companies counted apart | The blind readings |
| Fiscal years and the newest twelve months, within 0.5%, each difference explained | The first trial's interest expense, and its net interest expense where it has no other, in `data/poc/all-us-adr-0137/years.csv` |
| Caterpillar with both lines; HP and PayPal from a note; Monster Beverage zero; Apple with no amount since fiscal 2024 | The pages |

Two runs are not held against each other, as for the last three figures. The ledger stood at USD 43.92 of 55 before the runs, which stop at USD 2.00. It stands at USD 45.90 after them.

## Consequences

- **Gate 9 can be planned.** It divides the operating profit of the newest twelve months by this figure.
- **A company that owes money and prints no interest has no amount**, so its gate 9 is not worked out from this figure alone. Apple is the one such company of the 23.
- **The figure is larger than the interest a maker pays on its own debt** where it has a lending arm: the arm's interest is in it, and at Caterpillar the printed operating profit is already after it.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The 22 companies alone | The author's choice went the other way: no company that owes money and prints no interest would be tried |
| The seven whose gate 9 reads interest today | The author's choice went the other way: a line in a note only and a company with no debt would go untried, and gate 8 moves with every quarter |
| The interest before any interest income, wherever a note states it, in place of a net line the statement prints | A quarterly report seldom states it, so a year would be gross and the twelve months net |
| Without a lending arm's interest | The author's earlier words: the arm's borrowings are the company's debt, in gate 8 too |
| The non-operating line named where no interest is printed | The author made it a figure of its own (ADR 0076): it holds more than interest |
| The figure by code from the standard tags, with no conversation | The companies print it under seven tags and by part, on the statement and in notes, and one tag is used for a gross line at one company and a net line at another |

## Not decided here

- Whether Ford and Monster Beverage are asked again. Ford's answer is refused for one doubt without a reason, and its amounts agree with four of the five readings of it that can be compared; Monster Beverage's is refused since the check was mended. The runs had USD 0.02 left under their cap.
- Whether an interest expense that only a sentence of the management discussion states is read. The blind reader of Monster Beverage read it; the agent found no line and said 'none' or 'not_stated'. It is under seven million a year beside an operating profit above two billion.
- Whether a company whose opening passes 100,000 tokens is asked on a shorter one. USD 1.61 of the 1.98 went to requests above that size, which cost five times as much: Sempra's opening alone is 141,000 tokens, for a figure it prints on one line.

- Gate 9: what it reads for a company with debt and no interest amount, for which the non-operating line of ADR 0076 would be one more figure; and whether a company without net debt counts as one whose gate 8 is at most 1.5.
- Whether a lending arm's interest counts where the printed operating profit is already after it, as at Caterpillar. It is counted here, as in the first trial.
