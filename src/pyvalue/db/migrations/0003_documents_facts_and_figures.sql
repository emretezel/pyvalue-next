-- Migration 0003: documents, the facts they state, and the figures made from them.
--
-- The three layers of ADR 0038, as decided in ADR 0041, ADR 0051 and
-- ADR 0052, for the load of ADR 0055:
--   source, company_source   where statements are read from, and the
--                            identifier each source knows a company by
--   document, reported_fact  one downloaded file, and one figure as it states
--                            it, with the breakdown it is stated for
--   fiscal_year              a company's fiscal years, by their first and
--                            last day
--   statement_figure         one figure of a company for one period or day
--   share_count              one share count, as a report states it
--   figure_source            which facts a figure rests on
-- and the views a metric and a person read the figures through.
--
-- It drops the four statement tables of ADR 0029: `reporting_period`,
-- `income_statement`, `cash_flow_statement` and `balance_sheet`. They were
-- never filled, so nothing is lost.
--
-- Once applied, this file is never edited (ADR 0007).

DROP TABLE income_statement;

DROP TABLE cash_flow_statement;

DROP TABLE balance_sheet;

DROP TABLE reporting_period;

-- A place statements are read from: the SEC, EDINET, the European store,
-- DART (ADR 0041). The load writes the rows from the adapters in the code.
CREATE TABLE source (
    source_code TEXT NOT NULL PRIMARY KEY
                CHECK (source_code <> '' AND source_code NOT GLOB '*[^A-Z0-9_]*'),
    name        TEXT NOT NULL UNIQUE CHECK (name <> '' AND name = trim(name))
) STRICT;

-- The identifier one source knows one company by: at the SEC, its number of
-- ten digits. A company may have several, such as a former number.
CREATE TABLE company_source (
    source_code       TEXT NOT NULL REFERENCES source (source_code) ON UPDATE CASCADE ON DELETE RESTRICT,
    source_identifier TEXT NOT NULL
                      CHECK (source_identifier <> '' AND source_identifier = trim(source_identifier)),
    company_id        INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    PRIMARY KEY (source_code, source_identifier)
) STRICT;

-- The identifiers of one company; the foreign-key check when a company is
-- deleted.
CREATE INDEX company_source_company_id ON company_source (company_id);

-- One downloaded file of one filing. For a tagged report of the SEC, its
-- data file; the schema and companion files are read with it.
CREATE TABLE document (
    document_id        INTEGER PRIMARY KEY,
    source_code        TEXT NOT NULL,
    source_identifier  TEXT NOT NULL,
    source_document_id TEXT NOT NULL
                       CHECK (source_document_id <> '' AND source_document_id = trim(source_document_id)),
    tagged             INTEGER NOT NULL CHECK (tagged IN (0, 1)),
    kind               TEXT NOT NULL CHECK (kind IN ('yearly', 'interim')),
    -- IS, not =: date() of a malformed text is NULL, and a comparison with
    -- NULL does not fail a CHECK.
    period_end         TEXT NOT NULL CHECK (period_end IS date(period_end)),
    published_on       TEXT NOT NULL CHECK (published_on IS date(published_on)),
    address            TEXT NOT NULL CHECK (address GLOB 'https://?*' AND address = trim(address)),
    fetched_on         TEXT NOT NULL CHECK (fetched_on IS date(fetched_on)),
    checksum           TEXT NOT NULL UNIQUE
                       CHECK (length(checksum) = 64 AND checksum NOT GLOB '*[^0-9a-f]*'),
    read_by            TEXT CHECK (read_by <> '' AND read_by = trim(read_by)),
    UNIQUE (source_code, source_document_id, tagged),
    FOREIGN KEY (source_code, source_identifier)
        REFERENCES company_source (source_code, source_identifier) ON UPDATE CASCADE ON DELETE RESTRICT,
    -- A report is published after the period it reports on has ended.
    CHECK (published_on > period_end)
) STRICT;

-- The documents of one company; the foreign-key check when an identifier is
-- deleted.
CREATE INDEX document_filer ON document (source_code, source_identifier);

