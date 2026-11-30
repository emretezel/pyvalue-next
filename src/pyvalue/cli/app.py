"""The ``pyvalue`` command.

Commands here are thin: they read their arguments, call one function of a
component, and print the outcome. No command contains logic of its own.

Author: Emre Tezel
"""

import argparse
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import MappingProxyType

from pyvalue import __version__
from pyvalue.cli.progress import ProgressBar
from pyvalue.config import eodhd_api_key, sec_user_agent
from pyvalue.db import DEFAULT_DATABASE_PATH, Database, migrate
from pyvalue.errors import PyvalueError
from pyvalue.fundamentals import (
    DEFAULT_PAYLOADS_DIR,
    OUTCOME_OF,
    Outcome,
    Status,
    Stop,
    download_fundamentals,
    load_statements,
)
from pyvalue.fundamentals import DEFAULT_REPORT_DIR as FUNDAMENTALS_REPORT_DIR
from pyvalue.listings import (
    DEFAULT_LISTS_DIR,
    DEFAULT_REPORT_DIR,
    DownloadStatus,
    ListDownload,
    NotStoredReason,
    Reason,
    by_country,
    download_symbols,
    fill_listings,
    load_symbols,
)
from pyvalue.providers.eodhd import FUNDAMENTALS_REQUEST_COST, PROVIDER_NAME
from pyvalue.providers.statements import Statement
from pyvalue.universe import (
    DEFAULT_FILINGS_DIR,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_VANGUARD_DIR,
    FUNDS,
    NotLoadedReason,
    Sponsor,
    VanguardAdapter,
    load_universe,
)

# What each reason of the listing report is called on the screen. The report
# file itself carries the reason's code, which is what an agent reads.
_REASON_WORDS: Mapping[Reason, str] = MappingProxyType(
    {
        Reason.RECEIPT_READ_AS_ORDINARY_SHARE: "a receipt read as its ordinary share",
        Reason.US_ISIN_IN_NON_US_FUND: "a US-coded ISIN held by the non-US fund",
        Reason.SEVERAL_HOME_MARKETS: "held in several markets",
        Reason.SEVERAL_LINES_WITH_ISIN: "several lines carry the ISIN",
        Reason.TICKER_FINDS_ONE_LINE: "no line has the ISIN, but the ticker finds exactly one",
        Reason.TICKER_FINDS_SEVERAL_LINES: "no line has the ISIN, and the ticker finds several",
        Reason.NOTHING_FOUND: "nothing found in the home market",
        Reason.OTHER_CURRENCY: "one line has the ISIN, but in another currency",
        Reason.SYMBOL_ON_ANOTHER_LINE: (
            "one line has the ISIN, but its symbol is also on another line"
        ),
        Reason.TICKER_DIFFERS: "one line has the ISIN, but the ticker differs",
        Reason.DECISION_LINE_NOT_STORED: "its decision names a line that is not stored",
        Reason.DECISION_LINE_NOT_ALLOWED: "its decision names a line outside the home market",
        Reason.DECISION_CURRENCY_UNREADABLE: (
            "its decision names a line whose currency cannot be read"
        ),
        Reason.EXCHANGE_AND_TICKER_TAKEN: "another security has the exchange and ticker",
    }
)


def _db_migrate(arguments: argparse.Namespace) -> int:
    """Create or upgrade the database and say what was done."""
    path: Path = arguments.db
    report = migrate(path)
    print(f"Database: {report.path}")
    if report.applied:
        for migration in report.applied:
            print(f"Applied {migration.label}")
    else:
        print("Up to date")
    print(f"Schema version: {report.version}")
    return 0


