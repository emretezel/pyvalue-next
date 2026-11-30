-- Migration 0010: an interim capital expenditure may be negative.
--
-- ADR 0035. A Chinese company reports its cash flows year to date only, and
-- the provider makes each quarter by subtracting one year-to-date figure from
-- the next. When the company revises its year-to-date capital expenditure
-- down, the quarter is negative: a correction of the quarters before, not
-- cash received. The load's rule `chinese_capex_quarter_negative` stores it
-- so, and the four quarters add up to the year. A fiscal year's capital
-- expenditure still cannot be negative, so the check becomes
-- `capital_expenditure >= 0 OR months < 12`.
--
-- SQLite cannot change a CHECK in place, so the table is built again: a new
-- table, the rows copied, the old table dropped, the new one given its name,
-- as migration 0009 did for `reporting_period`. Nothing refers to
-- `cash_flow_statement`, and its own foreign key names `reporting_period`,
-- which does not move. Foreign keys are not enforced while a migration runs,
-- and the run checks them before it commits.
--
-- On an existing database every row is kept, and nothing else changes.
--
-- Once applied, this file is never edited (ADR 0007). A change to the schema
-- is a new migration.

CREATE TABLE cash_flow_statement_new (
    company_id                INTEGER NOT NULL,
    period_end                TEXT NOT NULL,
    months                    INTEGER NOT NULL CHECK (months IN (3, 6, 9, 12)),
    operating_cash_flow       INTEGER,
    -- Never negative on a fiscal year; on an interim row only when the year to
    -- date was revised down (ADR 0035).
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

INSERT INTO cash_flow_statement_new (
    company_id, period_end, months, operating_cash_flow, capital_expenditure,
    depreciation_amortization, dividends_paid, net_share_sales
)
SELECT company_id, period_end, months, operating_cash_flow, capital_expenditure,
       depreciation_amortization, dividends_paid, net_share_sales
FROM cash_flow_statement;

DROP TABLE cash_flow_statement;

ALTER TABLE cash_flow_statement_new RENAME TO cash_flow_statement;
