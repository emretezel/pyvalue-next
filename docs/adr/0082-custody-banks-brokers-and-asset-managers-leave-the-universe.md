# ADR 0082: Custody banks, investment banks, brokers and asset managers leave the universe

- Status: Accepted. The author agreed the rule on 2026-12-21, and the same day approved the list below and the trial's change: "yes approve and exclude from 37 sample as well". Built the same day: 35 rows of `excluded.csv`, the database rebuilt with 1,043 companies, the trial at 33.
- Date: 2026-12-21
- Changes ADR 0039 in one point: of the businesses its list keeps in, asset managers, custody banks, investment banks and brokers go out. Its other rows stand, and so does its order of evidence.
- Settles finding 13 of `docs/poc-agent.md`, "For the author".

## Context

The trial of ADR 0077 left 15 gates open in four companies that are neither young nor badly read: Northern Trust, Blackstone, Carlyle and Ares. All four are profitable. Their statements have another shape than the screen is built for:

| What the screen reads | What these companies print |
|---|---|
| Gross profit (gates 3 and 4) | No cost of what is sold. A bank's cost is interest; an asset manager's is its people |
| Current assets and current liabilities (gates 12 and 14, through working capital) | A balance sheet with no current and non-current split: cash, receivables, investments, loans, deposits. At Blackstone, Carlyle and Ares the assets of the funds they consolidate swamp the rest |
| Operating profit, as EBIT where no operating line is printed | For a bank, interest is the business. Northern Trust's EBIT for 2025 is −71.5 million beside a pretax income of about 2.3 billion, so the gates that read it can be worked out and give a wrong verdict |

ADR 0039 already keeps banks, insurers and other lenders out because the QARP metrics mean nothing for a business whose raw material is borrowed money. A custody bank or a broker is that kind of business, and the Bank of New York Mellon is already out on the author's word (ADR 0044) while Northern Trust and State Street are in. An asset manager is not a lender, but its statements cannot be read by the gates either.

