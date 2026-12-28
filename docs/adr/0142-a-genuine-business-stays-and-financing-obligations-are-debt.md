# ADR 0142: In the second trial a company with a genuine business stays, and financing obligations are debt

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-28
- **Decided by**: The author, on 2026-12-28: decisions 1 to 4. How they are put in words to the model, and what is listed under "Claude's reading", are Claude's and not yet looked at one by one.
- Changes [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md), decision 3: a company with a large lending arm, or with large stakes in others, is no longer left out for that. A lender or an insurer still is.
- Changes [ADR 0141](0141-the-second-trial-reads-total-debt-asked-directly-on-a-shorter-exchange.md): what total debt is, by one kind of borrowing. Its other decisions stand.
- Goes with: ADR 0048 (whether leases are debt, which stays open), ADR 0110 (debt is all the company owes on the day).

## Context

The runs on total debt left two questions (`docs/poc2.md`). The agent left Caterpillar out in three runs of three for its lending arm, and Sempra in two of three for its stake in Oncor, since nothing told it how large is too large. And Amazon's "financing obligations" on buildings, 8,158 million at the end of 2025, were not counted. The author answered:

> "Caterpillar should stay, Amazon's financial obligations should count as debt."

Claude proposed a limit of a third of total assets, worked out by code. It would have kept Caterpillar and left out Ford and Deere. The author decided otherwise:

> "For companies like caterpillar, ford, deere, i.e. the company geniuenly manufactures something, we should keep the company even the gates are not meaningful. Agent should decide on this."

And, asked whether Sempra stays on the same reasoning: "yes, go ahead, and keep Sempra".

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **A company that genuinely makes something stays in the screen**, also where a large lending arm makes its invested capital, and the gates that read it, say little | The author |
| 2 | **The agent decides whether it does**, from how the company describes its business. There is no size limit, and code checks none | The author |
| 3 | **A company that runs a real business of its own stays also beside a large stake in another**, as Sempra does | The author, for Sempra |
| 4 | **Financing obligations are debt**, at every company | The author, for Amazon |

| Company | What it does | Before | Now |
|---|---|---|---|
| Caterpillar, Deere, Ford | Makes machines or cars; its arm lends to the buyers | Left out | Stays |
| Sempra | Runs gas and electric networks; holds a stake in Oncor | Left out in two runs of three | Stays |
| Northern Trust, Charles Schwab | A bank; a broker with a bank | Left out | Left out |

A company that stays keeps its kind, `lending_arm` or `large_stakes`, and the agent's reason. Whoever reads the shortlist sees by it that the gates on invested capital say little there.

### What a financing obligation is

A company has a building built for it, or sells one and goes on using it, and pays by the month. Where the accounting rules see the company as the owner, no lease is recorded: the building is its asset, and what it still has to pay is a loan in all but name. Amazon calls it a financing obligation and prints it in a note only; the money stands inside "Accrued expenses and other" and "Other long-term liabilities".

| Line of a made-up company | 2025 | Total debt |
|---|---|---|
| Long-term debt | 100 | Yes |
| Financing obligations, in a note | 12 | Yes, from now on |
| Finance lease liabilities, in a note | 20 | No |
| **Total debt** | **112** | |

### Claude's reading

| Point | Reading | Why |
|---|---|---|
| "Genuinely manufactures something" | Makes, builds, extracts, supplies or sells goods or services of its own | Sempra makes nothing in the strict sense. A retailer with a lending arm would be judged the same way |
| A company whose own business is small beside its stakes, or which earns its living by lending | May be left out, or is a lender | That is what is left of the kind `large_stakes`, and of the difference between a maker with an arm and a lender |
| Client money inside the cash line | As before: left out only where the sum clearly misleads | Not asked |
| Amazon before 2019 | Its "finance lease obligations" count: 1,835 million at the end of 2015 | The same buildings under an older name. The reports say of them that Amazon "continue[s] to be the deemed owner"; its leases proper were called capital leases. Without them the debt would jump in 2020 by a change of name |
| Amazon from March 2019 to September 2020, and March 2021 | Left without them | Those reports print only the payments to come, interest included, which are not what is owed |
| Buildings still being built ("construction liabilities") | Not counted | The obligation starts when the company moves in |
| Short-term debt | Its words are unchanged | No gate reads it (ADR 0141, decision 2). Total debt can still not be below it |

## How it is built

- The words on the kind of company are version 5, those on total debt version 2. Both conversations are asked again at every company, since a saved answer is named by its version.
- The opening on total debt also lists the lines of notes named a financing obligation (`can_be_total_debt`). The payments to come are not listed.
- Code goes on checking what ADR 0139 has it check: that an ordinary company is not left out, that a lender is, and the evidence. It does not check the author's rule on makers: the agent decides.
- The readings held against the runs follow the decisions. Amazon's five days of total debt are worked out again from the same pages; Deere and Ford stay; Caterpillar and Sempra are added to the kinds. The pages of all 90 readings were searched for financing obligations, failed sales and build-to-suit buildings: Kroger's and Sempra's are inside debt lines already read whole, and no other company owes any.

These changed readings are no longer blind: the reader had seen the runs. They say whether the agent follows the rule, not whether the rule is right.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done |
| 2 | The words, the list of the opening, the tests | Done on 2026-12-28 |
| 3 | The readings of Amazon and of the kinds | Done on 2026-12-28 |
| 4 | One run of the 18 companies, recorded in `docs/poc2.md` | Done on 2026-12-28: `stays-1`, USD 2.24. All 18 kinds are as decided, and 88 of 90 readings of total debt agree |

## Consequences

- Of the 18 companies, 16 now reach the gates and two are left out.
- A maker with a large lending arm will mostly fail the gates on return on capital and on debt, or pass them for no good reason. The kind says so; no gate reads the kind.
- The first trial and the screen it ran are not touched.

## Not decided here

- Whether lease liabilities count as debt (ADR 0048).
- Whether the gates should read a maker without its lending arm.
