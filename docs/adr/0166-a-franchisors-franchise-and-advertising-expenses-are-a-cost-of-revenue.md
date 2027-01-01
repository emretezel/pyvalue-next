# ADR 0166: A franchisor's franchise and advertising expenses are a cost of revenue

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2027-01-01
- **Decided by**: The author for decision 1, asked on 2027-01-01 on a small example, and for decision 5. The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Settles one point [ADR 0165](0165-the-second-trial-reads-cost-of-revenue.md) left open: whether a franchisor's expenses of its franchise business, and the advertising it pays from its franchisees' contributions, are a cost of revenue.
- Goes with: [ADR 0153](0153-the-second-trial-reads-revenue-the-total-the-costs-are-taken-off.md), by which the franchise fees and the advertising contributions are in the revenue; [ADR 0167](0167-the-second-trial-works-out-gates-3-and-4.md), whose gate 4 turns on it at one company.

## Context

A franchisor's income statement prints three kinds of revenue: the sales of the restaurants it runs itself, the fees its franchisees pay, and the money the franchisees pay into its advertising funds. It prints a cost against each: the restaurants' expenses, the franchise expenses, and the advertising spent from those funds. All three revenues are in the figure the trial reads as revenue (ADR 0153).

The run of cost of revenue (`cor-picked-1`, ADR 0165) read Yum! Brands' cost as its company restaurants' expenses alone. Code asked once, under `rest`, why the three franchise lines beside them are left out: "Franchise advertising and other services expense", "Franchise and license expenses" and "Franchise and property expenses". The agent answered that the first is a marketing cost and the other two a mixed cost of the franchise revenue, and code took the reason. The blind reader and the first trial count all three.

Measured on 2027-01-01, with no request:

| What | Found |
|---|---|
| Yum! Brands' gross margin of the newest twelve months | 67.35% by the run, 44.70% by the first trial's figures. Gate 3 passes either way |
| The spread of its ten yearly gross margins | 10.68 points by the run, which fails gate 4; 2.27 by the first trial's figures, which passes. Yum! Brands sold most of its restaurants to franchisees from 2016 to 2018: with the restaurants' expenses as the only cost, the margin rises as the restaurants go |
| McDonald's, the other franchisor of the 30 | Its answer names "Franchised restaurants-occupancy expenses" with the restaurants' expenses. Nothing to change |
| What a change of the figure's words costs | A saved answer's file is named by the version of the words (`pyvalue.poc2.answers.answer_file`). With new words none of the 27 saved answers is found, and every company is asked again: about USD 2.80 at the nine cents a company of ADR 0165, with the ledger at USD 49.18 of 55 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **A franchisor's expenses of its franchise business, and the advertising it pays from its franchisees' contributions, are a cost of revenue**, beside the expenses of the restaurants it runs | The author, on the example below, asked between this (47), the restaurants alone (33) and the restaurants with the advertising (43) |
| 2 | **Code refuses an answer that leaves such a line out**, under `franchise:<tag>`: the income statement prints, for the company as a whole, a line its page names after a franchise or the franchisees, which is an expense, and the answer reads a cost for the period without it. The refusal's words say the rule | Claude. ADR 0165's lesson: a doubt that asks was answered wrongly, and Yum! Brands' `rest` was. What a name can tell is refused |
| 3 | **The figure's words stay version 1.** The rule is in the check's words, which the agent is shown when it is raised, and in `docs/qarp-screen.md` | Claude. The author was told the words would get one sentence; that would ask every company again (context above). Said to the author in the plan, as a departure |
| 4 | **A line that is an income is not asked for**: franchise fees and franchise revenues, which the reports' own sums add to the profit. A period answered 'none' is not looked at: `no_cost` asks about it | Claude |
| 5 | **Yum! Brands is asked again**; every other saved answer is judged again with no request. Nothing is committed or pushed without the author's word | The author, with decision 1 and by the standing rule |