-- One figure, exactly as a document states it (ADR 0041), with the
-- breakdown it is stated for (ADR 0051).
CREATE TABLE reported_fact (
    fact_id       INTEGER PRIMARY KEY,
    document_id   INTEGER NOT NULL REFERENCES document (document_id) ON DELETE RESTRICT,
    tag           TEXT NOT NULL CHECK (tag <> '' AND tag = trim(tag)),
    label         TEXT CHECK (label <> '' AND label = trim(label)),
    period_start  TEXT CHECK (period_start IS NULL OR period_start IS date(period_start)),
    period_end    TEXT NOT NULL CHECK (period_end IS date(period_end)),
    unit          TEXT NOT NULL CHECK (unit = 'shares' OR unit GLOB '[A-Z][A-Z][A-Z]'),
    value         INTEGER NOT NULL,
    rounded_to    INTEGER CHECK (rounded_to > 0),
    consolidation TEXT NOT NULL CHECK (consolidation IN ('group', 'parent')),
    -- The breakdown a figure is stated for, as the source writes it:
    -- 'dimension=member', several joined by '|' in the order of their names.
    -- Empty for a figure of the company as a whole.
    breakdown     TEXT CHECK (breakdown <> '' AND breakdown = trim(breakdown) AND breakdown GLOB '?*=?*'),
    page          INTEGER CHECK (page > 0),
    -- Passes for a balance, whose period_start is NULL.
    CHECK (period_start < period_end)
) STRICT;

-- One row per figure a document states. The two columns that may be empty are
-- compared as '' here, because a unique index treats every NULL as different.
-- It also serves the facts of one document, and the foreign-key check when a
-- document is deleted.
CREATE UNIQUE INDEX reported_fact_once ON reported_fact (
    document_id, tag, period_end, coalesce(period_start, ''), unit, consolidation, coalesce(breakdown, '')
);

-- One fiscal year of a company (ADR 0052).
CREATE TABLE fiscal_year (
    company_id INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    first_day  TEXT NOT NULL CHECK (first_day IS date(first_day)),
    -- Empty for the running year, until a yearly report states its end.
    last_day   TEXT CHECK (last_day IS NULL OR last_day IS date(last_day)),
    PRIMARY KEY (company_id, first_day),
    UNIQUE (company_id, last_day),
    CHECK (first_day < last_day)
) STRICT;

-- A company has at most one running year.
CREATE UNIQUE INDEX fiscal_year_running ON fiscal_year (company_id) WHERE last_day IS NULL;

-- One figure of a company for one period, or on one day (ADR 0048, ADR 0050,
-- ADR 0052). A flow figure's rows are in-period and never overlap.
CREATE TABLE statement_figure (
    company_id INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    figure     TEXT NOT NULL CHECK (figure IN (
                   'revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'ebit',
                   'interest_expense', 'interest_income', 'net_interest_expense', 'pretax_income',
                   'income_tax', 'net_income', 'net_income_to_parent',
                   'operating_cash_flow', 'depreciation_amortization', 'capital_expenditure',
                   'intangible_purchases', 'dividends_paid', 'share_repurchases', 'share_issuance',
                   'stock_based_compensation',
                   'total_assets', 'current_assets', 'cash', 'short_term_investments',
                   'long_term_marketable_securities', 'goodwill', 'other_intangible_assets',
                   'current_liabilities', 'short_term_debt', 'long_term_debt', 'total_debt',
                   'finance_lease_liabilities', 'operating_lease_liabilities', 'total_liabilities',
                   'equity', 'minority_interest', 'preferred_stock', 'total_equity',
                   'liabilities_and_equity', 'temporary_equity')),
    -- Empty for a balance-sheet figure, which is the state on one day.
    first_day  TEXT CHECK (first_day IS NULL OR first_day IS date(first_day)),
    last_day   TEXT NOT NULL CHECK (last_day IS date(last_day)),
    amount     INTEGER NOT NULL,
    currency   TEXT NOT NULL CHECK (currency GLOB '[A-Z][A-Z][A-Z]'),
    found_as   TEXT NOT NULL CHECK (found_as IN (
                   'stated', 'sign_corrected', 'sum_of_parts', 'worked_out', 'subtracted')),
    PRIMARY KEY (company_id, figure, last_day),
    CHECK (first_day < last_day),
    -- A balance-sheet figure has no first day; every other figure has one.
    CHECK ((first_day IS NULL) = (figure IN (
               'total_assets', 'current_assets', 'cash', 'short_term_investments',
               'long_term_marketable_securities', 'goodwill', 'other_intangible_assets',
               'current_liabilities', 'short_term_debt', 'long_term_debt', 'total_debt',
               'finance_lease_liabilities', 'operating_lease_liabilities', 'total_liabilities',
               'equity', 'minority_interest', 'preferred_stock', 'total_equity',
               'liabilities_and_equity', 'temporary_equity'))),
    -- Only a period can be the difference of two years to date.
    CHECK (found_as <> 'subtracted' OR first_day IS NOT NULL),
    -- The figures that cannot be negative. A row made by subtraction may be:
    -- a restatement the cash-flow statement cannot show lands in it.
    CHECK (amount >= 0 OR found_as = 'subtracted' OR figure NOT IN (
               'cost_of_revenue', 'interest_expense',
               'capital_expenditure', 'intangible_purchases', 'depreciation_amortization',
               'dividends_paid', 'share_repurchases', 'share_issuance',
               'current_assets', 'cash', 'short_term_investments', 'long_term_marketable_securities',
               'goodwill', 'other_intangible_assets', 'current_liabilities', 'short_term_debt',
               'long_term_debt', 'total_debt', 'finance_lease_liabilities',
               'operating_lease_liabilities', 'total_liabilities', 'preferred_stock')),
    -- A company has assets.
    CHECK (amount > 0 OR figure NOT IN ('total_assets', 'liabilities_and_equity'))
) STRICT;

