# ADR 0152: A figure that cannot be below zero is never kept below zero, and the agent settles the sign

- **Status**: Accepted. Its phases and their status are in the table below.
- **Date**: 2026-12-30
- **Decided by**: The author, on 2026-12-30: decisions 1, 2 and 3, and that the agent may turn a sign where code doubts one. Decisions 4 to 9 and the phases are Claude's proposal, put to the author in outline and approved with "yes, write the ADR", and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: ADR 0052 (the list of figures that cannot be negative), ADR 0053 and ADR 0098 (what the first design does with a negative one), ADR 0140 (a sum adds whichever of its lines a report states), ADR 0144 (equity may be below zero, and is held against the balance sheet's own sum).

## Context

In the second trial the agent names the lines of a figure, each with a sign: `+` where the line is added, `-` where it is taken away. Code reads the amounts from the reports and adds them up. The agent writes no amount.

Code takes an amount as the report states it. Nothing in the second trial says that a debt cannot be below zero, so a debt read from a line a report states below zero would be written to the run's file below zero, with no question. The check on days far below their neighbours passes over an amount below zero on purpose, because equity may rightly be below zero (`pyvalue.poc2.doubts.lows`).

The first design had the rule. ADR 0052 lists 22 figures that cannot be negative, "because each is an amount paid, charged or held" (`pyvalue.statements.figures.NEVER_NEGATIVE`). Its load leaves a negative one out and reports it, and its schema refuses one. The second trial opens no database and does not read that list.

The author asked on 2026-12-30:

> "so lets say for a company the agent returns the tag for debt, and in the report that tag value is negative. We should not store debt as a negative figure, who handles this case?"

> "Do you agree that for all the figures for the gates, we need to decide for each whether the figure can only be positive or positive and negative. If there is a doubt would the agent will be able to override the sign?"

### Measured that day, with no request

The three figures built so far that cannot be below zero are total debt, short-term debt and cash.

| What was looked at | How many | Below zero |
|---|---|---|
| Days read in the figure files of every saved run: cash 5,000, total debt 4,655, short-term debt 4,358 | 14,013 | None |
| Amounts of lines read on those days by the newest saved answer of each company: 24 answers on cash, 24 on total debt, 16 on short-term debt, replayed through today's code | 5,672, on 2,567 days | 2, both at McDonald's, on cash |

One more saved answer, the first try on Apple's short-term debt, is not in today's form and was not replayed.

**The one case.** McDonald's states the cash of its businesses held for sale under one tag, in a note. Four reports state it for the end of 2016:

| Report | Filed | States for 2016-12-31 |
|---|---|---|
| Yearly report for 2016 | 2017-03-01 | 174.0 million below zero |
| Report for the first quarter of 2017 | 2017-05-08 | 174.0 million |
| Yearly report for 2017 | 2018-02-23 | 174.0 million below zero |
| Yearly report for 2018 | 2019-02-22 | 174.0 million below zero |

For 2017-03-31 the quarterly report states 134.8 million below zero. A day is read from the newest report whose balance sheet shows it (ADR 0097): the yearly report for 2017 and that quarterly report. So the line is read as 174.0 and 134.8 below zero.

The agent saw it and turned the sign itself (run `cash-4`). For those two days alone its answer takes the line away:

| Day | Cash and equivalents | Cash of businesses held for sale, as stated | Sign in the answer | Cash as read |
|---|---|---|---|---|
| 2016-12-31 | 1,223.4 | 174.0 below zero | `-` | 1,397.4 |
| 2017-03-31 | 2,412.2 | 134.8 below zero | `-` | 2,547.0 |

Had it added the line as it adds every other, the two days would be 1,049.4 and 2,277.4: above zero, 25% and 11% too low, and nothing would have asked. No blind reading is on either day, so no page has confirmed the agent's reading.