### Decision 1 on a small example

A made-up franchisor:

| Line of the income statement | Amount |
|---|---|
| Restaurant sales | 40 |
| Franchise fees | 50 |
| Advertising contributions of franchisees | 10 |
| **Revenue** | **100** |
| Restaurant expenses | 33 |
| Franchise expenses | 4 |
| Advertising spent from the contributions | 10 |
| Administration | 12 |

The cost of revenue is **47**: 33, 4 and 10. The gross margin is 53%. With the restaurants alone it is 67%, and rises with every restaurant sold to a franchisee.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2027-01-01 |
| 2 | The check `franchise:<tag>` in `pyvalue.poc2.cost_of_revenue_doubts`, tested on a made-up franchisor: the restaurants alone refused, all three lines kept | Done on 2027-01-01: `franchise_expenses_left_out`, with the name rule `cost_of_revenue.is_a_franchise_expense`; a regression test on the example above and two unit tests of the names |
| 3 | The 27 saved answers of `cor-picked-1` and `cor-drawn-1` judged again with no request: only Yum! Brands' may change | Done on 2027-01-01, with no request, on all 28 saved answers. Yum! Brands' is refused for its three franchise lines. At the other 27 every period has the amount, the lines and the state it had. McDonald's is no longer asked why it names its franchise line, three doubts fewer; Coeur Mining's is refused by the check mended after its run (ADR 0165) |
| 4 | Yum! Brands asked again, in the run `cor-1` of ADR 0167, and held against its six blind readings and the first trial's fiscal years; recorded in `docs/poc2.md` | Done on 2027-01-01: kept in four requests, USD 0.17, with all three lines named. Five of its six blind readings agree to the dollar and the sixth is a quarter inside a longer row; nine of ten fiscal years are the first trial's within 0.5%, and 2017 is 8.0% above it, where the first trial left the franchise expenses out. Its gate 4 is 2.20 points and passes, where the saved answer gave 10.68 |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author:

| What | Why |
|---|---|
| A named expense of a franchise business is not asked about under `other`, and one left out is not listed under `rest` | Code refuses an answer without the line, so it does not ask why the line is in, nor ask a second time why it is out. McDonald's saved answer loses three doubts it had answered; its amounts and its verdict are the same |
| The name rule leaves out a line named after refranchising, and one named after a tax | The sale of restaurants to franchisees is no cost of what is sold, and a state's franchise tax is no expense of a franchise business |
| The line has to be printed for the company as a whole, with a name on a page | A part's line and a note's line are the statement's line again. A franchise line stated by a part is still asked about under `other` when it is named, as Yum! Brands' continuing operations of 2016 were |

## How it is measured

| Measure | Against |
|---|---|
| The saved answers judged before and after the check | The same at every company but Yum! Brands, line for line |
| Yum! Brands' new answer, in five periods and the newest twelve months, within 5% | Its blind readings in `docs/readings/poc2-cost-of-revenue-180.csv` |
| Its fiscal years, within 0.5% | The first trial's cost of revenue, each difference explained |

## Alternatives considered

| Alternative | Why not |
|---|---|
| The restaurants' expenses alone | The author's choice went the other way: the franchise fees and the advertising contributions would stand in the revenue with no cost against them, as a lending arm's income would (ADR 0165, decision 1) |
| The restaurants' expenses with the advertising, the franchise expenses left out as partly administration | The author's choice went the other way |
| One sentence added to the figure's words, version 2 | Every saved answer would be asked again for a rule that touches two of the 30 companies, and the agent had the line in front of it and left it out with a reason: a sentence may be argued with, a refusal not |
| The doubt asks, as `rest` does | It did, and the wrong reason was kept |

## Not decided here

- Whether other pass-through revenues with their cost (a fuel surcharge, reimbursed expenses of a hotel franchisor) follow the same rule. No company of the 30 prints one apart.
