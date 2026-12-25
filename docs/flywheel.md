# The flywheel

- Status: **A working guide, saved at the author's request on 2026-12-20.** It is not a decision record: a step that is not built yet gets its own plan and record.
- How one turn of the work goes, from the saved reports to a change that makes the next turn better.

## The loop

```mermaid
flowchart TD
    load[Load] --> check[Check]
    check --> agent[Agent repairs what the check raised]
    agent --> again[Check again]
    again --> metrics[Metrics]
    metrics --> screen[Screen]
    metrics -. an absurd value is a case .-> agent
    screen --> sample[Read a sample against the pages]
    sample --> change[Change the mapping, a check or the prompt]
    change --> load
```

## The four rules of a turn

**1. An outside measure every turn.** The checks see only what they ask about: a figure that is there, plausible and wrong is not raised. So each turn a sample of figures is read against the pages the companies filed, and two numbers are kept:

| Number | What it says |
|---|---|
| Gates that can be worked out | How much the screen can read |
| Sampled figures within 5% of the page | How much of it is right |

**2. The screen says where to sample.** The errors that matter are the ones that flip a gate.

| Read against the pages | Why |
|---|---|
| Every company on the shortlist | A wrong figure may have let it in |
| Every company that fails by one gate | A wrong figure may have kept it out |
| A random handful of the rest | To find what neither of the two shows |

**3. A fixed rule for where a fix goes.**

| What was found | Where the fix goes |
|---|---|
| Wrong at many companies | A mapping row or a load rule |
| Wrong at one company | The agent's row |
| Wrong, and nothing raised it | A new check first, then one of the two above |
| Raised, and the agent answered wrongly | The prompt or a tool |

Every wrong figure the sample finds also ends as a check or a regression test: the single fix does not carry to the next company, the check does.

**4. A diff every turn.** The figures before a change are compared with the figures after it. Each amount that moved is explained by the change, or it is a regression. Saved answers of the agent are not asked again, so only the cases that changed cost money.

## Metrics feed the checks

A metric with an absurd value, such as a margin over 100% or a return that is ten times last year's, is a problem like any other: it becomes a case for the agent.

## When to stop, and when to widen

A source is good enough when a turn no longer changes the shortlist. Then the loop is widened, each time with a fresh sample that nothing was tuned on:

7 companies → about 30 → every US company → the next source.

## What is built today

