# ADR 0044: The universe load reads the iShares filing alone, and the SEDOL stays

- Status: Accepted. Built on 2026-12-06: the load and the migration in commit `fa7c73d`, the decision rows in the commit after it. The load of that day gave every count this record expected: 1,301 lines, 195 kept out by decision, 1,088 holding lines of which 618 with a SEDOL, 1,078 companies and 1,089 securities, 4 receipts kept, no case for an agent. Two things turned out other than the record first said. Of the 23 companies classed by name, 21 got a named public source and two, ORIX and Mitsubishi HC Capital, EDINET's own industry; three of the named sources (AIA, Harel, Phoenix) were seen in a search result only, and each row says so. And Phoenix Financial and Poste Italiane are border cases, each with a large part of its business outside lending and insurance; their rows say so, and they went out with the plan. One row of the table under "The adapter" no longer holds: Vanguard's saved files do not stay on disk. The author had them deleted from `data/` the same evening; they are kept in an archive on the author's backup drive.
- Date: 2026-12-06
- Supersedes: one point of ADR 0042, that `holding` loses `sedol` because "iShares' filing has neither" a SEDOL nor a ticker. ADR 0020, whose receipt check read Vanguard's own name for a security. In ADR 0016, the sponsor's own holdings file and the part of the adapter that fetched it. In ADR 0015, for now, the rule that a receipt a fund holds is paired with its listed ordinary share. In ADR 0039, one company of the count: Corebridge Financial goes out and Willis Towers Watson stays in.
- Settles: what ADR 0039 left to the change of the load: how a security added by hand is loaded and counted, and which of the old decision rows stay.

## Decision

On 2026-12-06 the author went through the four universe tables and the plan of the load, and decided:

| # | Decision | The author's words |
|---|---|---|
| 1 | `holding.sedol` stays. It is filled from the filing's own identifier of the line, where that is a valid SEDOL | "keep the sedol" |
| 2 | `holding.trading_country` and `holding.ticker` go. No country is stored, also not the issuer's | "remove trading_country, and ticker if sec filing doesn't have it" |
| 3 | The fund is read from its SEC filing alone. iShares' own holdings file is not read | Asked and confirmed |
| 4 | The four depositary receipts the fund holds stay as their company's security. None is paired with an ordinary share | "Keep the receipt" |
| 5 | Of three border cases among the lenders and insurers, Willis Towers Watson stays in. Bank of New York Mellon and Corebridge Financial are out | "keep WTW only" |
| 6 | The 47 rows of `name.csv` and the 7 rows of `ordinary_share.csv` are removed. The rows of `excluded.csv` stay, also the 458 the new fund does not meet | "remove 47 names and 7 pairings" |
| 7 | The list of lenders and insurers is not checked a second time against the SEC's industry code | "no need" |

`fund.scope` and `fund.sponsor_file_date` go as ADR 0042 says.

Approved with the plan of the load ("plan accepted"):

| # | Decision |
|---|---|
| 8 | The sponsor adapter stays, as one function that turns a filing's lines into the load's common lines. Nothing fetches a sponsor's documents any more |
| 9 | The load stops when the filing's own identifier no longer looks like a SEDOL |
| 10 | A security added by hand is loaded after the fund's lines, by the same joins, and is counted apart |
| 11 | A row of the hand-kept list that contradicts the database or another decisions file stops the load |

## Diagram

The universe tables after the change:

```mermaid
erDiagram
    company ||--o{ instrument : "issues"
    fund ||--o{ holding : "reports"
    instrument ||--o{ holding : "was loaded from"

    company {
        INTEGER company_id PK
        TEXT name "required"
        TEXT lei UK "optional, as the fund filed it"
    }
    instrument {
        INTEGER instrument_id PK
        INTEGER company_id FK "required"
        TEXT isin UK "required"
    }
    fund {
        TEXT fund_code PK
        TEXT name "required"
        TEXT sec_series_id UK "required"
        TEXT sec_filing_number UK "required, the pinned filing"
        TEXT holdings_date "required"
    }
    holding {
        TEXT fund_code PK, FK
        INTEGER line_number PK
        INTEGER instrument_id FK "required"
        TEXT isin "required, as filed"
        TEXT issuer_name "required, as filed"
        TEXT title "optional"
        TEXT lei "optional, as filed"
        TEXT cusip "optional"
        TEXT sedol "optional, from the filing's own identifier"
        TEXT asset_category "required"
        TEXT currency "required, the currency the fund holds the line in"
    }
```

`PK` is a primary key, `FK` a foreign key, `UK` a column that is unique. `company` and `instrument` are unchanged. Every column that stays keeps its type and its constraints. Every table stays strict (ADR 0043).

