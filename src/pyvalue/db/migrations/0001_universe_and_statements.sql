-- Migration 0001: the universe and the statement tables.
--
-- The first file of the migrations that start again (ADR 0042). It creates
-- the eight tables that were left when the EODHD code was removed, each with
-- the columns, keys and constraints the ten earlier files had left it:
--   company                             ADR 0001
--   instrument                          ADR 0003
--   fund, holding                       ADR 0017, ADR 0021, ADR 0022
--   reporting_period, income_statement,
--   cash_flow_statement, balance_sheet  ADR 0029, ADR 0034
--
-- Every table is STRICT (ADR 0043): a value that cannot be stored as the
-- column's type without loss is refused, not stored as it came. The four
-- statement tables always were; the first four became so in this file.
--
-- A database made by the ten earlier files is not migrated: the migration run
-- refuses it, and a new database is created and loaded (ADR 0042).
--
-- Once applied, this file is never edited (ADR 0007). A change to the schema
-- is a new migration.

-- A legal entity that issues securities. The legal-entity identifier is
-- optional because many companies have none; where present it is unique.
CREATE TABLE company (
    company_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL CHECK (name <> '' AND name = trim(name)),
    lei        TEXT UNIQUE
               CHECK (length(lei) = 20 AND lei NOT GLOB '*[^A-Z0-9]*' AND substr(lei, 19) GLOB '[0-9][0-9]')
) STRICT;

-- One security of a company, identified by its ISIN. It exists as soon as a
-- holdings source names it. Where it trades is not stored (ADR 0042).
CREATE TABLE instrument (
    instrument_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id    INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    isin          TEXT NOT NULL UNIQUE
                  CHECK (length(isin) = 12 AND isin NOT GLOB '*[^A-Z0-9]*' AND isin GLOB '[A-Z][A-Z]*[0-9]')
) STRICT;

-- Serves "list a company's instruments" and the foreign-key check when a
-- company is deleted.
CREATE INDEX instrument_company_id ON instrument (company_id);

-- A fund whose holdings are loaded, keyed by pyvalue's own code for it (its
-- ticker). The filing number and the dates say which documents the rows of
-- `holding` come from.
CREATE TABLE fund (
    fund_code         TEXT NOT NULL PRIMARY KEY
                      CHECK (fund_code <> '' AND fund_code NOT GLOB '*[^A-Z0-9]*'),
    name              TEXT NOT NULL CHECK (name <> '' AND name = trim(name)),
    scope             TEXT NOT NULL CHECK (scope IN ('US', 'NON_US')),
    sec_series_id     TEXT NOT NULL UNIQUE
                      CHECK (length(sec_series_id) = 10 AND sec_series_id GLOB 'S[0-9]*'
                             AND substr(sec_series_id, 2) NOT GLOB '*[^0-9]*'),
    sec_filing_number TEXT NOT NULL UNIQUE
                      CHECK (sec_filing_number GLOB
                             '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9]'),
    -- IS, not =: date() of a malformed text is NULL, and a comparison with
    -- NULL does not fail a CHECK.
    holdings_date     TEXT NOT NULL CHECK (holdings_date IS date(holdings_date)),
    sponsor_file_date TEXT CHECK (sponsor_file_date IS NULL OR sponsor_file_date IS date(sponsor_file_date))
) STRICT;

-- One share line of a fund's loaded filing that became, or met, a security.
-- The line's own identity is the fund and its position in the filing.
CREATE TABLE holding (
    fund_code       TEXT NOT NULL REFERENCES fund (fund_code) ON UPDATE CASCADE ON DELETE RESTRICT,
    line_number     INTEGER NOT NULL CHECK (line_number > 0),
    instrument_id   INTEGER NOT NULL REFERENCES instrument (instrument_id) ON DELETE RESTRICT,
    isin            TEXT NOT NULL
                    CHECK (length(isin) = 12 AND isin NOT GLOB '*[^A-Z0-9]*' AND isin GLOB '[A-Z][A-Z]*[0-9]'),
    issuer_name     TEXT NOT NULL CHECK (issuer_name <> '' AND issuer_name = trim(issuer_name)),
    title           TEXT CHECK (title <> '' AND title = trim(title)),
    lei             TEXT
                    CHECK (length(lei) = 20 AND lei NOT GLOB '*[^A-Z0-9]*' AND substr(lei, 19) GLOB '[0-9][0-9]'),
    cusip           TEXT CHECK (length(cusip) = 9 AND cusip NOT GLOB '*[^A-Z0-9*@#]*'),
    sedol           TEXT CHECK (length(sedol) = 7 AND sedol NOT GLOB '*[^A-Z0-9]*'),
    ticker          TEXT CHECK (ticker <> '' AND ticker = trim(ticker)),
    asset_category  TEXT NOT NULL CHECK (asset_category IN ('EC', 'EP', 'STIV', 'OTHER')),
    trading_country TEXT NOT NULL CHECK (trading_country GLOB '[A-Z][A-Z]'),
    currency        TEXT NOT NULL CHECK (currency GLOB '[A-Z][A-Z][A-Z]'),
    PRIMARY KEY (fund_code, line_number)
) STRICT;