def _universe_load(arguments: argparse.Namespace) -> int:
    """Load the pinned holdings filings and say what was done."""
    database = Database(arguments.db)
    outcome = load_universe(
        database,
        filings_dir=DEFAULT_FILINGS_DIR,
        output_dir=DEFAULT_OUTPUT_DIR,
        # Passed as a function: the settings file is read only if a filing
        # actually has to be downloaded.
        user_agent=sec_user_agent,
        adapters={Sponsor.VANGUARD: VanguardAdapter(DEFAULT_VANGUARD_DIR)},
    )
    result = outcome.result

    print(f"Database: {database.path}")
    for fund in FUNDS:
        action = "downloaded" if fund in outcome.downloaded else "already there"
        print(f"Filing {fund.code} {fund.filing_number}: {action}")
    for fund in FUNDS:
        action = "downloaded" if fund in outcome.sponsor_files_downloaded else "already there"
        print(f"Sponsor file {fund.code}: {action}")
    print(f"Lines read: {result.lines_read:,}")
    print(
        f"Lines not loaded: {len(result.not_loaded):,} "
        f"({result.not_loaded_for(NotLoadedReason.DEBT_OR_DERIVATIVE):,} debt or derivative, "
        f"{result.not_loaded_for(NotLoadedReason.NO_VALID_ISIN):,} without a valid ISIN, "
        f"{result.not_loaded_for(NotLoadedReason.RECEIPT_COMPANY_ALREADY_LOADED):,} "
        "receipt of a company already loaded, "
        f"{result.not_loaded_for(NotLoadedReason.EXCLUDED_BY_DECISION):,} kept out by decision)"
    )
    print(
        f"Securities: {result.securities:,}, of which {result.receipts_recognised:,} receipts "
        f"({result.receipts_kept:,} kept as the company's only line, "
        f"{result.receipts_not_loaded:,} not loaded)"
    )
    print(
        f"Added: {result.companies_added:,} companies and {result.instruments_added:,} instruments"
    )
    print(
        f"Joined to an existing company: {result.joined_by_lei:,} by legal-entity identifier, "
        f"{result.joined_by_name:,} by name"
    )
    print(f"Legal-entity identifiers filled in: {result.leis_filled:,}")
    # "Companies corrected: 1" reads right for any count, which "corrected 1
    # companies" did not.
    print(
        f"Decisions on legal-entity identifiers used: {result.lei_decisions_used:,}; "
        f"companies corrected: {result.leis_corrected:,}"
    )
    print(
        f"Decisions on company names used: {result.name_decisions_used:,}; "
        f"companies renamed: {result.companies_renamed:,}"
    )
    print(f"Securities kept out of the universe by decision: {result.exclusions_used:,}")
    print(f"Receipts read as their ordinary share by decision: {result.ordinary_shares_used:,}")
    print(
        f"The database now holds {result.companies:,} companies and "
        f"{result.instruments:,} instruments"
    )
    print(
        f"Holding lines stored: {result.holdings_stored:,}, "
        f"{result.holdings_with_ticker:,} with a ticker and "
        f"{result.holdings_with_sedol:,} with a SEDOL"
    )
    # Not zero on a database that was loaded from more funds than today: the
    # load never deletes, so the securities only the other funds held remain.
    print(f"Instruments no fund holds: {result.instruments_not_held:,}")
    print(f"Lines not loaded are listed in {outcome.output.lines_not_loaded}")
    print(
        f"Cases for the agent: {len(result.agent_cases):,}, "
        f"listed in {outcome.output.cases_for_agent}"
    )
    return 0


def _codes(lists: Sequence[ListDownload]) -> str:
    """Name the codes of some lists in brackets, or nothing when there are none."""
    return f" ({', '.join(each.provider_exchange_code for each in lists)})" if lists else ""


def _symbols_download(arguments: argparse.Namespace) -> int:
    """Download the provider's lists into files and say what was done."""
    # The one place the key is read. It goes to the download and nowhere else.
    outcome = download_symbols(eodhd_api_key(), DEFAULT_LISTS_DIR)
    saved = outcome.with_status(DownloadStatus.SAVED)
    not_offered = outcome.with_status(DownloadStatus.NOT_OFFERED)
    not_in_subscription = outcome.with_status(DownloadStatus.NOT_IN_SUBSCRIPTION)
    refused = outcome.with_status(DownloadStatus.REFUSED_AS_SHORT)

    print(f"Lists folder: {DEFAULT_LISTS_DIR}")
    print(f"Exchange codes {PROVIDER_NAME} offers: {len(outcome.offered):,}")
    print(
        f"Offered and not in the exchange file: {len(outcome.offered_not_in_file):,}"
        + (f" ({', '.join(outcome.offered_not_in_file)})" if outcome.offered_not_in_file else "")
    )
    print(f"In the exchange file and no longer offered: {len(not_offered):,}{_codes(not_offered)}")
    print(
        f"Symbol lists saved: {len(saved):,} of {len(outcome.lists):,}, "
        f"{sum(each.lines or 0 for each in saved):,} lines"
    )
    for each in saved:
        print(f"  {each.provider_exchange_code}: {each.lines:,} lines")
    print(f"Not in the subscription: {len(not_in_subscription):,}{_codes(not_in_subscription)}")
    print(f"Refused as suspiciously short: {len(refused):,}")
    for each in refused:
        print(
            f"  {each.provider_exchange_code}: {each.lines:,} lines against "
            f"{each.saved_before:,} saved; the saved list was kept"
        )
    print("Nothing was stored in the database. Run `pyvalue symbols load` to store the lists")
    return 0