Load, check, agent and check again, on the proof of concept's seven companies (`docs/poc-agent.md`). Since 2026-12-20 the loop is at its second size: 30 more US companies, drawn and not picked, with a sample of their figures read against the pages (ADR 0077). Its first turn ended on 2026-12-21 with 318 of the 30 companies' 390 gates and 353 of 365 sampled amounts within 5%; the sample was drawn and marked by one-off scripts. On 2026-12-23 load, check and agent ran at the third size, the 407 US companies (ADR 0090, ADR 0091): 4,763 of 5,291 gates can be worked out, and 4,615 of the 4,771 gates of the 367 companies that are not young. No sample of that run has been read against the pages, so the second number of rule 1 is missing for this size, and nothing was changed for what the run shows. The same day the most common reason for an open gate was mended (ADR 0092, ADR 0093, ADR 0094), and with it the second: 4,847 of 5,291 gates, and 4,699 of the 4,771. For that turn the diff of rule 4 was made by one-off scripts: every gate and every amount of the 407 before and after, with no gate lost. A second turn the same day took up the 72 gates still open at the companies that are not young (ADR 0095 to ADR 0101): 4,960 of 5,291 gates, and all 4,771 of the 367. Its diff, again by one-off scripts, found three errors of the rules' first forms before anything was kept, and its sample was the first at this size: 38 amounts of the turn's own answers read by three blind readers, 35 within 5% (`docs/readings/poc-open-gates-40.csv`). A third turn the same day took up the finding that turn left, a gross profit made with one or two lines of a company's costs (ADR 0102, ADR 0103). Its diff showed 245 amounts moved, all of cost of revenue and gross profit, no gate lost, and gate 3 turned from pass to fail at 12 companies. Its sample, 28 readings of cost of revenue by two blind readers (`docs/readings/poc-small-cost-28.csv`), agreed with 19 after the first run, changed the prompt, and agrees with 20 after the second; what still differs is the reading of a utility and of two other statements, which a person has to decide. A fourth turn, on 2026-12-23 and 2026-12-24, took up the figures the three samples had found wrong with nothing raising them (ADR 0104 to ADR 0109): each became a check or a wider one, by rule 3, and the agent was asked the 259 cases they raised. Its diff showed 468 amounts moved, 568 gone and 78 new, the gates of the companies that are not young all still worked out, and gate 3 turned from pass to fail at 27 companies. Its first sample, 46 readings of those figures by blind readers (`docs/readings/poc-wrong-figures-46.csv`), agreed with 37 after the main run, changed the prompt three times, one refusal and one rule of the load, and agrees with all 46 at the end. The same turn read the first random sample of the whole run, 60 figures at 60 companies drawn by a fixed seed (`docs/readings/poc-full-run-60.csv`): 59 agree with the pages, one is a judgement on debt held for sale, and the one figure it found wrong, a line of amortisation beside the one the mapping read, became a check that mended 29 more. So the second number of rule 1 exists for this size: 59 of 60. A fifth turn, on 2026-12-24, took up what was left (ADR 0110 to ADR 0113): the one figure of the random sample that differed, debt inside liabilities held for sale, became a doubt; the two figures of the list that had stayed, a line tagged only for a part and the twelve months after a spin-off, became a narrow case of a doubt and a rule on which reports are read. Its samples are three (`docs/readings/poc-older-years-100.csv`, `poc-debt-lines-37.csv`, `poc-one-basis-12.csv`). A second random sample, 100 companies with one figure each for an older fiscal year drawn by a fixed seed, agrees on 97 amounts outright and on the other three by the reading the reader named second or by the same amount under the net line's name. Every debt total the turn moved was read: 31 of 35 agreed, the four that did not were one row of the agent that went on to days nobody had asked about, and that became a refusal in code and one more check. The second number of rule 1 at this size is now 59 of 60 for the newest year and 100 of 100 for older years. Four questions the turn could not answer by itself were put to the author the same day, each with its figures, and each answer is a record: a company between a spin-off and its next yearly report has no gate worked out (ADR 0114), a group like Berkshire Hathaway is read by its operating margin (ADR 0115), Liberty Media's tracking share is left out (ADR 0116), and Evergy is read under its predecessor's number too. A third sample then read one figure at each of the 150 companies no sample had reached (`docs/readings/poc-third-sample-150.csv`): 146 agree outright, four are the same amount under another name or a year a newer report restates, and one was wrong, Carvana's working capital, which a tag that begins as a change does had made -1,720 where the page has 480. The same shape was looked for everywhere, found PayPal's working capital 36 billion too high, and became three words the load leaves out and a doubt (ADR 0118). So every US company that is not young has had a figure read against its pages. Over the three random samples, 310 readings, three figures were wrong: CME Group's depreciation, Sempra's debt and Carvana's working capital. Each was mended by a check that found more of its kind, and every other difference was the reading's, the same amount under another name, or a year a newer report states again. Working capital was the one figure whose reading still divided the readers: of 29 read after ADR 0118, eleven turned on whether a pension contribution or a line "other" belongs to it. The author settled both (ADR 0119): no pension line, and the lines of the statement's own section. The first run under that rule mended 32 of 86 figures and spoiled nine, which only the reading of all 86 showed: the agent could not see where a section ends, because the page reader dropped the page's indentation. The reader keeps it now, the companies were asked again, and 80 of the 86 agreed with a blind reader, 72 outright. The six that did not were said to be on pages that set no line in. They were not: most filed pages give a cell's padding for all four sides at once, and the page reader looked for the left side alone. So the agent and the readers had both read those pages without their layout, and where they agreed they could both be wrong. With the padding read, code reads the section off the page itself and the check goes by it (ADR 0121): it raised about 290 company-years at 51 companies, the agent mended them, and of 53 figures read again 51 agree outright and none differs. The lesson is the one of finding 53 turned round: agreement between an agent and a reader proves little where both see through the same tool. A reading of the 46 companies no page held then found the rest (ADR 0122): fiscal 2016, stated by reports without tags in the page; "right as loaded" given before the layout could be seen; and statements with no heading over their changes, where no check asked anything and Arthur J. Gallagher's working capital of 2024 was 322 million for -41. Each became a check, and 41 of the 46 agree outright. The author then settled the two questions this left. Income taxes are never working capital (ADR 0123): the line was 1,579 million of RTX's figure in 2017 and 8,028 million of Abbott's in 2024. And after a run each moved figure that no check holds against the page is read again (ADR 0124). The first use of that rule read 67 company-years and found one more line, CBRE's remainder named only "other", which became a check of its own (ADR 0125): 66 of the 67 agree. The other 224 company-years no page holds were then read too, every one, and found five more causes (ADR 0126): a company's own total under a name the load did not know, two kinds of lending and investing, a remainder named "other" on a page that sets nothing in, and income taxes inside the one line some statements print. 191 of those readings agreed outright; of the 34 that did not, 27 turned on a line the reader named as doubtful, and seven on lines beside Darden's own total. Those were questions of what the figure means, and the author answered them: the total alone, income taxes and lending out of a one-line total, a fresh start's two periods together (ADR 0127, ADR 0128). After that 202 agree outright, and every one of the 23 that do not is a reading the author has decided against or the company's own layout. The metrics, the screen, the sampling by the screen and the diff of a turn are not built.