-- Serves "the holding lines of a security" and the foreign-key check when an
-- instrument is deleted.
CREATE INDEX holding_instrument_id ON holding (instrument_id);

-- The statement tables (ADR 0029). `reporting_period` holds each date a
-- company's statements are drawn up to, with their one currency. The three
-- statement tables hang off it, so a statement cannot exist without its
-- currency: `income_statement` and `cash_flow_statement` are keyed by the
-- period and its length in months, `balance_sheet` by the period alone, as a
-- snapshot has no length. Only the figures the QARP screen reads get a
-- column.
--
-- The tables are STRICT, so an amount is a whole number, and a
-- floating-point one is refused rather than stored. An empty cell means "not
-- reported". The figures that cannot be negative are the same list as in
-- `pyvalue.statements.checks` (ADR 0030), and a test holds the two together.

CREATE TABLE reporting_period (
    company_id INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    -- IS, not =: date() of a malformed text is NULL, and a comparison with
    -- NULL does not fail a CHECK.
    period_end TEXT NOT NULL CHECK (period_end IS date(period_end)),
    currency   TEXT NOT NULL CHECK (currency GLOB '[A-Z][A-Z][A-Z]'),
    -- Whether the date ends one of the company's fiscal years, or is a date
    -- inside one, or after the latest one (ADR 0034).
    kind       TEXT NOT NULL CHECK (kind IN ('fiscal_year_end', 'interim')),
    PRIMARY KEY (company_id, period_end)
) STRICT;

CREATE TABLE income_statement (
    company_id       INTEGER NOT NULL,
    period_end       TEXT NOT NULL,
    months           INTEGER NOT NULL CHECK (months IN (3, 6, 9, 12)),
    revenue          INTEGER,
    cost_of_revenue  INTEGER CHECK (cost_of_revenue >= 0),
    gross_profit     INTEGER,
    operating_income INTEGER,
    pretax_income    INTEGER,
    income_tax       INTEGER,
    net_income       INTEGER,
    interest_expense INTEGER CHECK (interest_expense >= 0),
    PRIMARY KEY (company_id, period_end, months),
    FOREIGN KEY (company_id, period_end)
        REFERENCES reporting_period (company_id, period_end) ON DELETE RESTRICT,
    CHECK (coalesce(revenue, cost_of_revenue, gross_profit, operating_income, pretax_income,
                    income_tax, net_income, interest_expense) IS NOT NULL)
) STRICT;

CREATE TABLE cash_flow_statement (
    company_id                INTEGER NOT NULL,
    period_end                TEXT NOT NULL,
    months                    INTEGER NOT NULL CHECK (months IN (3, 6, 9, 12)),
    operating_cash_flow       INTEGER,
    -- Never negative on a fiscal year. An interim row can be: where a company
    -- reports its cash flows year to date only, a quarter is one year-to-date
    -- figure minus the one before, and a year to date that was revised down
    -- gives a negative quarter.
    capital_expenditure       INTEGER CHECK (capital_expenditure >= 0 OR months < 12),
    depreciation_amortization INTEGER CHECK (depreciation_amortization >= 0),
    dividends_paid            INTEGER CHECK (dividends_paid >= 0),
    net_share_sales           INTEGER,
    PRIMARY KEY (company_id, period_end, months),
    FOREIGN KEY (company_id, period_end)
        REFERENCES reporting_period (company_id, period_end) ON DELETE RESTRICT,
    CHECK (coalesce(operating_cash_flow, capital_expenditure, depreciation_amortization,
                    dividends_paid, net_share_sales) IS NOT NULL)
) STRICT;

CREATE TABLE balance_sheet (
    company_id                      INTEGER NOT NULL,
    period_end                      TEXT NOT NULL,
    total_assets                    INTEGER CHECK (total_assets > 0),
    total_liabilities               INTEGER CHECK (total_liabilities >= 0),
    equity                          INTEGER,
    minority_interest               INTEGER,
    cash                            INTEGER CHECK (cash >= 0),
    short_term_investments          INTEGER CHECK (short_term_investments >= 0),
    cash_and_short_term_investments INTEGER CHECK (cash_and_short_term_investments >= 0),
    short_term_debt                 INTEGER CHECK (short_term_debt >= 0),
    long_term_debt                  INTEGER CHECK (long_term_debt >= 0),
    total_debt_stated               INTEGER CHECK (total_debt_stated >= 0),
    lease_obligations               INTEGER CHECK (lease_obligations >= 0),
    current_assets                  INTEGER CHECK (current_assets >= 0),
    current_liabilities             INTEGER CHECK (current_liabilities >= 0),
    noncurrent_liabilities          INTEGER CHECK (noncurrent_liabilities >= 0),
    shares_outstanding              INTEGER CHECK (shares_outstanding > 0),
    PRIMARY KEY (company_id, period_end),
    FOREIGN KEY (company_id, period_end)
        REFERENCES reporting_period (company_id, period_end) ON DELETE RESTRICT,
    CHECK (coalesce(total_assets, total_liabilities, equity, minority_interest, cash,
                    short_term_investments, cash_and_short_term_investments, short_term_debt,
                    long_term_debt, total_debt_stated, lease_obligations, current_assets,
                    current_liabilities, noncurrent_liabilities, shares_outstanding) IS NOT NULL)
) STRICT;