So the answer's form can already carry a turned sign, for some days only. What is missing is that code knows which figures cannot be below zero, and asks.

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Every figure a gate reads is of one of two kinds: it cannot be below zero, or it can.** The kind is decided for each figure | The author |
| 2 | **The seven figures built so far are of the kinds in the table below** | The author, who confirmed the table |
| 3 | **A figure that cannot be below zero is never kept below zero.** An answer that gives one below zero on a day, or for a period, is refused: it cannot be kept, whatever reason the agent gives | The author: "We should not store debt as a negative figure" |
| 4 | **The kind is kept in one place, the list of ADR 0052.** The second trial reads it by the figure's name. A figure's description gets no field of its own for it | Claude's proposal |
| 5 | **A line the answer reads that a report states below zero is a doubt**, in a figure that cannot be below zero, whichever sign the answer gives the line. The figure may be above zero all the same and hide it | Claude's proposal |
| 6 | **The agent settles the doubt.** It turns the line's sign for those days, quotes the number from the report's page, names another line, lets no line hold for those days, or says why the answer is right as it stands | The author asked that the agent can turn the sign; the other ways are Claude's proposal |
| 7 | **Code never turns a sign itself.** An amount below zero may be a wrong line and not a wrong sign | Claude's proposal |
| 8 | **Nothing changes for a figure that can be below zero.** A wrong sign there is found by the checks it has: equity against total assets less total liabilities (ADR 0144), and pretax income, income tax and the interest taken back out against the report's own sums (ADR 0145, 0146, 0148). The words on equity and on income tax go on saying that every sign is `+` | Claude's proposal |
| 9 | **No words of a figure change.** The doubt's own words say what the agent can do, when it arises. So no version goes up, and a company is asked again only where its saved answer now has the doubt | Claude's proposal |

### The seven figures built so far

| Figure | Can it be below zero? | Why |
|---|---|---|
| Short-term debt | No | An amount owed |
| Total debt | No | An amount owed |
| Cash | No | An amount held |
| Equity | Yes | Buybacks and old losses take it below zero |
| Operating profit | Yes | A loss |
| Pretax income | Yes | A loss |
| Income tax | Yes | A benefit is below zero |

This is what the list of ADR 0052 says of them today. No entry of the list changes.

### On a small example

A made-up company, in the conversation on total debt. Amounts are as the report states them.

| # | Lines the answer reads | Sign in the answer | Total debt | Code today | Code after |
|---|---|---|---|---|---|
| 1 | Long-term debt 100, short-term borrowings 20 | `+`, `+` | 120 | Kept | Kept |
| 2 | Long-term debt, stated as 100 below zero | `+` | 100 below zero | Kept, and written below zero | Refused: total debt cannot be below zero |
| 3 | Long-term debt 100, short-term borrowings stated as 20 below zero | `+`, `+` | 80 | Kept, with no question | A doubt on short-term borrowings |
| 4 | The same, after the agent turned the sign for those days | `+`, `-` | 120 | Kept | Kept, once the agent has said why |
| 5 | Long-term debt 100, a discount stated as 10 below zero | `+`, `-` | 110, where 90 is right | Kept, with no question | A doubt on the discount |

And in the conversation on equity: total equity stated as 50 below zero is kept as it is, today and after.

Rows 4 and 5 are why the doubt does not go by the sign in the answer. In row 4 taking the line away mends it. In row 5 it counts a deduction as more debt. Code cannot tell the two apart, and the agent can, from the page.

### The figures not built yet

The kind of a figure is decided when the figure is planned, starting from the list of ADR 0052. Of the figures the screen reads (`docs/metric-inputs.md`) and the second trial has not built:

| The list today | Figures |
|---|---|
| Cannot be below zero | Cost of revenue, interest expense, depreciation and amortisation, capital expenditure, purchases of intangibles, dividends paid, share repurchases, share issuance, current assets, goodwill, other intangible assets, current liabilities, long-term debt, finance and operating lease liabilities, total liabilities, preferred stock; and short-term investments and long-term marketable securities, which the second trial reads inside cash |
| Can be below zero | Revenue, gross profit, earnings before interest and tax, interest income, net interest expense, non-operating income, net income and the parent's part of it, operating cash flow, stock-based compensation, the working capital added, total assets, the parent's equity, minority interest, temporary equity, liabilities and equity |
| Not on it: no amount of money | The three share counts |

Five of the second row are not on the list although by their meaning none is below zero: revenue, interest income, stock-based compensation, total assets, and liabilities and equity. Whether each joins the list is not decided here.

## The phases and their status

Each phase gets its own plan when the author asks for it. Nothing is committed without the author's word.