def _symbols_load(arguments: argparse.Namespace) -> int:
    """Fill the exchange tables and store the saved symbol lists, and say what was done."""
    database = Database(arguments.db)
    outcome = load_symbols(database, DEFAULT_LISTS_DIR)
    tables = outcome.tables

    print(f"Database: {database.path}")
    print(
        f"Exchanges: {tables.exchanges:,} ({tables.exchanges_added:,} added, "
        f"{tables.exchanges_corrected:,} corrected)"
    )
    print(f"{PROVIDER_NAME} exchange codes: {tables.mappings:,} ({tables.mappings_added:,} added)")
    print(
        f"Lists stored: {len(outcome.stored):,} of {len(outcome.lists):,}, "
        f"{outcome.lines_stored:,} lines"
    )
    for stored in outcome.stored:
        print(f"  {stored.provider_exchange_code}: {stored.stored:,} lines")

    # What was left out of the stored lists, summed over them. A list that was
    # not stored is reported on its own below.
    not_shares: Counter[str] = Counter()
    for stored in outcome.stored:
        not_shares.update(stored.not_shares)
    by_type = ", ".join(f"{kind} {count:,}" for kind, count in sorted(not_shares.items()))
    print(
        f"Lines not stored: {sum(not_shares.values()):,} not a share"
        + (f" ({by_type})" if by_type else "")
        + f", {sum(stored.without_symbol for stored in outcome.stored):,} without a symbol, "
        f"{sum(stored.without_currency for stored in outcome.stored):,} without a currency, "
        f"{sum(stored.left_out for stored in outcome.stored):,} under a venue label that is "
        "left out"
    )
    print(
        f"Lines stored without an ISIN: "
        f"{sum(stored.without_isin for stored in outcome.stored):,}, of which "
        f"{sum(stored.invalid_isin for stored in outcome.stored):,} carried one that is not valid"
    )
    # Before the first download every code is without a list, so these are
    # named on one line, apart from the lists that need a person's attention.
    never_saved = [
        each.provider_exchange_code
        for each in outcome.not_stored
        if each.not_stored is NotStoredReason.NO_SAVED_LIST
    ]
    print(
        f"Codes without a saved list: {len(never_saved):,}"
        + (f" ({', '.join(never_saved)})" if never_saved else "")
    )
    refused = [
        each for each in outcome.not_stored if each.not_stored is not NotStoredReason.NO_SAVED_LIST
    ]
    print(f"Lists not stored: {len(refused):,}")
    for each in refused:
        # Narrowed for the type checker: a list that was not stored has a reason.
        reason = "" if each.not_stored is None else each.not_stored.value
        print(f"  {each.provider_exchange_code}: {reason} ({each.detail})")
    return 0


def _counted(counts: Mapping[str, int]) -> str:
    """Name some counts in brackets, or nothing when there are none."""
    return (
        f" ({', '.join(f'{name} {count:,}' for name, count in counts.items())})" if counts else ""
    )