## The tables

### `fund`

| Column | Type | Key | Required | What happens |
|---|---|---|---|---|
| `fund_code` | TEXT | PK | yes | Stays |
| `name` | TEXT | | yes | Stays |
| `scope` | TEXT | | yes | Goes (ADR 0042) |
| `sec_series_id` | TEXT | UNIQUE | yes | Stays |
| `sec_filing_number` | TEXT | UNIQUE | yes | Stays |
| `holdings_date` | TEXT | | yes | Stays |
| `sponsor_file_date` | TEXT | | no | Goes (ADR 0042) |

### `holding`

| Column | Type | Key | Required | What happens |
|---|---|---|---|---|
| `fund_code` | TEXT | PK, FK → `fund.fund_code` | yes | Stays |
| `line_number` | INTEGER | PK | yes | Stays |
| `instrument_id` | INTEGER | FK → `instrument.instrument_id` | yes | Stays |
| `isin` | TEXT | | yes | Stays |
| `issuer_name` | TEXT | | yes | Stays |
| `title` | TEXT | | no | Stays |
| `lei` | TEXT | | no | Stays |
| `cusip` | TEXT | | no | Stays |
| `sedol` | TEXT | | no | **Stays.** Seven letters or digits, as before. It now comes from the SEC filing, not from a sponsor's file |
| `ticker` | TEXT | | no | Goes. The filing has none |
| `asset_category` | TEXT | | yes | Stays, with the same four values |
| `trading_country` | TEXT | | yes | Goes. The country the filing gives is the issuer's, and no country is stored |
| `currency` | TEXT | | yes | Stays |

## Rules

### The SEDOL

Every line of an iShares filing names its security twice: by its ISIN, and by one more identifier that the form calls "other" and iShares labels "Internal".

| Lines | What the internal identifier is |
|---|---|
| The 741 share lines not held in US dollars | Seven characters that pass the SEDOL check digit, on every line |
| 536 of the 540 share lines held in US dollars | The line's CUSIP, repeated |
| The other 4 lines held in US dollars | Seven characters that pass the SEDOL check digit |

So the rule is:

| Topic | Rule |
|---|---|
| What is stored | The internal identifier where it is a valid SEDOL; nothing otherwise |
| A valid SEDOL | Six digits or consonants, then a digit, and the check digit holds: the seven characters, weighted 1, 3, 1, 7, 3, 9, 1, sum to a multiple of ten |
| The label | Not read. iShares writes `Internal` on 1,297 lines and `INTERNAL` on 4 |
| Which identifier of a line | The line's own. A derivative line carries a second one, of its underlying security, which is not read |
| The guard | The load stops when fewer than 98 in 100 of the fund's lines in the form's two share categories that are not held in US dollars carry a valid SEDOL. A fund with no such line passes |

The guard is what makes "valid" mean "is a SEDOL". A check digit alone would let one random code in ten through. If iShares ever puts something else in the field, the load stops instead of storing it under this name.

### The adapter

ADR 0016 gave each fund company an adapter with two duties: fetch the company's own holdings file, and turn the filing's lines into the lines the load reads. The first duty is gone, because no sponsor's file is read.

| Topic | Rule |
|---|---|
| What an adapter is | One function: a fund and the lines of its filing in, the common lines out |
| The adapter for iShares | It attaches the SEDOL and runs the guard. It hands no country over |
| The common line | Loses the trading country, the ticker and the sponsor's name for the security. It keeps the SEDOL, which is a valid one or none |
| The filing reader | Reads the line's other identifier. It no longer reads the country |
| Vanguard | The adapter, the reader of Vanguard's file and its download are removed. The saved files under `data/vanguard/` stay on disk; nothing reads them |

### The receipts

| Topic | Rule |
|---|---|
| How a receipt is recognised | By the filer's label, or by wording in the filing's title and issuer name. The third source of ADR 0020, the sponsor's own name for the security, ended with Vanguard's file |
| A receipt whose company has no other line in the fund | Stays as the company's security, as ADR 0006 and the author's decision of 2026-11-26 say |
| Pairing a receipt with its ordinary share (ADR 0015) | Not done for this fund. Which line of a company is priced is settled with prices |
| The mechanism of ADR 0015 | Stays in the load. `ordinary_share.csv` ships with its header only |

The fund holds five depositary receipts by OpenFIGI's type:

