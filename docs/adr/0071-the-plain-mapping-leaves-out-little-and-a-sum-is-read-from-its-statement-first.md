# ADR 0071: The plain mapping leaves out as little as it can, a sum is read from its statement first, and the checks raise what is wrong

- Status: Accepted. Decided by the author on 2026-12-19, in the plan of that day, and built the same day. Two points changed when the built code was measured, listed under "Changed while it was built".
- Date: 2026-12-19
- Changes ADR 0068 in two points of its table of phases. Phase 2, "a plain file … seeded from the rows the author reviewed, without their special columns": the file now has four columns, and holds the rows that were left out for want of a statement condition. Phase 3, "no rule for a sign or a line": the load has one rule for a line.
- Sets aside, for the proof of concept only, one point of ADR 0056: interest income "never a wider line that holds dividends, gains or other income".
- Everything else of ADR 0068 and ADR 0070 stands: the check, one case per company and figure, the agent's rows and page amounts, code keeps an answer only when its check holds. The statements load, its mapping file and the database are not changed.

## Context

The plain mapping of the proof of concept, `src/pyvalue/poc/mapping.csv`, says which tags a figure is read from: one tag, or the sum of several, in an order of preference. It was seeded on 2026-12-17 from the reviewed mapping of the statements load, without that file's special columns, and so without the rows that count only where a statement shows the line.

On 2026-12-18 the author asked whether the quarterly reports use tags the mapping should read. A census read every saved 10-Q with tagged statements, 14,305 reports of 476 SEC company numbers, and then every 10-K, 4,760 reports. It found three things:

- **Tags the file does not read**, where a report states the whole figure under them: pretax income under `IncomeLossAttributableToParent`, a partnership's equity, the cash line of a balance sheet under the restricted-cash total.
- **Amounts read too small**, with no check raising them. "Depreciation" and "Amortization" are two lines of a cash-flow statement, and the file reads the first alone. Cost of goods and cost of services are two lines, and the file holds them as alternatives. The balance sheet's long-term debt line is tagged `LongTermDebt`, which the file does not read, so the debt total is the short-term part alone.
- **Amounts read too large.** The sum of short-term debt adds whichever of its ten tags a report states, wherever they stand. A note's line is then added to a balance-sheet line that already holds it: one amount is counted exactly twice in 416 quarterly reports of 58 companies.

A first plan gave the file a column that said "this row counts only on its statement", and wrote ten rows twice to use it. The author turned it down and decided the design in four steps:

> "do we need the on_statement, what if we always prefer the statement and if not found check the other tagged parts such as notes for example?"

> "remove the weight column too, then rewrite the plan"

> "I would prefer to exclude as little as possible, and handle accuracy by post load deterministic checks, where raised issued can be handled by agents."

> "also add wider income lines"

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **A way of the plain mapping is read from the lines of the figure's own statement first.** Where the statement shows enough of the way's tags, the amount is made of those alone. Where it does not, the way is read from anywhere in the report, as before | The author |
| 2 | **The rule works inside one way, never between the orders of the file.** An earlier order found in a note is not passed over for a later one found on the statement | The approved plan, on a measurement |
| 3 | **A row of the agent is read as written.** The rule is for the mapping's ways only | The approved plan |
| 4 | **The file has four columns**: `figure,order,tag,at_least`. A tag that is taken away is written with a minus before it, as `rows.csv` writes it | The author: no weight column. The minus: the approved plan |
| 5 | **The file leaves out as little as it can.** A tag that states a figure at most companies goes in, also where it is wrong at some | The author |
| 6 | **Accuracy is the work of the checks after the load, and of the agent.** A wrong amount a row brings is to be raised by a deterministic check, and the agent is asked | The author |
| 7 | **Interest income is read from a wider line where a company prints no interest line of its own**: investment income, interest and other income | The author |
| 8 | **38 rows are added**, 106 become 144. None is removed. The plan had 39: see "Changed while it was built" | The approved plan |

### The rule, on a small example

A balance sheet prints two lines. A note repeats one of them under another tag.

| Where | Line | Amount |
|---|---|---|
| Balance sheet | Short-term borrowings | 50 |
| Balance sheet | Current part of long-term debt | 20 |
| Note | Commercial paper, the same money as the first line | 50 |

| | Before | After |
|---|---|---|
| Short-term debt | 50 + 20 + 50 = 120 | 50 + 20 = 70 |

A report whose balance sheet prints none of the lines, and whose note states a current part of 20, gives 20 before and 20 after.