def _listings_fill(arguments: argparse.Namespace) -> int:
    """Fill the listings of the securities that have none, and say what was done."""
    database = Database(arguments.db)
    outcome = fill_listings(database)
    plan = outcome.plan
    by_rule = plan.filled_by_rule
    confirmed = sum(1 for fill in by_rule if fill.security.tickers)

    print(f"Database: {database.path}")
    print(f"Securities: {outcome.securities:,}")
    print(f"Already had a listing: {plan.already_listed:,}")
    print(
        f"Filled by the rule: {len(by_rule):,} ({confirmed:,} with ISIN and ticker agreeing, "
        f"{len(by_rule) - confirmed:,} by ISIN with no fund ticker)"
    )
    print(f"Filled by a decision: {len(plan.filled_by_decision):,}")
    print(f"Decided to have no listing: {len(plan.decided_none):,}")
    print(f"Not held by a fund: {len(plan.not_held):,}")
    print(f"Market not served: {len(plan.not_served):,}{_counted(by_country(plan.not_served))}")
    print(f"Waiting for a symbol list: {len(plan.waiting):,}{_counted(by_country(plan.waiting))}")
    if plan.missing_lists:
        # A whole country waits when one of its lists is missing (ADR 0026),
        # so the codes are what a person acts on.
        print(f"  Exchange codes without a stored list: {', '.join(plan.missing_lists)}")
    print(f"For the agent: {len(plan.cases):,}, listed in {outcome.report}")
    reasons = Counter(case.reason for case in plan.cases)
    # In the order the reasons are tested, so two runs can be read side by side.
    for reason in Reason:
        if reasons[reason]:
            print(f"  {reasons[reason]:,} {_REASON_WORDS[reason]}")
    print(
        f"Stored lines whose currency code cannot be read: "
        f"{sum(outcome.unreadable_currencies.values()):,}{_counted(outcome.unreadable_currencies)}"
    )
    print(
        f"Decisions for a security that is not in the universe: {len(plan.unknown_decisions):,}"
        + (f" ({', '.join(plan.unknown_decisions)})" if plan.unknown_decisions else "")
    )
    return 0


def _fundamentals_download(arguments: argparse.Namespace) -> int:
    """Download the payloads that are missing and say what was done."""
    database = Database(arguments.db)
    # Drawn on the error stream, so the counts below stay clean when the
    # output is sent to a file. It draws nothing unless that is a terminal.
    bar = ProgressBar(sys.stderr)
    try:
        outcome = download_fundamentals(
            database,
            # Passed as a function: the key is read only if a request has to
            # be made, and it goes to the download and nowhere else.
            eodhd_api_key,
            DEFAULT_PAYLOADS_DIR,
            FUNDAMENTALS_REPORT_DIR,
            progress=bar.update,
        )
    finally:
        # Whatever happened, what is printed next starts on a line of its own.
        bar.finish()

    def count(status: Status) -> int:
        return len(outcome.with_status(status))

    print(f"Database: {database.path}")
    print(f"Payloads folder: {DEFAULT_PAYLOADS_DIR}")
    print(
        f"Listings at {PROVIDER_NAME}: {outcome.listings:,}, on {len(outcome.lines):,} of its lines"
    )
    print(f"Already saved: {count(Status.ALREADY_SAVED):,}")
    print(
        f"Requested: {outcome.requests:,} "
        f"({outcome.requests * FUNDAMENTALS_REQUEST_COST:,} of the daily allowance)"
    )
    print(f"  Saved: {count(Status.SAVED):,}")
    print(f"  {PROVIDER_NAME} has nothing for the symbol: {count(Status.NOT_FOUND):,}")
    print(f"  The answer is not a payload for the symbol: {count(Status.NOT_A_PAYLOAD):,}")
    print(f"  The request failed: {count(Status.REQUEST_FAILED):,}")
    print(f"Left for another day: {count(Status.NO_ALLOWANCE_LEFT):,}")
    print(f"Not reached: {count(Status.RUN_STOPPED):,}")
    if outcome.daily_limit is not None and outcome.allowance_left is not None:
        print(f"Left of today's allowance: {outcome.allowance_left:,} of {outcome.daily_limit:,}")
    print(f"Listings without a payload are listed in {outcome.report}")
    if outcome.stopped is Stop.ALLOWANCE_USED_UP:
        # Not a failure: the next run takes what is left.
        print(
            "The day's allowance is used up. Run the command again on a later day; "
            f"{PROVIDER_NAME}'s day starts at midnight GMT"
        )
    elif outcome.stopped is not None:
        print(
            f"pyvalue: error: the run stopped: {outcome.stopped.value}: {outcome.stopped_detail}",
            file=sys.stderr,
        )
        return 1
    return 0


# What each outcome of a finding is called on the screen (ADR 0030).
_OUTCOME_WORDS: Mapping[Outcome, str] = MappingProxyType(
    {
        Outcome.LEFT_OUT: "Left out",
        Outcome.FIGURE_LEFT_EMPTY: "A figure left empty",
        Outcome.WARNING: "Stored with a warning",
        Outcome.CHANGED_BY_RULE: "Changed by a rule",
        Outcome.CORRECTED: "Corrected",
    }
)