| # | Phase | Ends with | Status |
|---|---|---|---|
| 1 | This record | The decisions, the measures and the phases written down | Done on 2026-12-30 |
| 2 | The code | A figure's description says its kind from the list of ADR 0052; an answer that gives a figure of the first kind below zero is refused; the doubt on a line stated below zero, with its words; the sign a line is read with is told for a day's lines too, as it is for a period's. Tested on a scripted model and on made-up amounts, with no request | Done on 2026-12-30: `FigureSpec.never_below_zero`; the refusal `below_zero` and the doubt `below:<line>` in `pyvalue.poc2.doubts`, raised by `judgement.doubts_of`; `reading.weight_of` and `reading.written_lines`, which the view of an answer and a run's files write a day's lines with. Built for a figure of a day: no figure of a period built so far cannot be below zero, so decision 3 is not built for a period. A line the answer takes away was written with a plus in the files of a day and in the view shown to the agent, and is written with its minus now. McDonald's saved answer on cash, replayed with no request, has the doubt and is not kept. No words of a figure changed. What was built is in `docs/poc2.md`, "A figure that cannot be below zero". 2,840 tests |
| 3 | Checked with no request | Every saved answer judged again: which are refused, which have the new doubt, and that every other verdict is the same | Done on 2026-12-30, with no request: the 906 saved answers on a figure, of 51 runs, judged by the code before phase 2 and by today's, and what a run would write compared byte for byte. 878 are the same in every file and 18 are not in today's form by both. None is refused for a figure below zero. Six have the new doubt and are no longer kept: McDonald's on cash, in each of the six runs that asked it; in every one the agent had taken the line away. Four more differ only in a minus written where a plus stood: HP and Sempra on cash, which take a restricted amount stated above zero away, and McDonald's on equity in an older run. Nothing else differs. The tables are in `docs/poc2.md`, "Checked with no request" under "A figure that cannot be below zero" |

No run is planned for this record. By its measure one saved answer gets the doubt, McDonald's on cash, and that company is asked again at the next run of cash. Phase 3 found the same answer in each of the six runs that asked McDonald's for cash. McDonald's was asked again on 2026-12-30, on the author's word, by repeating the run `cash-4`: seven requests, USD 0.02, the same lines, kept with a reason under the doubt, and the same cash on every day. Asking McDonald's again on total debt cost 12 cents on 2026-12-30 (ADR 0151).

## How it is measured

| Measure | Against |
|---|---|
| Days and periods kept below zero in a figure that cannot be | None |
| Saved answers refused, and saved answers with the new doubt | This record's measure: none refused, McDonald's on cash doubted |
| Every other saved answer | The same verdict and the same words from code as before |

## Consequences

- **A debt or cash below zero can no longer be written to a run's file.**
- **A line stated below zero no longer passes unseen where the figure stays above zero.** That is the case the sample has, and the agent found it without being asked. An agent that does not is now asked.
- **The agent's reason for a turned sign is written down** with the run's doubts, where a person can read it.
- **A line that is rightly below zero and rightly added costs a reason.** A fair-value adjustment of a debt can be such a line. None is in the saved answers.
- **McDonald's saved answer on cash is not kept as it stands** until the company is asked again.

## Not fixed by this

- A wrong sign in a figure that can be below zero, where no check of the figure's own finds it. A profit a report states as a loss of the same size would pass this rule.
- A number quoted from a page is one amount for the whole day. Decision 3 holds for it. Decision 5 does not: its numbers are not lines a report states.

## Not decided here

- The kind of each figure not built yet, and whether the five named above join the list.
- What a quarter that is worked out below zero means for a figure of a period that cannot be below zero, such as capital expenditure: a year less its first nine months. The first trial's load leaves such an amount unused and returns it (ADR 0064, ADR 0098), and the second trial does not read what it returns. None of the three figures of a period built so far is of that kind. It is decided when the first such figure is planned.

## Alternatives considered

| Alternative | Why not |
|---|---|
| A field for the kind on each figure's description | The list of ADR 0052 holds the same fact already. Two places can come to disagree |
| Code turns an amount below zero into the same amount above zero | It would keep a wrong line with no word. Row 5 of the example is such a line |
| Code leaves the day out and asks nothing | The agent can mend the day, as it did at McDonald's |
| A check of the figure alone, and none of its lines | Rows 3 and 5 of the example, and the two days at McDonald's, stay above zero |
| A doubt only for a line the answer adds | Row 5: a deduction stated below zero and taken away is added |
| The rule told in the words of each figure | Every version goes up and every company is asked again, for a case found on 2 of 2,567 days. The doubt says it when it arises |