| Receipt | Kind | How iShares files it | What happens |
|---|---|---|---|
| Sea | New York receipt | Labelled `ADR` | Kept |
| Futu | New York receipt | Labelled `ADR` | Kept |
| Teva | New York receipt | Labelled `ADR` | Kept. Its ordinary share is listed in Tel Aviv |
| Octave Intelligence | Swedish receipt | Labelled `DEPOSITORY RECEIPT` | Kept |
| ABN AMRO | Dutch certificate | As a common share | Out, as a bank |

### The hand-kept list

ADR 0039 decided the file `added.csv` and what a row holds. How the load treats a row:

| Topic | Rule |
|---|---|
| The columns | `isin`, `name`, `lei`, `decided_on`, `evidence`. The name is the one that is stored. An empty `lei` means the company has none |
| When it is loaded | After every line of the fund, so the fund's spelling of a company's name wins where both name the company |
| How its company is found | By the joins of ADR 0006: by the legal-entity identifier when the row has one, otherwise by exact name among the companies without one |
| What is stored | A company where none was found, and an instrument. No holding line |
| The receipt rule | Does not see the list. A hand-added security never changes what happens to a line of the fund |
| Running the load again | Changes nothing |

What stops the load, with nothing written:

| Case | Why |
|---|---|
| The fund holds the security, by its own ISIN or through a pairing | The row is no longer needed and has to be taken out (ADR 0039) |
| `excluded.csv` keeps the security out | The files contradict each other |
| `ordinary_share.csv` names it as a receipt, or `lei.csv` or `name.csv` decides on it | The row states the name and the identifier itself: one fact, one place |
| The database already holds the security under a company with another identifier, or the row's identifier belongs to another company | Company rows would have to be merged or split, which the load does not do. The file is the author's to correct, so this is not a case for an agent |

The count that tells a database needs a rebuild changes with it:

| Count | Meaning |
|---|---|
| Securities on the hand-kept list | The rows of the file |
| Instruments left over | Instruments that no holding line points at and that are not on the hand-kept list. None after a rebuild |

### What is kept out

ADR 0039 keeps out funds, property trusts, banks, insurers and other lenders, and what is not a share. This record adds:

| Topic | Decision |
|---|---|
| Willis Towers Watson | In. An insurance broker, like Aon and Marsh, which the list of ADR 0031 keeps in. The saved class called it a multi-line insurer |
| Bank of New York Mellon | Out, as the saved class says. State Street and Northern Trust, the other two custody banks, stay in by theirs |
| Corebridge Financial | Out. A life and retirement insurer that the saved class called diversified financial services. Its own SEC filing is the evidence |
| The 23 companies classed by name | Each gets a public official source before its row is added, as ADR 0039 asks. A row that cannot be supported is reported to the author, not added |
| Rows of `excluded.csv` the fund does not meet | Stay. A property trust that enters the fund at a later move is then kept out without being classified again |
| Rows of `name.csv` | Removed. They repaired a habit of Vanguard's filings; iShares files no placeholder |
| Rows of `ordinary_share.csv` | Removed. They would pair a receipt the day the fund held one, against decision 4 |

The mechanisms of `name.csv` and `lei.csv` stay in the load, like the one of `ordinary_share.csv`: a later filing may need them.

## Why

- **The author decided it.**
- **The filing does carry a SEDOL.** ADR 0042 dropped the column on a wrong reading of the filing. The identifier is there on every line that is not a US line.
- **A SEDOL names one market's line of a share.** It is the only thing in the filing that says which listing the fund holds, and the price lookup will need that. An ISIN and a currency point at the same market as Vanguard's trading country for 1,192 of 1,216 securities, not for all.
- **A US line needs none.** A share held in US dollars trades on the US market, and its CUSIP is stored.
- **An issuer's country would be a weak fact.** It equals the first two letters of the ISIN on 1,235 of 1,242 securities, and where it differs it is mostly a place of registration: Jersey, Luxembourg, the Cayman Islands.
- **A receipt in dollars fits statements in dollars.** Teva files its yearly report with the SEC in US dollars, and the fund holds its New York receipt. The Tel Aviv share would put a price in shekels beside it.
- **A rule nothing can trigger should not sit loaded.** The seven pairings and the 47 names were written for another fund's filings. Left in, they could only act by surprise.
- **An exclusion that waits does no harm.** A row for a security the fund does not hold has no effect, and it saves a decision if the security comes.

## Evidence

Measured on 2026-12-06 on the saved filing `0001004726-26-010092` (holdings of 2026-08-31) with the reader the load already has.

