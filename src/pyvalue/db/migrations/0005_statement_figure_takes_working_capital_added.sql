-- Migration 0005: `statement_figure` takes one more figure, `working_capital_added`.
--
-- ADR 0085 adds a 45th figure: the money a business tied up in its operating
-- assets and liabilities in a period, as the cash-flow statement's changes in
-- operating assets and liabilities give it. Gates 12 and 14 read it for owner
-- earnings in place of current assets and current liabilities.
--
-- As in migration 0004, the names a figure may have are a CHECK of
-- `statement_figure`, and SQLite cannot change a CHECK in place. So the table
-- is built again under a temporary name with 42 names in that list, its rows
-- are copied, the old table is dropped and the new one takes its name.
-- Nothing else about the table changes: the new figure is a flow, so it is
-- not in the list of the balance-sheet figures, and it is negative where a
-- business released working capital, so it is not in the list of the figures
-- that cannot be.
--
-- `figure_source` refers to the table by its name and is not touched: the
-- migration run switches the enforcement of foreign keys off while it applies
-- a file, and checks every reference before it commits.
--
-- The four views read the table, so they are dropped first and made again.
-- `cash_flow_statement` gets a column for the new figure; the other three
-- are as migration 0004 made them.
--
-- Once applied, this file is never edited (ADR 0007).

DROP VIEW fiscal_year_figure;

DROP VIEW income_statement;

DROP VIEW cash_flow_statement;

DROP VIEW balance_sheet;

-- One figure of a company for one period, or on one day (ADR 0048, ADR 0050,
-- ADR 0052, ADR 0076, ADR 0085). A flow figure's rows are in-period and never overlap.
CREATE TABLE statement_figure_new (
    company_id INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    figure     TEXT NOT NULL CHECK (figure IN (
                   'revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'ebit',
                   'interest_expense', 'interest_income', 'net_interest_expense', 'nonoperating_income',
                   'pretax_income', 'income_tax', 'net_income', 'net_income_to_parent',
                   'operating_cash_flow', 'depreciation_amortization', 'capital_expenditure',
                   'intangible_purchases', 'dividends_paid', 'share_repurchases', 'share_issuance',
                   'stock_based_compensation', 'working_capital_added',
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

INSERT INTO statement_figure_new (
    company_id, figure, first_day, last_day, amount, currency, found_as
)
SELECT company_id, figure, first_day, last_day, amount, currency, found_as
FROM statement_figure;

DROP TABLE statement_figure;

ALTER TABLE statement_figure_new RENAME TO statement_figure;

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
       max(CASE WHEN figure = 'nonoperating_income' THEN amount END) AS nonoperating_income,
       max(CASE WHEN figure = 'pretax_income' THEN amount END) AS pretax_income,
       max(CASE WHEN figure = 'income_tax' THEN amount END) AS income_tax,
       max(CASE WHEN figure = 'net_income' THEN amount END) AS net_income,
       max(CASE WHEN figure = 'net_income_to_parent' THEN amount END) AS net_income_to_parent
FROM statement_figure
WHERE figure IN ('revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'ebit',
                 'interest_expense', 'interest_income', 'net_interest_expense', 'nonoperating_income',
                 'pretax_income', 'income_tax', 'net_income', 'net_income_to_parent')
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
       max(CASE WHEN figure = 'stock_based_compensation' THEN amount END) AS stock_based_compensation,
       max(CASE WHEN figure = 'working_capital_added' THEN amount END) AS working_capital_added
FROM statement_figure
WHERE figure IN ('operating_cash_flow', 'depreciation_amortization', 'capital_expenditure',
                 'intangible_purchases', 'dividends_paid', 'share_repurchases', 'share_issuance',
                 'stock_based_compensation', 'working_capital_added')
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
