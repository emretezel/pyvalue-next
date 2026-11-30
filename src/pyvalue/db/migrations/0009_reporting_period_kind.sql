-- Migration 0009: each reporting period says whether it ends a fiscal year.
--
-- ADR 0034. The statements load now stores interim rows too: quarters,
-- half-years, year-to-date rows and the balance sheets of interim dates. A
-- date that holds a balance sheet only would no longer say whether it ends
-- one of the company's fiscal years, so `reporting_period` gets the column
-- `kind`: `fiscal_year_end` or `interim`.
--
-- SQLite can add a NOT NULL column only with a default, and the default would
-- stay: a period written without a kind would silently become a fiscal year
-- end. So the table is built again, without a default: a new table, the rows
-- copied, the old table dropped, the new one given its name. Every period
-- stored before this migration is a fiscal year end, because the load stored
-- nothing else, so the rows are copied as such.
--
-- The order matters. The three statement tables refer to `reporting_period`
-- by name. Dropping the old table and then renaming the new one to that name
-- leaves their foreign keys as they are. Renaming the old table first would
-- make SQLite rewrite them to the old table's new name. Foreign keys are not
-- enforced while a migration runs, and the run checks them before it commits.
--
-- On an existing database every row is kept, and nothing else changes.
--
-- Once applied, this file is never edited (ADR 0007). A change to the schema
-- is a new migration.

CREATE TABLE reporting_period_new (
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

INSERT INTO reporting_period_new (company_id, period_end, currency, kind)
SELECT company_id, period_end, currency, 'fiscal_year_end'
FROM reporting_period;

DROP TABLE reporting_period;

ALTER TABLE reporting_period_new RENAME TO reporting_period;
