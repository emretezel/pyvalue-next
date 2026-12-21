# ADR 0084: Asset managers come back to the universe

- Status: Accepted. The author agreed on 2026-12-21, and approved the plan the same day.
- Date: 2026-12-21
- Changes ADR 0082 in two points:
  - Of the businesses it took out, asset managers come back, except the four that carry a life insurer.
  - Its fifth decision no longer holds for Ares, Blackstone and Carlyle, which rejoin the trial.
- What stays: its other rows, its evidence and its list of companies otherwise, and ADR 0039's order of evidence.
- Follows from ADR 0083.

## Context

ADR 0082 took custody banks, investment banks, brokers and asset managers out of the universe, for three reasons:

| Reason | Where it stands now |
|---|---|
| No gross profit, so gates 3 and 4 could never be worked out | Settled by ADR 0083: where the agent answers that a company prints no gross profit, the two gates read its operating margin |
| No current assets, so the owner-earnings gates 12 and 14 cannot be worked out | Still open, for these companies and for home builders, Berkshire and Tradeweb alike |
| Operating profit wrong for a business whose income is interest: Northern Trust's EBIT was −71.5 million for 2025 beside a pretax income of about 2.3 billion | Holds for a bank, and not for an asset manager |

The four companies that left the trial were checked again on 2026-12-21. Each was read with its newest answers of the agent per figure (the runs `wider-37`, `cost-meaning-a` and `ebit-line`), under the code of ADR 0083:

| Company | Gates that can be worked out | EBIT, last 12 months | Pretax income, last 12 months | Still open |
|---|---|---|---|---|
| Northern Trust | 11 of 13 | 553 million | 3,196 million | Gates 12 and 14: no current assets |
| Blackstone | 11 of 13 | 8,216 | 8,151 | Gates 12 and 14 |
| Carlyle | 11 of 13 | 402 | 480 | Gates 12 and 14 |
| Ares | 10 of 13 | 1,323 | 1,147 | Gates 12 and 14; depreciation for the newest period, a question for the agent |

For an asset manager, operating profit and pretax income agree, so the gates that read operating profit read its business. For a bank they do not. Northern Trust's operating profit is a sixth of its pretax income, because interest is its business: its gates can be worked out, and their verdicts would be wrong.

Asked whether Northern Trust, Blackstone and Carlyle should come back, the author was shown the table above. The proposal was to keep Northern Trust and the brokers out and to bring back the pure asset managers. The author answered "yes".

## Decision

| # | Decision |
|---|---|
| 1 | **Asset managers come back to the universe**: the 12 that ADR 0082 took out and that carry no insurer, listed below. Their rows of `excluded.csv` are deleted |
| 2 | **An asset manager that carries a life insurer stays out**, by ADR 0039's rule for insurers: Apollo Global Management (Athene), KKR (Global Atlantic), Ameriprise Financial (RiverSource) and M&G. Their rows stay, with ADR 0082's evidence |
| 3 | **Custody banks, investment banks and brokers stay out**, as ADR 0082 has them: their income is interest and their balance sheet is their business |
| 4 | **Ares, Blackstone and Carlyle rejoin the trial.** They were drawn for it (ADR 0077) and left only because they left the universe. The trial goes on with 36 companies. Northern Trust stays out of both |

ADR 0039's list of businesses, as ADR 0082 left it, becomes:

| Out | In |
|---|---|
| Banks, large and regional | Exchanges and financial data |
| Insurers of every kind, and asset managers that carry one | Payment processors |
| Consumer finance | Insurance brokers |
| Mortgage finance, thrifts | Holding companies and diversified financial services |
| Specialised finance, such as leasing | **Asset managers** |
| Custody banks | |
| Investment banks and brokers | |

### The companies that come back (12)

| ISIN | Company |
|---|---|
| US03990B1017 | Ares Management |
| US09290D1019 | BlackRock |
| US09260D1072 | Blackstone |
| CA1130041058 | Brookfield Asset Management |
| US14316J1088 | The Carlyle Group |
| FR0004125920 | Amundi |
| JE00BRX98089 | CVC Capital Partners |
| SE0012853455 | EQT AB |
| CA4495861060 | IGM Financial |
| CH0024608827 | Partners Group |
| GB00BP9LHF23 | Schroders |
| US74144T1088 | T. Rowe Price |

The universe goes from 1,043 companies to 1,055.

## Why

- **The author decided it**, on 2026-12-21.
- **ADR 0082's reasons no longer hold for an asset manager.** Gross margin is read by ADR 0083's rule, and its operating profit is its business's.
- **They still hold for a bank or a broker**, whose operating profit leaves out the interest it lives on. Its verdicts would be wrong, and a wrong verdict is worse than an open gate (ADR 0082).
- **An insurer is out by ADR 0039**, whoever owns it. Apollo's statements are mostly Athene's, and KKR's consolidate Global Atlantic.
- **The trial is a draw.** Putting the three back restores the sample of ADR 0077, less the one company that is still out.

## Consequences

- **The universe has 1,055 companies.** `excluded.csv` loses 12 rows, and the database is rebuilt (ADR 0013); the database before it is set aside as `data/pyvalue-before-adr-0084.db`. Their filings were never deleted (ADR 0082), so nothing is downloaded.
- **The trial has 36 companies.** `DRAWN` in `poc/filings.py` takes back the three, and the download saves their pages again on every run, as it does for the trial's other companies. With their newest answers, each has gates 12 and 14 open.
- **`docs/qarp-screen.md`** no longer counts asset managers among the financial companies the screen is not for.

## Not decided here

- Working capital where a balance sheet prints no split between current and non-current. It keeps gates 12 and 14 open for the asset managers, home builders (Lennar, NVR, PulteGroup), Berkshire Hathaway and Tradeweb.
- The investment holding companies of ADR 0082.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Bring back Northern Trust too | Its operating profit is a sixth of its pretax income: the gates would give it wrong verdicts |
| Bring back every asset manager, those with a life insurer included | ADR 0039 keeps insurers out, and Apollo's and KKR's statements are largely their insurers' |
| Keep the asset managers out until working capital is decided | 11 of 13 gates can be worked out now. The two left open are the same as for home builders, which are in |