On 2026-12-21 the author was shown the choice between reading these companies another way (pretax margin for gross margin, no working capital, pretax income for a bank's operating profit) and leaving them out, and chose to leave them out: "yes, in the future we can come up with a new screener for financials."

## Decision

| # | Decision |
|---|---|
| 1 | Custody banks, investment banks and brokers, and asset managers leave the universe, each as a row of `excluded.csv`, like the banks of ADR 0039 |
| 2 | Who counts is decided by business, as in ADR 0039. The evidence for a row is, in this order: the industry the company's regulator states for it (the SEC's industry code, EDINET's industry), otherwise how the company's own annual report describes its business |
| 3 | Exchanges and financial data, payment processors, insurance brokers and holding companies stay, as ADR 0039 has them |
| 4 | A later screen for financial companies is a decision of its own. Nothing is collected for them until then |
| 5 | The trial of ADR 0077 loses the four companies that leave the universe: Northern Trust, Blackstone, Carlyle and Ares. It goes on with 33. Their saved files and the runs that read them stay on disk |

ADR 0039's list of businesses becomes:

| Out | In |
|---|---|
| Banks, large and regional | Exchanges and financial data |
| Insurers of every kind | Payment processors |
| Consumer finance | Insurance brokers |
| Mortgage finance, thrifts | Holding companies and diversified financial services |
| Specialised finance, such as leasing | |
| **Custody banks** | |
| **Investment banks and brokers** | |
| **Asset managers** | |

### The companies

Read from the names of the 1,078 companies and what each is known to do, and approved by the author on 2026-12-21. Each row of `excluded.csv` names its evidence: for the 21 companies that file with the SEC, the SEC's industry code in the header of one of their filings (6022 State Commercial Banks, 6211 Security Brokers, 6200 Security & Commodity Brokers, 6282 Investment Advice, 6141 Personal Credit Institutions), four of them read from zips already saved and 17 asked of `www.sec.gov`; for the three Japanese companies that do not, EDINET's industry from its list of filers, 証券、商品先物取引業 (securities and commodity futures); and for the others the company's own description of its business, in its annual report or its results.

**Custody banks (2)**

| ISIN | Company |
|---|---|
| US6658591044 | Northern Trust |
| US8574771031 | State Street |

**Investment banks and brokers (12)**

| ISIN | Company | Note |
|---|---|---|
| US38141G1040 | Goldman Sachs | |
| US6174464486 | Morgan Stanley | |
| US8085131055 | Charles Schwab | Also a bank |
| US7547301090 | Raymond James | |
| US50212V1008 | LPL Financial | |
| US45841N1072 | Interactive Brokers | |
| US7707001027 | Robinhood | |
| US36118L1061 | Futu Holdings | Its 20-F prints current assets and a cost of revenue; out by its business |
| JP3762600009 | Nomura Holdings | |
| JP3502200003 | Daiwa Securities Group | |
| JP3436120004 | SBI Holdings | Online broker, with a bank and an asset manager |
| AU000000MQG1 | Macquarie Group | Investment bank, with a bank |

**Asset managers (16)**

| ISIN | Company | Note |
|---|---|---|
| US03076C1062 | Ameriprise Financial | With a life insurer |
| FR0004125920 | Amundi | |
| US03769M1062 | Apollo Global Management | With a life insurer, Athene |
| US03990B1017 | Ares Management | |
| US09290D1019 | BlackRock | |
| US09260D1072 | Blackstone | |
| CA1130041058 | Brookfield Asset Management | |
| US14316J1088 | The Carlyle Group | |
| JE00BRX98089 | CVC Capital Partners | |
| SE0012853455 | EQT AB | Not EQT Corporation, the gas producer, which stays |
| CA4495861060 | IGM Financial | |
| US48251W1045 | KKR | With a life insurer, Global Atlantic |
| GB00BKFB1C65 | M&G | With a life insurer |
| CH0024608827 | Partners Group | |
| GB00BP9LHF23 | Schroders | |
| US74144T1088 | T. Rowe Price | |

**Lenders and insurers that ADR 0039 already keeps out, missed in December (5)**

| ISIN | Company | Why |
|---|---|---|
| US00827B1061 | Affirm | A consumer lender: its income is the loans it makes |
| CA2861812014 | Element Fleet Management | Specialised finance: it leases and finances vehicle fleets |
| FR0013258662 | Ayvens | Specialised finance: car leasing, a subsidiary of Société Générale |
| JP3752900005 | Japan Post Holdings | The parent of Japan Post Bank and Japan Post Insurance, both already out. EDINET's industry for it is services; its consolidated statements hold the bank, of which it owned 61.5%, and the insurer, of which it owned 49.8%, in 2024 |
| CH0102484968 | Julius Baer | A private bank |

35 companies in all; the universe is 1,043.

**At the border, and kept (5)**

| ISIN | Company | Why it stays |
|---|---|---|
| US19260Q1076 | Coinbase | An exchange by its industry class; it prints current assets and an operating line |
| US8926721064 | Tradeweb Markets | An electronic marketplace, an exchange by business. It prints no current assets, so two gates will stay open |
| US1725731079 | Circle Internet Group | Its revenue is the interest on the reserves behind its stablecoin, but it prints current assets and an operating line |
| SGXE62145532 | CapitaLand Investment | A manager of property funds that also owns property, and prints a split balance sheet |
| AU000000CPU5 | Computershare | A share registry |

**Not part of this decision: investment holding companies (14).** Berkshire Hathaway, Brookfield Corporation, 3i Group, EXOR, Groep Brussel Lambert, Industrivärden, Investor, Latour, L E Lundbergföretagen, Sofina, Financière de Tubize, Porsche Automobil Holding, SoftBank Group and Washington H. Soul Pattinson. ADR 0039 keeps holding companies in. Some consolidate operating businesses and read like one; others hold only stakes, and their statements are an investment company's. They are looked at one by one when the author asks.

## Why

- **The author decided it** on 2026-12-21: "yes, in the future we can come up with a new screener for financials", and of the list and the trial: "yes approve and exclude from 37 sample as well".
- **One rule for who is in.** The screen is built for businesses that sell goods or services from plant and working capital. A company whose balance sheet is its business cannot be read by its gates, and reading it another way would mean special rules in four gates for a few dozen companies.
- **A wrong verdict is worse than an open gate.** Northern Trust's operating profit is worked out and wrong in sign; four gates read it.
- **It follows ADR 0039's reason for lenders.** A company in the universe costs requests, storage and an agent's reading. Collecting companies the only screen does not judge buys nothing.

## Consequences

- **The universe shrinks from 1,078 companies to 1,043**, and from 1,089 securities to 1,054. The fund's filing has 230 lines kept out by decision, where it had 195.
- **The database was rebuilt** (ADR 0013): the load never deletes. The database before it was set aside as `data/pyvalue-before-adr-0082.db`, and the statements were loaded again.
- **What was downloaded stays.** The SEC zips of the companies that leave stay under `data/sources/sec/filings/`; a later screen for financials starts from them.
- **The trial goes on with 33 companies.** `NEXT_THIRTY` in `poc/filings.py` loses four, and the record of the trial says so. The answer key, which holds the first seven only, does not change.
- **`docs/qarp-screen.md`** no longer needs its paragraph on a bank or an asset manager without a gross margin.
- **Each quarter's move classifies new securities by the wider list.**

## Not decided here

- The screen for financial companies, and what it reads.
- The investment holding companies listed above.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Read these companies another way: pretax margin where there is no cost of sales, no working capital where the balance sheet has no split, pretax income as a bank's operating profit | Proposed on 2026-12-21. The author chose to leave them out and build a screen for financials later |
| Keep them in the universe and let the screen skip them | Statements would be collected for companies the only screen never judges; ADR 0039 turned the same down for lenders |
| Take out only what has no gross profit and no current assets, by the shape of its statements | Shape is a symptom, not a business: Futu prints both and is a broker, Tradeweb prints neither and is a marketplace. ADR 0039 decides by business |
