-- Migration 0002: `fund` and `holding` without the columns a sponsor's file filled.
--
-- The universe load reads one fund from its SEC filing alone (ADR 0039,
-- ADR 0044). Four columns have nothing to fill them any more, or no reader:
--   fund.scope              whether a fund held US or non-US shares; the
--                           listing rule read it, and that rule is gone
--   fund.sponsor_file_date  the day of the sponsor's own holdings file; no
--                           such file is read
--   holding.ticker          came from the sponsor's file; the filing has none
--   holding.trading_country the filing gives the issuer's country, not the
--                           country a line trades in, and no country is stored
--
-- `holding.sedol` stays (ADR 0044): the filing carries it.
--
-- Each column has only its own CHECK and no index, so it can be dropped in
-- place. Both tables stay STRICT, and every column that stays keeps its type
-- and its constraints.
--
-- Once applied, this file is never edited (ADR 0007).

ALTER TABLE fund DROP COLUMN scope;

ALTER TABLE fund DROP COLUMN sponsor_file_date;

ALTER TABLE holding DROP COLUMN ticker;

ALTER TABLE holding DROP COLUMN trading_country;