**What the rule changes.** One tag is one fact wherever a report shows it, so a way of one tag reads the same amount either way. A sum that needs all its tags is not satisfied by the statement alone when one tag stands in a note, and is then read as before. So the rule changes an amount only for a sum of which one tag is enough: the sums of short-term and of long-term debt.

**A statement that was not told apart.** Which statement a section of a report is, is read from its title. A report in which the figure's statement was not recognised shows no line of it, and every way is read from anywhere there.

### The file

```
figure,order,tag,at_least
short_term_debt,2,us-gaap:ConvertibleDebtCurrent,1
depreciation_amortization,7,us-gaap:AdjustmentForAmortization,2
net_interest_expense,1,-us-gaap:InterestIncomeExpenseNet,1
```

- Rows of one figure and one order are one way: their tags are added, each with its sign.
- `at_least` says how many of a way's tags a report must state.
- A minus before a tag takes its amount away. "Interest income (expense), net" of -30 is a net interest expense of 30.

### The rows

All tags are `us-gaap:`.

| Figure | Rows | Where in the file |
|---|---|---|
| Revenue | 4 | Last orders: `FoodAndBeverageRevenue`, `RefiningAndMarketingRevenue`, `SalesRevenueServicesGross`, `HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts`. Tags of the vocabulary before 2018 |
| Cost of revenue | 2 | A new order before `CostOfGoodsSold` alone: `CostOfGoodsSold` and `CostOfServices`, both needed |
| Cost of revenue | 2 | A new last order: `CostOfGoodsSoldExcludingDepreciationDepletionAndAmortization` and `CostOfServicesExcludingDepreciationDepletionAndAmortization`, one enough |
| Pretax income | 2 | Last orders: `IncomeLossAttributableToParent`, then `IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic` |
| Net interest expense | 3 | A figure the file did not read. With a minus: `InterestIncomeExpenseNet`, `InterestIncomeExpenseNonoperatingNet`, `InterestRevenueExpenseNet` |
| Interest income | 4 | Last orders, the narrowest first: `InvestmentIncomeInterestAndDividend`, `InvestmentIncomeNet`, `InvestmentIncomeNonoperating`, `InterestAndOtherIncome` |
| Depreciation and amortisation | 2 | A new order before `Depreciation` alone: `Depreciation` and `AdjustmentForAmortization`, both needed |
| Capital expenditure | 1 | Last order: `PaymentsForConstructionInProcess` |
| Cash | 3 | Last orders: `CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations`, then `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents`, then `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsIncludingDisposalGroupAndDiscontinuedOperations` |
| Equity | 2 | Last orders: `PartnersCapital`, `MembersEquity` |
| Total equity | 1 | Last order: `PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest` |
| Short-term debt | 8 | Into the existing sum: `ConvertibleDebtCurrent`, `OtherLongTermDebtCurrent`, `SecuredDebtCurrent`, `NotesAndLoansPayableCurrent`, `UnsecuredDebtCurrent`, `LoansPayableCurrent`, `SeniorNotesCurrent`, `NotesPayableToBankCurrent` |
| Long-term debt | 4 | Into the existing sum: `LongTermLoansPayable`, `LongTermNotesAndLoans`, `LongTermLoansFromBank`. A new last order: `LongTermDebt` |

**Still not in the file:**

| Not in the file | Why |
|---|---|
| The two tags that state a debt total, `DebtLongtermAndShorttermCombinedAmount` and `DebtAndCapitalLeaseObligations` | Tried and taken out: a note's total took the place of the total the balance sheet's own lines give. See "Changed while it was built" |
| A company's own tags, and lines given only by a breakdown | A row holds for every company, and has no way to name a part of one. The agent's rows do this (ADR 0070) |
| Figures no gate of the screen reads: dividends, buybacks, leases, goodwill | The trial loads what the screen reads (ADR 0068) |

A second capital-expenditure line printed beside the first is not a tag left out. Both tags are in the file, as alternatives, and that stays: the second line is "Capital expenditures" at one company and "Purchases of restaurant businesses" at another.

## Changed while it was built

The plan held 39 rows. Six of them could not be measured beforehand, and the plan said that the built code measures them and that a row which fails is taken out and reported.