-- One share count, as a report states it (ADR 0052).
CREATE TABLE share_count (
    company_id  INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    figure      TEXT NOT NULL CHECK (figure IN (
                    'shares_outstanding', 'shares_outstanding_cover', 'diluted_shares_average')),
    -- Only an average covers a period; a count is on one day.
    first_day   TEXT CHECK (first_day IS NULL OR first_day IS date(first_day)),
    last_day    TEXT NOT NULL CHECK (last_day IS date(last_day)),
    -- The source's name for one class of share; empty for all classes together.
    share_class TEXT CHECK (share_class <> '' AND share_class = trim(share_class)),
    shares      INTEGER NOT NULL CHECK (shares > 0),
    fact_id     INTEGER NOT NULL REFERENCES reported_fact (fact_id) ON DELETE RESTRICT,
    CHECK (first_day < last_day),
    CHECK ((first_day IS NULL) = (figure <> 'diluted_shares_average'))
) STRICT;

-- The counts of one company; that a count is stored once.
CREATE UNIQUE INDEX share_count_once ON share_count (
    company_id, figure, last_day, coalesce(first_day, ''), coalesce(share_class, '')
);

-- The foreign-key check when a fact is deleted.
CREATE INDEX share_count_fact_id ON share_count (fact_id);

-- That one row of statement_figure rests on one reported fact (ADR 0052).
CREATE TABLE figure_source (
    company_id INTEGER NOT NULL,
    figure     TEXT NOT NULL,
    last_day   TEXT NOT NULL,
    fact_id    INTEGER NOT NULL REFERENCES reported_fact (fact_id) ON DELETE RESTRICT,
    PRIMARY KEY (company_id, figure, last_day, fact_id),
    FOREIGN KEY (company_id, figure, last_day)
        REFERENCES statement_figure (company_id, figure, last_day) ON DELETE RESTRICT
) STRICT;

-- The figures a fact is used for; the foreign-key check when a fact is
-- deleted.
CREATE INDEX figure_source_fact_id ON figure_source (fact_id);

-- A figure of each closed fiscal year: a flow is the sum of the year's rows,
-- given only where they cover the whole year in one currency; a balance is
-- the amount on the year's last day.
CREATE VIEW fiscal_year_figure AS
SELECT y.company_id, y.first_day, y.last_day, f.figure,
       sum(f.amount) AS amount, min(f.currency) AS currency, count(*) AS rows
FROM fiscal_year AS y
JOIN statement_figure AS f
  ON f.company_id = y.company_id
 AND f.first_day >= y.first_day
 AND f.last_day <= y.last_day
WHERE y.last_day IS NOT NULL
GROUP BY y.company_id, y.first_day, y.last_day, f.figure
HAVING count(DISTINCT f.currency) = 1
   AND min(f.first_day) = y.first_day
   AND max(f.last_day) = y.last_day
   -- Rows never overlap, so they cover the year when their days add up to its days.
   AND sum(julianday(f.last_day) - julianday(f.first_day) + 1)
       = julianday(y.last_day) - julianday(y.first_day) + 1
UNION ALL
SELECT y.company_id, y.first_day, y.last_day, f.figure, f.amount, f.currency, 1
FROM fiscal_year AS y
JOIN statement_figure AS f
  ON f.company_id = y.company_id
 AND f.first_day IS NULL
 AND f.last_day = y.last_day;

