# ADR 0135: Lending under names the words did not reach is left out too

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. It carries the author's rule of ADR 0119, that a maker's financing of its customers is lending and never working capital, to names its words did not reach.
- Refines ADR 0119 and ADR 0128.

## Context

ADR 0133 and ADR 0134 each found a kind of line the author's rules leave out, counted because the words that tell the kind did not name it. So every change line the 406 companies' cash-flow statements print under a tag the figure may count was listed with the page's name for it, and the names that speak of lending, investments, restricted cash or non-cash items were read: 201 lines. Lending stood among them under five companies' own tags and one page's name:

| Company | The line | Example | Was | Is |
|---|---|---|---|---|
| HP | "Net investment in leases": the equipment it leases to its customers | fiscal 2024 | 425 | 260 |
| Gen Digital | "Instacash Advances held for sale, net" | fiscal 2026 | 551 | 346 |
| PACCAR | "Sales-type finance leases and dealer direct loans on new trucks" | 2016 | -490 | -374 |
| Rollins | "Financing receivables", later "Financed receivables", under a standard tag for other receivables | 2023 | 28.1 | 12.3 |
| Toast | Merchant cash advances made and repaid | 2020 | 28 | 37 |

HP's row of the agent named the line beside six others, one of them a remainder under the tag that also stands for one line of every change. The load took that for a row that takes lending out of one line (ADR 0128) and kept the term.

## Decision

| # | Decision |
|---|---|
| 1 | **A net investment in leases, dealer loans, cash advances made, and loans held for investment are lending**, left out by the tag's words (`NetInvestmentInLeases`, `DealerDirectLoan`, `AdvancesHeldForSale`, `MerchantCashAdvance`, `LoansHeldForInvestment`) |
| 2 | **A line the page names lending and nothing else is never working capital**, whatever its tag: "Financing receivables", "Financed receivables", "Net investment in leases". The check raises it and the agent takes it out, as with a line the page names income taxes (ADR 0123) |
| 3 | **A name that joins lending with another balance stays counted**: IBM's "Receivables (including financing receivables)", Deere's "Trade, notes and financing receivables related to sales", Coinbase's "Accounts and loans receivable" |
| 4 | **A row takes lending out of one line only where it reads that line and no other line that counts**; beside other lines a lending term is passed over, as every line the meaning leaves out |

## Alternatives considered

- **Leave Rollins' line counted.** Rejected: it is what its customers owe on the plans Rollins finances, which the author's rule names.
- **Take the lending out of IBM's line by the amounts its discussion gives.** Not done: they are rounded to a tenth of a billion and no tagged line states them.

## Consequences

- **28 amounts of working capital added moved at six companies**, 25 yearly and three of the newest twelve months (`data/poc/all-us-adr-0135/` against `all-us-adr-0134/`): Rollins 10 years, HP 7, PACCAR 4, Toast 2, Block 1, Gen Digital 1. Lennar's loans held for investment stand in a year no gate reads and moved nothing. 21 of the years are among the ten a gate reads. No gate's readiness changed: 4,942 of 5,278, and 18 doubts asked.
- **Rollins' line stood under a standard tag**, so the check raised it and the agent took it out (runs `issue-4-ai` and `issue-4-aj`: two cases, both kept, USD 0.06; the ledger stands at USD 47.39 of 60). The second run followed the page's later name for the line, "Financed receivables", which the first words missed.
- **Five of the moved years were read by a blind reader** (`docs/readings/poc-working-capital-lending-names-5.csv`): HP's 2021 and 2024, Rollins' 2019 and 2023 and Gen Digital's 2026 agree outright.
- **The other names of the list are what the rules count or already leave out.** Margin deposits, collateral and derivative lines at utilities stand in their sections and are counted, as a reader counts them. Two kinds are left for the author: the receivable a company books for receivables it sold, at Archer-Daniels-Midland from 2016 to 2020 and at Exelon in 2020, and the lending inside IBM's receivables line.