| Change | What was measured |
|---|---|
| **The two total-debt rows were taken out** | A report states a debt total in its debt note far more often than on its balance sheet: in 2,336 of the 2,396 quarterly reports that state one. A stated figure comes before a worked-out one, so the note's total took the place of the total worked out from the balance sheet's own lines. It was the same amount in 1,361 of those reports, larger in 605 and smaller in 367, and it filled a real gap in 36 reports of 5 companies. On all 477 companies the two rows cut the gates that can be worked out from 3,634 to 3,160, below the 3,364 of the old file, and added 139 cases, each a doubt about an amount read from a note. That is against decision 1: the statement comes first |
| **A second restricted-cash total was added**, `…IncludingDisposalGroupAndDiscontinuedOperations` | It was left out of the plan as gaining nothing. That was an error of the measurement: its name and the first restricted-cash tag's were cut to the same text in a table. It is the cash line of the balance sheet in 41 quarterly reports of 3 companies |

The four interest-income rows were measured the same way and stay, on the author's word: 37 more cases and 27 more gates that can be worked out.

## Why

- **A rule in the load, not a column in the file.** The column said, row by row, what one sentence says for every row: a line of the statement comes before a line of a note. The rule needs no row written twice.
- **Inside one way only.** Preferring any order found on the statement was simulated on every quarterly report. Twelve figures changed, and depreciation and amortisation got smaller in 725 reports: a cash-flow statement prints "Depreciation 60", a note states "Depreciation and amortization 100", and the later order on the statement would win.
- **The agent's row is read as written.** A row is the agent's decision about one company, and names the tags it means. The rows of the nine earlier runs keep their meaning.
- **Leave out little.** A row that fills a figure at 17 companies and is wrong at one was left out before, so that the gap stayed visible. The author's rule turns that round: the amount is read, and the check is what has to see the wrong one. Measured on the seven companies, the existing checks do so for 13 of the 14 key answers that are still not right.
- **No weight column.** No row of the file used it. Three rows now take a tag away, and a minus before the tag says so in the form `rows.csv` already has.
- **The wider income lines.** For each of the four tags, the label companies print most often is "Interest income". Where a company prints no narrower line, EBIT cannot be worked out without them.

## Evidence

Measured on 2026-12-19 in scratch runs, with the rule tried in memory, before anything was built. The numbers for the seven companies and for all companies were measured with 33 of the 39 rows: without the two total-debt rows and the four interest-income rows. What the built code gives is recorded in [`docs/poc-agent.md`](../poc-agent.md).

**Every saved 10-Q and 10-K**, each report's own newest column. No report loses an amount.

| Figure | 10-Q: gains an amount | 10-Q: amount changes | 10-K: gains | 10-K: changes |
|---|---|---|---|---|
| Net interest expense | 3,714 reports, 182 companies | 0 | 1,243, 174 | 0 |
| Interest income, on the income statement | 1,662, 83 | 0 | 569, 81 | 0 |
| Cash | 934, 65 | 0 | 303, 57 | 0 |
| Long-term debt | 514, 49 | 170, 11 | 174, 41 | 56, 10 |
| Pretax income | 289, 23 | 0 | 128, 21 | 0 |
| Short-term debt | 222, 29 | 1,086, 116 | 77, 23 | 471, 108 |
| Cost of revenue | 113, 17 | 116, 17 | 42, 16 | 45, 17 |
| Equity and total equity | 78, 8 | 0 | 28, 6 | 0 |
| Capital expenditure | 44, 2 | 0 | 7, 2 | 0 |
| Revenue | 36, 6 | 0 | 15, 6 | 0 |
| Depreciation and amortisation | 0 | 326, 17 | 0 | 51, 7 |

Single findings behind the rows:

| Finding | Measure |
|---|---|
| `IncomeLossAttributableToParent` is the pretax line | Less income tax it gives net income in 197 of the 206 quarterly reports that show it; the main pretax tag does so in 99.5% |
| Depreciation with amortization | Merck, nine months of 2026: 1,906 million read alone, 4,878 with both lines |
| `LongTermDebt` | A line of the balance sheet in 541 quarterly reports of 45 companies. In 172 of them, of 20 companies, the debt total was the short-term part alone, a median 10% of that line |
| The sum of short-term debt | A note's amount is exactly a balance-sheet line's amount in 416 quarterly reports of 58 companies. In 466 more a note's smaller amount was added beside a balance-sheet line |

**The seven companies of the trial**, the plain state without the agent:

| | Before | After |
|---|---|---|
| Key answers right, wrong, absent (of 36) | 11, 7, 18 | 22, 6, 8 |
| Cases for the agent | 21 | 18 |
| Gates that can be worked out (of 91) | 63 | 72 |