def _fundamentals_load(arguments: argparse.Namespace) -> int:
    """Read the saved payloads into the statement tables and say what was done."""
    database = Database(arguments.db)
    # As for the download: drawn on the error stream, and only on a terminal.
    bar = ProgressBar(sys.stderr)
    try:
        outcome = load_statements(
            database, DEFAULT_PAYLOADS_DIR, FUNDAMENTALS_REPORT_DIR, progress=bar.update
        )
    finally:
        bar.finish()
    print(f"Database: {database.path}")
    print(f"Payloads folder: {DEFAULT_PAYLOADS_DIR}")
    print(f"Companies with a listing at {PROVIDER_NAME}: {outcome.companies:,}")
    print(f"  With statements stored: {outcome.companies_stored:,}")
    print(f"Reporting periods: {outcome.fiscal_year_ends + outcome.interim_dates:,}")
    print(f"  Fiscal year ends: {outcome.fiscal_year_ends:,}")
    print(f"  Interim dates: {outcome.interim_dates:,}")
    for heading, rows in (
        ("Statements of fiscal years", outcome.fiscal_year_rows),
        ("Interim statements", outcome.interim_rows),
    ):
        print(f"{heading}:")
        print(f"  Income statements: {rows[Statement.INCOME]:,}")
        print(f"  Cash-flow statements: {rows[Statement.CASH_FLOW]:,}")
        print(f"  Balance sheets: {rows[Statement.BALANCE_SHEET]:,}")
    print(f"Findings: {sum(outcome.findings.values()):,}")
    for kind, words in _OUTCOME_WORDS.items():
        found = {
            check: count for check, count in outcome.findings.items() if OUTCOME_OF[check] is kind
        }
        print(f"  {words}: {sum(found.values()):,}")
        for check, count in found.items():
            print(f"    {check.value}: {count:,}")
    print(f"The findings are listed in {outcome.report}")
    return 0


def _add_database_option(command: argparse.ArgumentParser) -> None:
    """Give a command the ``--db`` option every database command shares."""
    command.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DATABASE_PATH,
        metavar="PATH",
        help=f"the database file (default: {DEFAULT_DATABASE_PATH} in the current folder)",
    )