-- The three statements laid out for a person, one line per company and period.
CREATE VIEW income_statement AS
SELECT company_id, first_day, last_day, currency,
       max(CASE WHEN figure = 'revenue' THEN amount END) AS revenue,
       max(CASE WHEN figure = 'cost_of_revenue' THEN amount END) AS cost_of_revenue,
       max(CASE WHEN figure = 'gross_profit' THEN amount END) AS gross_profit,
       max(CASE WHEN figure = 'operating_income' THEN amount END) AS operating_income,
       max(CASE WHEN figure = 'ebit' THEN amount END) AS ebit,
       max(CASE WHEN figure = 'interest_expense' THEN amount END) AS interest_expense,
       max(CASE WHEN figure = 'interest_income' THEN amount END) AS interest_income,
       max(CASE WHEN figure = 'net_interest_expense' THEN amount END) AS net_interest_expense,
       max(CASE WHEN figure = 'pretax_income' THEN amount END) AS pretax_income,
       max(CASE WHEN figure = 'income_tax' THEN amount END) AS income_tax,
       max(CASE WHEN figure = 'net_income' THEN amount END) AS net_income,
       max(CASE WHEN figure = 'net_income_to_parent' THEN amount END) AS net_income_to_parent
FROM statement_figure
WHERE figure IN ('revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'ebit',
                 'interest_expense', 'interest_income', 'net_interest_expense', 'pretax_income',
                 'income_tax', 'net_income', 'net_income_to_parent')
GROUP BY company_id, first_day, last_day, currency;

CREATE VIEW cash_flow_statement AS
SELECT company_id, first_day, last_day, currency,
       max(CASE WHEN figure = 'operating_cash_flow' THEN amount END) AS operating_cash_flow,
       max(CASE WHEN figure = 'depreciation_amortization' THEN amount END) AS depreciation_amortization,
       max(CASE WHEN figure = 'capital_expenditure' THEN amount END) AS capital_expenditure,
       max(CASE WHEN figure = 'intangible_purchases' THEN amount END) AS intangible_purchases,
       max(CASE WHEN figure = 'dividends_paid' THEN amount END) AS dividends_paid,
       max(CASE WHEN figure = 'share_repurchases' THEN amount END) AS share_repurchases,
       max(CASE WHEN figure = 'share_issuance' THEN amount END) AS share_issuance,
       max(CASE WHEN figure = 'stock_based_compensation' THEN amount END) AS stock_based_compensation
FROM statement_figure
WHERE figure IN ('operating_cash_flow', 'depreciation_amortization', 'capital_expenditure',
                 'intangible_purchases', 'dividends_paid', 'share_repurchases', 'share_issuance',
                 'stock_based_compensation')
GROUP BY company_id, first_day, last_day, currency;

CREATE VIEW balance_sheet AS
SELECT company_id, last_day, currency,
       max(CASE WHEN figure = 'total_assets' THEN amount END) AS total_assets,
       max(CASE WHEN figure = 'current_assets' THEN amount END) AS current_assets,
       max(CASE WHEN figure = 'cash' THEN amount END) AS cash,
       max(CASE WHEN figure = 'short_term_investments' THEN amount END) AS short_term_investments,
       max(CASE WHEN figure = 'long_term_marketable_securities' THEN amount END) AS long_term_marketable_securities,
       max(CASE WHEN figure = 'goodwill' THEN amount END) AS goodwill,
       max(CASE WHEN figure = 'other_intangible_assets' THEN amount END) AS other_intangible_assets,
       max(CASE WHEN figure = 'current_liabilities' THEN amount END) AS current_liabilities,
       max(CASE WHEN figure = 'short_term_debt' THEN amount END) AS short_term_debt,
       max(CASE WHEN figure = 'long_term_debt' THEN amount END) AS long_term_debt,
       max(CASE WHEN figure = 'total_debt' THEN amount END) AS total_debt,
       max(CASE WHEN figure = 'finance_lease_liabilities' THEN amount END) AS finance_lease_liabilities,
       max(CASE WHEN figure = 'operating_lease_liabilities' THEN amount END) AS operating_lease_liabilities,
       max(CASE WHEN figure = 'total_liabilities' THEN amount END) AS total_liabilities,
       max(CASE WHEN figure = 'equity' THEN amount END) AS equity,
       max(CASE WHEN figure = 'minority_interest' THEN amount END) AS minority_interest,
       max(CASE WHEN figure = 'preferred_stock' THEN amount END) AS preferred_stock,
       max(CASE WHEN figure = 'total_equity' THEN amount END) AS total_equity,
       max(CASE WHEN figure = 'liabilities_and_equity' THEN amount END) AS liabilities_and_equity,
       max(CASE WHEN figure = 'temporary_equity' THEN amount END) AS temporary_equity
FROM statement_figure
WHERE first_day IS NULL
GROUP BY company_id, last_day, currency;