Of the 14 key answers still not right, an existing check raises 13. The one it does not is Caterpillar's short-term debt of 2025: 5,514 million where the page prints 12,634.

**Every company with a 10-K**, 477 SEC numbers and 19,096 reports, the plain load and the check:

| | Before | After |
|---|---|---|
| Cases for the agent | 2,280 | 2,134 |
| Gates that can be worked out (of 6,201) | 3,364 | 3,607 |
| Companies with every gate | 42 | 52 |
| Problems "absent" | 3,608 | 3,006 |
| Problems "no trailing twelve months" | 560 | 413 |
| Problems "off statement" | 5,274 | 5,274: fewer on short-term debt (689 to 275), more on cash, pretax income and net interest |

## Consequences

**The wrong amounts the rows bring, and what raises them:**

| Row | Wrong where | Raised by |
|---|---|---|
| The domestic pretax tag | 48 yearly reports of 10 companies, where it is the tax note's domestic part | `off_statement` |
| The restricted-cash total | 277 quarterly and 89 yearly reports, where it stands only on the cash-flow statement and includes restricted cash. Caterpillar, end of 2018: 7,890 million where the page prints 7,857 | `off_statement` |
| `LongTermDebt` | 76 quarterly and 42 yearly reports, where it is a note's total with its current part | `off_statement` |
| Net interest in a note | 657 quarterly and 301 yearly reports, where the tag may be another interest line (ADR 0060) | `off_statement` |
| The cost lines without depreciation | AT&T prints a third cost line | `comes_and_goes`, because AT&T's other years have no cost. Nothing where a company's every year is short |
| Net interest with the sign typed reversed (ADR 0061) | Some of the 627 quarterly reports where the statement's line comes out as an income | Nothing |
| A wider income line | Where it also holds dividends, gains or other income. EBIT then leaves that income out; it is worked out so in 160 quarterly reports of 9 companies that print no operating line | Nothing on the income statement; `off_statement` in a note |
| Depreciation with amortization | Ford, 16 quarterly reports: its second line is "Other amortization" and negative | Nothing |

- **`off_statement` has a blind spot.** It counts a line as shown when the statement shows it in any report of the company. An amount read from a note is not raised where another report of the same company shows the tag on its statement.
- **Short-term debt gets smaller in 992 quarterly reports.** 416 are certain. In the others a note's line is no longer added. Where that line is a borrowing the balance sheet prints under a tag the file does not name, a part is lost.
- **Interest income has two meanings for a while.** ADR 0056 and `docs/metric-inputs.md` stand for the statements load: never a wider line. The trial reads the wider line. Which stays is decided with the trial's last step, when one of the two pipelines is chosen (ADR 0068).
- **The agent's prompt says the trial's meaning**, so that the agent does not undo the rows. Its version goes from 5 to 6.
- **Every saved answer of the nine earlier runs is stale.** A saved answer's name holds a checksum of the mapping. The runs' folders are left as they are, and their numbers in `docs/poc-agent.md` stand under the file they were made with.
- **The findings hold for the statements load's mapping too.** `IncomeLossAttributableToParent`, `AdjustmentForAmortization`, `ConvertibleDebtCurrent` and the partnership equity tags are in neither file. That file is not changed here (ADR 0068).

## Alternatives considered

| Alternative | Why not |
|---|---|
| A column `shown` in the file, `on_statement` on the rows that need it, as the reviewed mapping has | The author's choice of a rule. It needed ten rows written twice to keep a fall-back to the notes |
| Statement first between the orders of the file | Measured: it changes twelve figures, and makes depreciation and amortisation smaller in 725 quarterly reports |
| Leave out a tag that is wrong at some companies, so that the gap stays visible to the check | The author's rule: leave out little, and let the checks raise what is wrong |
| Keep the weight column for the three rows that take a tag away | The author took the column out. A minus before the tag says the same, in the form the agent's rows already have |
| Read the rule for the agent's rows too | A row would then not read a tag the agent named. The rows of the earlier runs would change their meaning |

## Not decided here

- **A debt total stated in a note.** Reading it after the total worked out from the balance sheet, and not before, needs the second pass to run between the two; the file alone cannot say it.
- **The checks for what nothing raises**: a sum with a part missing in every year, a net-interest sign typed reversed, and the blind spot of `off_statement`. A plan of its own, each check measured on all companies before it is proposed.
- **A second capital-expenditure line printed beside the first**: 401 quarterly reports of 30 companies. Whether both are capital expenditure is a company's reading.
- **The statements load's mapping**: whether it takes the tags found here.