def build_parser() -> argparse.ArgumentParser:
    """Build the parser for the ``pyvalue`` command and its subcommands."""
    parser = argparse.ArgumentParser(
        prog="pyvalue",
        description="A value-investing toolkit: stock universe, data-quality checks, screening.",
    )
    parser.add_argument("--version", action="version", version=f"pyvalue {__version__}")
    groups = parser.add_subparsers(dest="group", required=True, metavar="COMMAND")

    db = groups.add_parser("db", help="create and upgrade the database")
    db_commands = db.add_subparsers(dest="command", required=True, metavar="ACTION")
    db_migrate = db_commands.add_parser(
        "migrate",
        help="create the database if it is missing and apply every pending migration",
    )
    _add_database_option(db_migrate)
    db_migrate.set_defaults(run=_db_migrate)

    universe = groups.add_parser("universe", help="build the stock universe")
    universe_commands = universe.add_subparsers(dest="command", required=True, metavar="ACTION")
    universe_load = universe_commands.add_parser(
        "load",
        help="load the companies and securities of the fund holdings filings",
        description=(
            "Download the pinned SEC holdings filings of VTI and VXUS if they are not in "
            f"{DEFAULT_FILINGS_DIR} yet, and Vanguard's own holdings files if they are not in "
            f"{DEFAULT_VANGUARD_DIR} yet, and load their companies and securities into the "
            f"database, together with the funds and their holding lines. The lines that were "
            f"not loaded and the cases left for an agent are written to {DEFAULT_OUTPUT_DIR}. "
            "Running it again adds nothing."
        ),
    )
    _add_database_option(universe_load)
    universe_load.set_defaults(run=_universe_load)

    symbols = groups.add_parser("symbols", help="keep the provider's symbol lists")
    symbols_commands = symbols.add_subparsers(dest="command", required=True, metavar="ACTION")
    symbols_load = symbols_commands.add_parser(
        "load",
        help="fill the exchange tables and store the saved symbol lists",
        description=(
            "Add our exchanges and the provider's exchange codes to the database from the "
            f"files shipped with pyvalue, and store the symbol lists saved in {DEFAULT_LISTS_DIR}. "
            "A list is replaced as a whole; one that cannot be stored is reported and leaves "
            "the stored rows as they were. This command never reaches the network. Running it "
            "again changes nothing."
        ),
    )
    _add_database_option(symbols_load)
    symbols_load.set_defaults(run=_symbols_load)
    symbols_download = symbols_commands.add_parser(
        "download",
        help="download the provider's exchange list and symbol lists (contacts EODHD)",
        description=(
            f"Download {PROVIDER_NAME}'s list of exchange codes and the symbol list of every "
            f"code the exchange file gives a market, and keep them in {DEFAULT_LISTS_DIR}. This "
            f"command contacts {PROVIDER_NAME}: it needs an active subscription "
            "and the line api_key in the section [eodhd] of private/config.toml, and makes "
            "about 60 requests. A saved list is replaced, unless the new one is suspiciously "
            "short. The database is not touched; `pyvalue symbols load` stores the lists."
        ),
    )
    symbols_download.set_defaults(run=_symbols_download)

    listings = groups.add_parser("listings", help="say where each security trades")
    listings_commands = listings.add_subparsers(dest="command", required=True, metavar="ACTION")
    listings_fill = listings_commands.add_parser(
        "fill",
        help="give each security its listing from the stored symbol lists",
        description=(
            f"Give every security that has no listing the line of {PROVIDER_NAME}'s stored symbol "
            "lists in its home market: the one line that carries its ISIN, when the fund's "
            "ticker and currency do not contradict it, or the line the decisions file names. "
            f"The securities that could not be filled are written to {DEFAULT_REPORT_DIR} for "
            "an agent. A security whose market is not served, or whose symbol list is not "
            "stored yet, is counted and left alone. This command never reaches the network and "
            "never changes a listing. Running it again changes nothing."
        ),
    )
    _add_database_option(listings_fill)
    listings_fill.set_defaults(run=_listings_fill)

    fundamentals = groups.add_parser("fundamentals", help="keep the provider's fundamentals")
    fundamentals_commands = fundamentals.add_subparsers(
        dest="command", required=True, metavar="ACTION"
    )
    fundamentals_download = fundamentals_commands.add_parser(
        "download",
        help="download the fundamentals of every listing that has none saved (contacts EODHD)",
        description=(
            f"Ask {PROVIDER_NAME} for the fundamentals of every listing that has no saved "
            f"payload, and keep each answer as one compressed file in {DEFAULT_PAYLOADS_DIR}. "
            f"This command contacts {PROVIDER_NAME}: it needs an active subscription and the "
            "line api_key in the section [eodhd] of private/config.toml. A request costs "
            f"{FUNDAMENTALS_REQUEST_COST} of the daily allowance; the command asks the account "
            "what is left before every batch and stops short of the allowance, so a later run "
            "takes the rest. A saved payload is never overwritten: to fetch one again, set its "
            "file aside. The database is read and not changed. The listings that have no "
            f"payload afterwards are written to {FUNDAMENTALS_REPORT_DIR}."
        ),
    )
    _add_database_option(fundamentals_download)
    fundamentals_download.set_defaults(run=_fundamentals_download)
    fundamentals_load = fundamentals_commands.add_parser(
        "load",
        help="read the fiscal years and interim rows of the saved payloads into the tables",
        description=(
            f"Read the payloads saved in {DEFAULT_PAYLOADS_DIR} and replace the statement "
            "tables with each company's fiscal years and interim rows: its income statement, "
            "cash-flow statement and balance sheet, in the currency they were reported in. "
            "An interim row is stored with the length its fiscal year proves, and the rows "
            "after the latest fiscal year are read the way that year's were. Every row is "
            "checked; a row that cannot be used is left out, an impossible figure is left "
            "empty, an odd one is stored with a warning, and everything found is written to "
            f"{FUNDAMENTALS_REPORT_DIR}. This command never reaches the network. Running it "
            "again gives the same tables and the same report. It refuses to run when fewer "
            "than half of the listings have a saved payload."
        ),
    )
    _add_database_option(fundamentals_load)
    fundamentals_load.set_defaults(run=_fundamentals_load)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``pyvalue`` command.

    Args:
        argv: The arguments after the program name. Defaults to the ones the
            process was started with.

    Returns:
        The process exit status: 0 on success, 1 when the command failed for a
        reason the user can act on. argparse itself exits with 2 on bad usage.
    """
    arguments = build_parser().parse_args(argv)
    try:
        status: int = arguments.run(arguments)
    except PyvalueError as error:
        # One line, no traceback: these are conditions a person fixes (a wrong
        # path, an edited migration, a missing setting), not faults in pyvalue.
        print(f"pyvalue: error: {error}", file=sys.stderr)
        return 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