| Fact | Measurement |
|---|---|
| Lines | 1,301: 1,266 common shares, 13 currencies, 11 units, 5 derivatives, 3 labelled `ADR`, 2 cash funds, 1 labelled `DEPOSITORY RECEIPT` |
| Lines with a valid ISIN in a category the load reads | 1,283, each ISIN once: 1,281 share lines and the two cash funds |
| Internal identifiers that are valid SEDOLs | 745: all 741 share lines not held in US dollars, and 4 held in US dollars |
| Against the SEDOL Vanguard's file gave for the same ISIN | 707 of 710 the same. The three others are the same share on another market: STMicroelectronics, International Consolidated Airlines, Sunbelt Rentals |
| Lines the guard looks at | 729, all with a valid SEDOL |
| What the receipt check finds | The four labelled lines, none by wording |
| Placeholder names, invalid identifiers, an identifier filed under two names | None |
| Rows of the old decision files that meet a line | 39 of 497 exclusions, 0 of 47 names, 0 of 7 pairings |
| How the 152 lenders and insurers of ADR 0039 were found | 115 by the industry class in the saved EODHD files, 14 by EDINET's own industry, 23 by name. No search of the web was made |
| Wrong classes found by reading about 210 names | 3: Willis Towers Watson, Bank of New York Mellon, Corebridge Financial |

What the load should give, worked out from the filing before any code:

| Count | Expected |
|---|---|
| Lines not loaded | 213: 5 derivatives, 13 without a valid ISIN, 195 kept out by decision (39 old rows and 156 new) |
| Holding lines | 1,088, of them 618 with a SEDOL |
| Companies and securities, with SK hynix | 1,078 and 1,089 |
| Companies with two share lines | 11 |
| Cases for an agent | 0 |

## Consequences

- **`holding` has eleven columns and `fund` five.** A second migration file drops the four columns. The database is empty, so nothing is lost.
- **The universe is 1,078 companies,** as ADR 0039 counted, with one company changed: Corebridge out, Willis Towers Watson in.
- **`name.csv`, `ordinary_share.csv` and `lei.csv` hold their header only.** The removed rows are in the history of the repository.
- **A guard without a switch.** If iShares changes the field, the load stops until the adapter is changed.
- **The line that signals a rebuild no longer counts SK hynix.** `CLAUDE.md` describes both counts.
- **`asset_category` no longer marks preference shares.** iShares files them as common shares: Henkel, Volkswagen, Sartorius, Porsche Automobil Holding. It tells a common share from a line under the filer's own label, and nothing else.
- **The tests read one made-up sample filing** in place of two. It holds the same lines, so the rules for a security that is met again stay tested from the file to the database.
- **`docs/universe.md` is written again** for the new universe, as ADR 0039 said it would be.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Drop `sedol`, as ADR 0042 said | It rested on a wrong reading. The value is there, and it is the one fact about the market line |
| Store the internal identifier under its own name | It is a SEDOL on every line where it is not the CUSIP, and the CUSIP has its column |
| Trust the check digit without a guard | One random code in ten passes |
| Rename `trading_country` to `issuer_country` | Nothing reads it, and the ISIN gives it for all but seven securities |
| Read iShares' own holdings file for a ticker and an exchange | It has no ISIN, and it shows the latest day only (ADR 0039). It may be paired through the SEDOL when prices are designed; that is not tested |
| Pair Teva's receipt with its Tel Aviv share | A price in shekels against statements in dollars. Decided again with prices |
| Remove the adapter and let the load read the filing's lines | ADR 0039 keeps the adapter. What a sponsor means by the form's open fields is still the adapter's knowledge: here, that the internal identifier is a SEDOL |
| Turn a contradiction in the hand-kept list into a case for an agent | A case names a fund's line, and the file is the author's own |
| Remove every decision row the fund does not meet | The 458 exclusions would have to be found again when one of their securities enters the fund |
| Check the lenders against the SEC's industry code | The author declined it |

## Not decided here

- **Prices, and the listing that goes with them:** which line of a company is priced, the ratio of a receipt to its shares, exchange rates. Step 8 of ADR 0038.
- **Whether the load refuses a database that still holds a fund it no longer reads.** None exists: the databases of the Vanguard universe cannot be opened (ADR 0042).
- **A command that classifies the securities that are new at a quarterly move.** The steps are done by hand and by one-off scripts.

## Appendix: SQL

Migration `0002_fund_and_holding_without_sponsor_columns.sql`:

```sql
ALTER TABLE fund DROP COLUMN scope;
ALTER TABLE fund DROP COLUMN sponsor_file_date;
ALTER TABLE holding DROP COLUMN ticker;
ALTER TABLE holding DROP COLUMN trading_country;
```

Tried on SQLite 3.54 against the schema of `0001_universe_and_statements.sql`: all four succeed, both tables stay strict, and the foreign keys and the integrity check hold.
