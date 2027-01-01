"""The ``pyvalue`` command.

Commands here are thin: they read their arguments, call one function of a
component, and print the outcome. No command contains logic of its own.

Author: Emre Tezel
"""

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pyvalue import __version__
from pyvalue.cli.progress import ProgressBar, SuccessiveBars
from pyvalue.config import sec_user_agent
from pyvalue.db import DEFAULT_DATABASE_PATH, Database, migrate
from pyvalue.errors import PyvalueError
from pyvalue.poc import (
    COMPANIES,
    DEFAULT_POC_DIR,
    Company,
    Mark,
    ProblemKind,
    check_companies,
    score_companies,
    us_companies,
)
from pyvalue.poc.agent import (
    AGENTS_SIDE_BY_SIDE,
    DEFAULT_EFFORT,
    DEFAULT_LIMIT,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    EFFORTS,
    FAILURES_IN_A_ROW_THAT_STOP_A_RUN,
    LEDGER_FILE,
    PRICES,
    ClaudeModel,
    Ledger,
    Verdict,
    fix_companies,
)
from pyvalue.poc2 import AGENTS_SIDE_BY_SIDE as POC2_AGENTS
from pyvalue.poc2 import (
    CASH,
    COST_OF_REVENUE,
    DEFAULT_POC2_DIR,
    DEPRECIATION,
    DRAWN,
    EQUITY,
    FIGURES,
    INCOME_TAX,
    INTEREST_EXPENSE,
    KNOWN,
    NET_INCOME,
    OPERATING_CASH_FLOW,
    OPERATING_PROFIT,
    PRETAX_INCOME,
    REVENUE,
    RUNS_FOLDER,
    SHARE_COUNT,
    TOTAL_DEBT,
    WORKED_FOLDER,
    Agreement,
    FigureSpec,
    GateVerdict,
    NoRate,
    SixRuns,
    Unread,
    conversions_of_runs,
    gates_of,
    gross_margins_of_runs,
    interest_covers_of_runs,
    leverages_of_runs,
    margins_of_runs,
    named,
    net_income_of_run,
    picked_for,
    rates_of_runs,
    returns_of_runs,
    run_companies,
    score_figure,
    score_kinds,
    share_count_of_run,
    unread_of,
    write_conversions,
    write_gates,
    write_gross_margins,
    write_interest_covers,
    write_leverages,
    write_margins,
    write_rates,
    write_returns,
    write_run,
    write_score,
    write_unread,
)
from pyvalue.poc2 import DEFAULT_LIMIT as POC2_LIMIT
from pyvalue.poc2 import LEDGER_FILE as POC2_LEDGER_FILE
from pyvalue.sources import (
    DEFAULT_REPORTS_DIR,
    DEFAULT_SOURCES_DIR,
    FilingStatus,
    download_sec,
    report_of_a_us_company,
)
from pyvalue.statements import DEFAULT_REPORTS_DIR as STATEMENTS_REPORTS_DIR
from pyvalue.statements import FindingKind, load_statements
from pyvalue.universe import (
    DEFAULT_FILINGS_DIR,
    DEFAULT_OUTPUT_DIR,
    FUNDS,
    NotLoadedReason,
    load_universe,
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
    """Load the pinned holdings filing and say what was done."""
    database = Database(arguments.db)
    outcome = load_universe(
        database,
        filings_dir=DEFAULT_FILINGS_DIR,
        output_dir=DEFAULT_OUTPUT_DIR,
        # Passed as a function: the settings file is read only if a filing
        # actually has to be downloaded.
        user_agent=sec_user_agent,
    )
    result = outcome.result

    print(f"Database: {database.path}")
    for fund in FUNDS:
        action = "downloaded" if fund in outcome.downloaded else "already there"
        print(f"Filing {fund.code} {fund.filing_number}: {action}")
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
    print(f"Securities on the hand-kept list: {result.added_by_hand:,}")
    print(
        f"The database now holds {result.companies:,} companies and "
        f"{result.instruments:,} instruments"
    )
    print(
        f"Holding lines stored: {result.holdings_stored:,}, "
        f"{result.holdings_with_sedol:,} with a SEDOL"
    )
    # Not zero on a database that was loaded from an earlier filing: the load
    # never deletes, so the securities the fund has since sold remain, and the
    # database has to be rebuilt. A security of the hand-kept list is not
    # counted: no fund holds it, and it belongs there all the same.
    print(
        f"Instruments neither held by a fund nor on the hand-kept list: "
        f"{result.instruments_left_over:,}"
    )
    print(f"Lines not loaded are listed in {outcome.output.lines_not_loaded}")
    print(
        f"Cases for the agent: {len(result.agent_cases):,}, "
        f"listed in {outcome.output.cases_for_agent}"
    )
    return 0


def _sources_download(arguments: argparse.Namespace) -> int:
    """Download the reports of the universe's companies and say what was done."""
    database = Database(arguments.db)
    # The trial's companies (ADR 0068, ADR 0077), by the SEC's number of each.
    trial = frozenset(each.number for each in COMPANIES)
    # Two bars, one after the other: how many filings there are is known only
    # when the lists are in (ADR 0045).
    bars = SuccessiveBars(sys.stderr)
    try:
        outcome = download_sec(
            database,
            sources_dir=DEFAULT_SOURCES_DIR,
            reports_dir=DEFAULT_REPORTS_DIR,
            # Passed as a function, as for the universe load: the download
            # reads the settings itself, and only once the universe is read.
            user_agent=sec_user_agent,
            limit=arguments.limit,
            # While the work is on the trial, the author wants nothing of the
            # other companies fetched: with the flag the run is for the
            # trial's companies alone (ADR 0069).
            only=trial if arguments.poc_only else None,
            # Every report of a US company is saved with the pages a person
            # or an agent reads, and one saved without them gets them added
            # (ADR 0088). With the flag and without: the trial's companies
            # are US ones.
            keep_pages=report_of_a_us_company,
            lists_progress=bars.bar("Lists  "),
            filings_progress=bars.bar("Filings"),
        )
    finally:
        bars.finish()

    print(f"Database: {database.path}")
    print(f"Securities of the universe: {outcome.securities:,} in {outcome.companies:,} companies")
    print(f"Quarterly indexes: {outcome.indexes:,}, fetched this run: {outcome.indexes_fetched:,}")
    print(f"Securities asked of OpenFIGI this run: {outcome.asked_of_openfigi:,}")
    print(
        f"Securities found at the SEC: {outcome.securities_found:,}, "
        f"of them {outcome.securities_found_by_decision:,} by a decision alone"
    )
    print(
        f"Companies found at the SEC: {outcome.companies_found:,}, "
        f"under {outcome.numbers:,} of the SEC's numbers"
    )
    print(
        f"Filings listed: {len(outcome.outcomes):,}: {outcome.yearly:,} yearly, "
        f"{outcome.quarterly:,} quarterly"
    )
    print(f"Filings this run was to have: {outcome.chosen:,}")
    print(f"Downloaded in this run: {outcome.downloaded:,}")
    print(f"Saved before, and given their pages in this run: {outcome.pages_added:,}")
    print(f"Saved with tagged statements: {outcome.count(FilingStatus.SAVED):,}")
    print(
        "Saved with a data file that tags no statement: "
        f"{outcome.count(FilingStatus.NO_TAGGED_STATEMENTS):,}"
    )
    print(f"Saved without a data file: {outcome.count(FilingStatus.NO_DATA_FILE):,}")
    print(f"Saved without tagged data: {outcome.count(FilingStatus.NO_TAGGED_DATA):,}")
    print(f"Pages saved for the filings without tagged statements: {outcome.documents:,}")
    print(
        "Pages saved for the filings with tagged statements: "
        f"{outcome.documents_beside_statements:,}"
    )
    print(f"Failed in this run: {outcome.count(FilingStatus.FAILED):,}")
    print(f"Not downloaded yet: {outcome.count(FilingStatus.NOT_DOWNLOADED):,}")
    print(f"How each security was found: {outcome.reports.securities}")
    print(f"Every filing: {outcome.reports.filings}")

    if outcome.stopped_early:
        print(
            "pyvalue: error: the run stopped because too many filings in a row could not be "
            "downloaded; the SEC may be refusing this client for a while. Run the command "
            "again later: it fetches what is missing",
            file=sys.stderr,
        )
        return 1
    # A run that left a filing behind has not done what it was asked, even
    # though the next run will try it again.
    return 1 if outcome.count(FilingStatus.FAILED) else 0


def _statements_load(arguments: argparse.Namespace) -> int:
    """Load the saved reports into the documents, facts and figures, and say what was done."""
    database = Database(arguments.db)
    bar = ProgressBar(sys.stderr, label="Reports")
    try:
        outcome = load_statements(
            database,
            DEFAULT_SOURCES_DIR,
            STATEMENTS_REPORTS_DIR,
            processes=arguments.processes,
            progress=bar.update,
        )
    finally:
        bar.finish()

    counts = outcome.counts
    print(f"Database: {database.path}")
    print(f"Companies found at the SEC: {counts.companies:,}")
    print(f"Reports read: {counts.reports:,}")
    print(f"Reports without tagged statements, left to the agent: {counts.without_statements:,}")
    print(f"Reports not read: {counts.not_read:,}")
    print(f"Documents: {counts.documents:,}")
    print(f"Facts: {counts.facts:,}, of them {counts.rounded:,} amounts rounded to whole units")
    print(f"Fiscal years: {counts.fiscal_years:,}")
    print(f"Figures: {counts.figures:,}, of them {counts.worked_out:,} worked out")
    print(f"Share counts: {counts.share_counts:,}")
    for kind in FindingKind:
        print(f"Findings {kind.value}: {outcome.findings[kind]:,}")
    print(f"Every finding: {outcome.findings_file}")
    print(f"Time: {outcome.seconds:,.0f} seconds")
    return 0


def _poc_check(arguments: argparse.Namespace) -> int:
    """Load and check the trial's companies, and say what was found."""
    bar = ProgressBar(sys.stderr, label="Reports")
    try:
        outcome = check_companies(DEFAULT_SOURCES_DIR, DEFAULT_POC_DIR, progress=bar.update)
    finally:
        bar.finish()

    ready, gates = outcome.gates_ready
    print(f"Companies: {len(outcome.companies):,}")
    print(f"Reports read: {outcome.reports:,}")
    print(f"Rows of figures: {outcome.rows:,}")
    print(f"Rows of the agent applied: {outcome.agent_rows:,}")
    print(f"Amounts the agent read from pages, applied: {outcome.page_amounts:,}")
    for kind in ProblemKind:
        print(f"Problems {kind.value}: {outcome.problems[kind]:,}")
    print(f"Problems in older quarters, counted and not asked: {outcome.not_asked:,}")
    print(f"Cases for the agent: {outcome.cases:,}")
    print(f"Gates that can be worked out: {ready:,} of {gates:,}")
    # A company whose newest quarterly reports print it without a business
    # its yearly report still holds has no gate worked out until its next
    # yearly report, and its figures are made from the reports before them
    # (ADR 0112, ADR 0114). Each is named.
    print(f"Companies left out until their next yearly report: {len(outcome.other_basis):,}")
    for each in outcome.other_basis:
        first = each.other_basis[0]
        print(
            f"  {each.filings.company.name}: {len(each.other_basis)} from "
            f"{first.printed.report.filing} on, the period to "
            f"{first.view.period_end.isoformat()}, on another basis than the yearly report"
        )
    print(f"Every row: {outcome.files.figures}")
    print(f"By fiscal year and trailing twelve months: {outcome.files.years}")
    print(f"Every problem: {outcome.files.problems}")
    print(f"Every gate: {outcome.files.scorecard}")
    print(f"Time: {outcome.seconds:,.0f} seconds")
    return 0


def _poc_score(arguments: argparse.Namespace) -> int:
    """Hold the plain load, or a run of the agent, against the answer key."""
    run: str | None = arguments.run_name
    folder = DEFAULT_POC_DIR / "runs" / run if run else DEFAULT_POC_DIR
    bar = ProgressBar(sys.stderr, label="Reports")
    try:
        outcome = score_companies(DEFAULT_SOURCES_DIR, folder, progress=bar.update)
    finally:
        bar.finish()

    print(f"State: {'the run ' + run if run else 'the plain load'}")
    print(f"Rows of the agent applied: {outcome.agent_rows:,}")
    print(f"Amounts the agent read from pages, applied: {outcome.page_amounts:,}")
    print(f"Rows of the answer key: {len(outcome.scored):,}")
    for mark in Mark:
        print(f"Answers {mark.value}: {outcome.marks[mark]:,}")
    print(f"Every row of the key: {outcome.file}")
    return 0


def _poc_fix(arguments: argparse.Namespace) -> int:
    """Work the trial's cases with a model, and say what came of it."""
    effort: str = arguments.effort
    max_tokens: int = arguments.max_tokens
    name: str = arguments.model
    agents: int = arguments.agents
    if arguments.all_us:
        # Every US company of the universe, found as the download finds
        # them, from the database and the saved lists (ADR 0091).
        companies: Sequence[Company] = us_companies(Database(arguments.db), DEFAULT_SOURCES_DIR)
    else:
        chosen = [company for company in COMPANIES if company.name in (arguments.company or [])]
        companies = chosen or COMPANIES
    ledger = Ledger(DEFAULT_POC_DIR / LEDGER_FILE, arguments.limit_usd)
    model = ClaudeModel(name, effort, max_tokens)
    run: str = arguments.run_name or model.run_name
    # One bar, which counts companies: how many cases there are is known only
    # as the companies are read, each when its turn comes (ADR 0089).
    bar = ProgressBar(sys.stderr, label="Companies")
    try:
        outcome = fix_companies(
            DEFAULT_SOURCES_DIR,
            DEFAULT_POC_DIR,
            model,
            ledger,
            run=run,
            today=date.today(),
            settings=model.settings,
            companies=companies,
            agents=agents,
            progress=bar.update,
        )
    finally:
        bar.finish()

    ready_before, gates = outcome.gates_before
    ready_after, _ = outcome.gates_after
    print(f"Run: {run}, on {name} at effort {effort}, a reply of at most {max_tokens:,} tokens")
    print(f"Companies worked side by side: {agents:,}")
    print(f"Companies worked: {len(outcome.companies):,}, failed: {len(outcome.failed):,}")
    print(f"Cases without any row: {outcome.cases_before:,}")
    print(f"Cases worked: {len(outcome.worked):,}, of them {outcome.asked:,} asked of the model")
    for verdict in Verdict:
        print(f"Cases {verdict.value}: {outcome.verdicts[verdict]:,}")
    print(f"Rows code kept: {outcome.rows_kept:,}")
    print(f"Amounts read from pages that code kept: {outcome.amounts_kept:,}")
    print(f"Cases left with the rows: {outcome.cases_after:,}")
    print(
        f"Gates that can be worked out, of {gates:,}: {ready_before:,} before, "
        f"{ready_after:,} after"
    )
    print(f"Spent in this run: USD {outcome.spent:.2f}")
    print(f"Spent in all, of the limit of USD {ledger.limit:.2f}: USD {ledger.spent:.2f}")
    print(f"Every case: {outcome.outcomes}")
    print(f"Cases for a person: {outcome.review}")
    print(f"The figures with the rows: {outcome.files.years}")
    print(f"Time: {outcome.seconds:,.0f} seconds")
    # A company that failed is told with its reason, and the others were
    # worked all the same (ADR 0089).
    for each in outcome.failed:
        print(f"pyvalue: error: {each.company.name} was not worked: {each.reason}", file=sys.stderr)
    if outcome.stopped_early:
        print(
            f"pyvalue: error: the run stopped because {FAILURES_IN_A_ROW_THAT_STOP_A_RUN} "
            "companies in a row could not be worked; no further company was started. Run the "
            "command again once the reason above is mended: what was answered is not asked again",
            file=sys.stderr,
        )
    elif outcome.failed:
        print(
            "pyvalue: error: run the command again to work the companies that failed: what was "
            "answered is not asked again",
            file=sys.stderr,
        )
    if outcome.stopped_for_money:
        print(
            "pyvalue: error: the run stopped because the money limit was reached; cases are left. "
            "Run it again with a higher --limit-usd to go on: what was answered is not asked again",
            file=sys.stderr,
        )
    # A run that left a company or a case behind has not done what it was
    # asked, even though the next run goes on from it.
    return 1 if outcome.failed or outcome.stopped_for_money else 0


# Where the blind readings of the second trial's sample are kept (ADR 0139):
# those of each figure, by what names the figure, and those of the kinds.
POC2_READINGS: Mapping[str, Path] = {
    TOTAL_DEBT.key: Path("docs/readings/poc2-total-debt-90.csv"),
    CASH.key: Path("docs/readings/poc2-cash-100.csv"),
    EQUITY.key: Path("docs/readings/poc2-equity-110.csv"),
    OPERATING_PROFIT.key: Path("docs/readings/poc2-operating-profit-110.csv"),
    PRETAX_INCOME.key: Path("docs/readings/poc2-pretax-income-120.csv"),
    INCOME_TAX.key: Path("docs/readings/poc2-income-tax-130.csv"),
    REVENUE.key: Path("docs/readings/poc2-revenue-140.csv"),
    NET_INCOME.key: Path("docs/readings/poc2-net-income-140.csv"),
    OPERATING_CASH_FLOW.key: Path("docs/readings/poc2-operating-cash-flow-150.csv"),
    DEPRECIATION.key: Path("docs/readings/poc2-depreciation-amortisation-192.csv"),
    INTEREST_EXPENSE.key: Path("docs/readings/poc2-interest-expense-138.csv"),
    COST_OF_REVENUE.key: Path("docs/readings/poc2-cost-of-revenue-180.csv"),
    SHARE_COUNT.key: Path("docs/readings/poc2-share-count-175.csv"),
}
POC2_KIND_READINGS: Path = Path("docs/readings/poc2-kinds-18.csv")

# How many companies were picked for each figure, for the help of the command.
_POC2_PICKED: str = ", ".join(
    f"{len(picked_for([figure]))} for {spec.name}" for figure, spec in FIGURES.items()
)

# The figure a run asks for and a score is of, where the command names none:
# total debt, which the gates of the screen read (ADR 0141).
POC2_FIGURE: str = TOTAL_DEBT.key


def _poc2_run(arguments: argparse.Namespace) -> int:
    """Hold the second trial's conversations for some companies, and write the run's files."""
    # Each figure once, in the order the command names them.
    asked: Sequence[str] = arguments.figure or [POC2_FIGURE]
    figures = tuple(FIGURES[name] for name in dict.fromkeys(asked))
    if arguments.company:
        companies: Sequence[Company] = named(arguments.company)
    else:
        # The picked are those of the figures asked for: each figure is tried
        # on the companies picked for it (`companies.PICKED_FOR`).
        picked = picked_for([spec.key for spec in figures])
        companies = {"picked": picked, "drawn": DRAWN}.get(arguments.which, picked + DRAWN)
    ledger = Ledger(DEFAULT_POC2_DIR / POC2_LEDGER_FILE, arguments.limit_usd)
    model = ClaudeModel(arguments.model, arguments.effort, arguments.max_tokens)
    run: str = arguments.run_name or model.run_name
    bar = ProgressBar(sys.stderr, label="Companies")
    try:
        outcome = run_companies(
            DEFAULT_SOURCES_DIR,
            DEFAULT_POC2_DIR,
            model,
            ledger,
            run=run,
            companies=companies,
            figures=figures,
            settings=model.settings,
            agents=arguments.agents,
            asks_kind=arguments.asks_kind,
            progress=bar.update,
        )
    finally:
        bar.finish()
    files = write_run(outcome.run_dir, figures, outcome.companies)

    worked = outcome.companies
    print(f"Run: {run}, on {arguments.model} at effort {arguments.effort}")
    print(f"Companies worked: {len(worked):,}, failed: {len(outcome.failed):,}")
    kinds = [(each.company.name, each.kind) for each in worked if each.kind is not None]
    for verdict in Verdict:
        counts: list[str] = []
        if arguments.asks_kind:
            counts.append(f"{sum(1 for _, each in kinds if each.verdict is verdict):,} on the kind")
        for place, spec in enumerate(figures):
            given = sum(1 for each in worked if each.figures[place].verdict is verdict)
            counts.append(f"{given:,} on {spec.name}")
        print(f"Answers {verdict.value}: {', '.join(counts)}")
    if arguments.asks_kind:
        left_out = [name for name, each in kinds if each.answer and each.answer.left_out]
        print(
            f"Companies left out: {len(left_out):,}"
            + (f" ({', '.join(left_out)})" if left_out else "")
        )
    print(f"Spent in this run: USD {outcome.spent:.2f}")
    print(f"Spent in all, of the limit of USD {ledger.limit:.2f}: USD {ledger.spent:.2f}")
    print(f"The kinds: {files.kinds}")
    print(f"The lines: {files.lines}")
    for spec in figures:
        when = "for every wanted period" if spec.of_a_period else "on every wanted day"
        print(f"{spec.name.capitalize()} {when}: {files.days[spec.key]}")
    print(f"The doubts and the reasons: {files.doubts}")
    print(f"Every conversation: {files.outcomes}")
    print(f"Time: {outcome.seconds:,.0f} seconds")
    for each in outcome.failed:
        print(f"pyvalue: error: {each.company.name} was not worked: {each.reason}", file=sys.stderr)
    if outcome.stopped_for_money:
        print(
            "pyvalue: error: the run stopped because the money limit was reached. Run it again "
            "with a higher --limit-usd to go on: what was answered is not asked again",
            file=sys.stderr,
        )
    return 1 if outcome.failed or outcome.stopped_for_money else 0


def _poc2_score(arguments: argparse.Namespace) -> int:
    """Hold a run of the second trial against the blind readings."""
    run_dir = DEFAULT_POC2_DIR / RUNS_FOLDER / arguments.run_name
    spec = FIGURES[arguments.figure]
    readings: Path = arguments.readings or POC2_READINGS[spec.key]
    days = score_figure(spec.key, readings, run_dir)
    kinds = score_kinds(arguments.kinds, run_dir)
    figure_file, kind_file = write_score(run_dir, spec.key, days, kinds)

    print(f"Run: {arguments.run_name}")
    print(f"Readings of {spec.name}: {len(days):,}")
    for verdict in Agreement:
        count = sum(1 for each in days if each.verdict is verdict)
        # Only a figure of a period has a quarter inside a longer row.
        if count or verdict is not Agreement.INSIDE_LONGER:
            print(f"  {verdict.value}: {count:,}")
    print(f"Readings of the kind of company: {len(kinds):,}")
    for verdict in (Agreement.AGREES, Agreement.DIFFERS, Agreement.NOT_IN_RUN):
        print(f"  {verdict.value}: {sum(1 for each in kinds if each.verdict is verdict):,}")
    print(f"Every reading of {spec.name}: {figure_file}")
    print(f"Every reading of the kind: {kind_file}")
    return 0


def _poc2_rate(arguments: argparse.Namespace) -> int:
    """Work out the tax rate of every fiscal year from two saved runs of the second trial."""
    runs = DEFAULT_POC2_DIR / RUNS_FOLDER
    # Each figure is asked in a conversation of its own, and often in a run
    # of its own, so the two runs are named apart.
    name: str = arguments.name or f"{arguments.pretax_run}_{arguments.tax_run}"
    rates = rates_of_runs(runs / arguments.pretax_run, runs / arguments.tax_run)
    path = write_rates(DEFAULT_POC2_DIR / WORKED_FOLDER / name, rates)

    print(f"Pretax income: the run {arguments.pretax_run}")
    print(f"Income tax: the run {arguments.tax_run}")
    print(f"Fiscal years: {len(rates):,}")
    print(f"  with a rate: {sum(1 for each in rates if each.rate is not None):,}")
    for reason in NoRate:
        print(f"  {reason.value}: {sum(1 for each in rates if each.reason is reason):,}")
    print(f"The tax rate of every fiscal year: {path}")
    return 0


# The runs the six figures of the return on capital are taken from: the option
# that names each, which is the name ``SixRuns`` has for it, and the figure,
# whose description says what it is called and what names its file in a run.
_POC2_RETURN_RUNS: tuple[tuple[str, FigureSpec], ...] = (
    ("operating", OPERATING_PROFIT),
    ("pretax", PRETAX_INCOME),
    ("tax", INCOME_TAX),
    ("debt", TOTAL_DEBT),
    ("cash", CASH),
    ("equity", EQUITY),
)
# The run revenue is taken from: the operating margin of gate 5 holds it
# against the operating profit of the run named above.
_POC2_REVENUE_RUN: str = "revenue"
# The run net income is taken from: gate 10 reads it alone (ADR 0156).
_POC2_NET_INCOME_RUN: str = "net_income"
# The run operating cash flow is taken from: the cash conversion of gates 6
# and 7 holds it against the net income of the run named above (ADR 0158).
_POC2_OPERATING_CASH_FLOW_RUN: str = "operating_cash_flow"
# The run depreciation and amortisation is taken from: the leverage of gate
# 8 adds it to the operating profit, and holds the debt less the cash of
# the runs named above against the two (ADR 0160).
_POC2_DEPRECIATION_RUN: str = "depreciation"
# The run interest expense is taken from: the interest cover of gate 9 holds
# the operating profit of the run named above against it (ADR 0163).
_POC2_INTEREST_RUN: str = "interest"
# The run cost of revenue is taken from: the gross margin of gates 3 and 4
# takes it off the revenue of the run named above, and reads the operating
# profit in its place where the answer is 'none' (ADR 0167).
_POC2_COST_OF_REVENUE_RUN: str = "cost_of_revenue"
# The run the share count is taken from: gate 11 reads it alone, the newest
# fiscal year against the fifth before it (ADR 0170).
_POC2_SHARE_COUNT_RUN: str = "share_count"
# Every run the gates' figures are taken from, in the order they are printed
# in: the name the command's arguments hold each under, less its `_run`, and
# the figure.
_POC2_GATE_RUNS: tuple[tuple[str, FigureSpec], ...] = (
    *_POC2_RETURN_RUNS,
    (_POC2_REVENUE_RUN, REVENUE),
    (_POC2_NET_INCOME_RUN, NET_INCOME),
    (_POC2_OPERATING_CASH_FLOW_RUN, OPERATING_CASH_FLOW),
    (_POC2_DEPRECIATION_RUN, DEPRECIATION),
    (_POC2_INTEREST_RUN, INTEREST_EXPENSE),
    (_POC2_COST_OF_REVENUE_RUN, COST_OF_REVENUE),
    (_POC2_SHARE_COUNT_RUN, SHARE_COUNT),
)


def _poc2_gates(arguments: argparse.Namespace) -> int:
    """Work out gates 1 to 11 and 13 from thirteen saved runs of the second trial."""
    runs = DEFAULT_POC2_DIR / RUNS_FOLDER
    # Each figure is asked in a conversation of its own, and often in a run
    # of its own, so the thirteen runs are named apart.
    named_runs: dict[str, str] = {
        option: getattr(arguments, f"{option}_run") for option, _ in _POC2_GATE_RUNS
    }
    years = returns_of_runs(
        SixRuns(**{option: runs / named_runs[option] for option, _ in _POC2_RETURN_RUNS})
    )
    margins = margins_of_runs(runs / named_runs["operating"], runs / named_runs[_POC2_REVENUE_RUN])
    net_income = net_income_of_run(runs / named_runs[_POC2_NET_INCOME_RUN])
    conversions = conversions_of_runs(
        runs / named_runs[_POC2_NET_INCOME_RUN], runs / named_runs[_POC2_OPERATING_CASH_FLOW_RUN]
    )
    leverages = leverages_of_runs(
        runs / named_runs["operating"],
        runs / named_runs[_POC2_DEPRECIATION_RUN],
        runs / named_runs["debt"],
        runs / named_runs["cash"],
    )
    covers = interest_covers_of_runs(
        runs / named_runs["operating"], runs / named_runs[_POC2_INTEREST_RUN]
    )
    grossed = gross_margins_of_runs(
        runs / named_runs[_POC2_REVENUE_RUN],
        runs / named_runs[_POC2_COST_OF_REVENUE_RUN],
        runs / named_runs["operating"],
    )
    counted = share_count_of_run(runs / named_runs[_POC2_SHARE_COUNT_RUN])
    results = gates_of(years, margins, net_income, conversions, leverages, covers, grossed, counted)
    # What none of the above read (ADR 0162): the figures of the answers
    # their runs did not keep, in the order the runs are named in.
    unread: list[Unread] = [
        each
        for option, spec in _POC2_GATE_RUNS
        for each in unread_of(runs / named_runs[option], spec.key, spec.name)
    ]
    # Everything is read before anything is written: a run that cannot be
    # read leaves no folder behind.
    folder = DEFAULT_POC2_DIR / WORKED_FOLDER / arguments.name
    returns_file = write_returns(folder, years)
    margins_file = write_margins(folder, margins)
    grossed_file = write_gross_margins(folder, grossed)
    conversions_file = write_conversions(folder, conversions)
    leverage_file = write_leverages(folder, leverages)
    covers_file = write_interest_covers(folder, covers)
    unread_file = write_unread(folder, unread)
    gates_file = write_gates(folder, results)

    for option, spec in _POC2_GATE_RUNS:
        print(f"{spec.name.capitalize()}: the run {named_runs[option]}")
    print(f"Figures left unread, their answer not kept: {len(unread):,}")
    # Net income is a run of its own, and may hold companies the run of
    # operating profit does not, and so is the share count: the three counts
    # of years are said apart.
    print(f"Companies: {len({each.number for each in results}):,}")
    print(f"Fiscal years of operating profit: {len(years):,}")
    print(f"Fiscal years of net income: {len(net_income):,}")
    print(f"Fiscal years of the share count: {len(counted):,}")
    # The gates in the order they are worked out in, each once.
    for gate in dict.fromkeys(each.gate for each in results):
        counts = ", ".join(
            f"{sum(1 for each in results if each.gate == gate and each.verdict is verdict):,} "
            f"{verdict.value}"
            for verdict in GateVerdict
        )
        print(f"  {gate}: {counts}")
    print(f"The return of every fiscal year: {returns_file}")
    print(f"The margin of every fiscal year: {margins_file}")
    print(f"The gross margin of every fiscal year and of the twelve months: {grossed_file}")
    print(f"The cash conversion of every fiscal year and of the twelve months: {conversions_file}")
    print(f"The leverage of the twelve months: {leverage_file}")
    print(f"The interest cover of the twelve months: {covers_file}")
    print(f"The figures left unread: {unread_file}")
    print(f"The gates of every company: {gates_file}")
    return 0


def _add_poc2_commands(groups: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the commands of the second trial (ADR 0139)."""
    poc2 = groups.add_parser(
        "poc2", help="the second proof of concept: the agent names the lines of a figure"
    )
    commands = poc2.add_subparsers(dest="command", required=True, metavar="ACTION")
    names = ", ".join(company.name for company in KNOWN)
    run = commands.add_parser(
        "run",
        help="ask a model what kind a company is and which lines a figure of it is read from",
        description=(
            "Read the saved reports of some companies and hold conversations with a model of "
            "the Claude API for each: one decides what kind of company it is and whether it is "
            "left out, and one for each figure asked for names the lines the figure is read "
            "from. The model "
            "types no amount: code reads the amounts on every balance-sheet day of ten fiscal "
            "years, or for every quarter and year of them, raises its doubts, and keeps an "
            "answer only where nothing refuses it and "
            f"every doubt has a reason. Everything is written under {DEFAULT_POC2_DIR}/"
            f"{RUNS_FOLDER}/<run>; every request is written to "
            f"{DEFAULT_POC2_DIR / POC2_LEDGER_FILE}, and no request is made once that file "
            "reaches the limit. Running it again with the same run name asks nothing twice: a "
            "saved answer is judged again by code. Nothing is downloaded and no database is "
            "opened. It needs credentials for the Claude API: a sign-in made with "
            "`ant auth login`, or ANTHROPIC_API_KEY."
        ),
    )
    run.add_argument(
        "--model",
        choices=sorted(PRICES),
        default=DEFAULT_MODEL,
        help=f"the model to ask (default: {DEFAULT_MODEL})",
    )
    run.add_argument(
        "--effort",
        choices=EFFORTS,
        default=DEFAULT_EFFORT,
        help=f"how much the model spends on a reply (default: {DEFAULT_EFFORT})",
    )
    run.add_argument(
        "--max-tokens",
        type=_count_of("tokens"),
        default=DEFAULT_MAX_TOKENS,
        metavar="N",
        help=f"the most tokens a reply may be, thinking included (default: {DEFAULT_MAX_TOKENS})",
    )
    run.add_argument(
        "--run",
        # Not `run`: that name holds the function every command is run by.
        dest="run_name",
        default=None,
        metavar="NAME",
        help="the run's name, and its folder (default: the model with its effort)",
    )
    run.add_argument(
        "--limit-usd",
        type=_dollars,
        default=POC2_LIMIT,
        metavar="AMOUNT",
        help=f"the most the ledger may reach, over all runs (default: {POC2_LIMIT})",
    )
    run.add_argument(
        "--agents",
        type=_count_of("agents"),
        default=POC2_AGENTS,
        metavar="N",
        help=f"how many companies are worked at the same time (default: {POC2_AGENTS})",
    )
    run.add_argument(
        "--figure",
        action="append",
        choices=list(FIGURES),
        metavar="NAME",
        help=(
            "a figure to ask every company for; may be given more than once "
            f"(one of: {', '.join(FIGURES)}; default: {POC2_FIGURE})"
        ),
    )
    run.add_argument(
        "--no-kind",
        dest="asks_kind",
        action="store_false",
        help="hold no conversation on the kind of company: only those on the figures",
    )
    # Which companies a run works. One of the four has to be said: a run
    # spends money, and which companies it touches is never a default.
    which = run.add_mutually_exclusive_group(required=True)
    which.add_argument(
        "--company",
        action="append",
        choices=[company.name for company in KNOWN],
        metavar="NAME",
        help=f"work one company; may be given more than once (one of: {names})",
    )
    which.add_argument(
        "--sample",
        dest="which",
        action="store_const",
        const="sample",
        help=(
            "work the whole sample of the figures asked for: the picked companies and the "
            f"{len(DRAWN)} drawn"
        ),
    )
    which.add_argument(
        "--picked",
        dest="which",
        action="store_const",
        const="picked",
        help=(
            f"work the companies of the sample that were picked, which are tuned on: {_POC2_PICKED}"
        ),
    )
    which.add_argument(
        "--drawn",
        dest="which",
        action="store_const",
        const="drawn",
        help=f"work the {len(DRAWN)} companies of the sample that were drawn at random",
    )
    run.set_defaults(run=_poc2_run)

    score = commands.add_parser(
        "score",
        help="hold a run of the second trial against the blind readings",
        description=(
            "Hold one figure of a run and its kinds of company against the blind readings: "
            "figures read from the printed pages before the first run. Two amounts agree "
            "within 5%. Each reading is marked as agreeing, differing, or not in the run, and "
            "the marks are written into the run's folder. No model is asked."
        ),
    )
    score.add_argument(
        "--run", dest="run_name", required=True, metavar="NAME", help="the run to hold against them"
    )
    score.add_argument(
        "--figure",
        choices=list(FIGURES),
        default=POC2_FIGURE,
        metavar="NAME",
        help=f"the figure to score (one of: {', '.join(FIGURES)}; default: {POC2_FIGURE})",
    )
    score.add_argument(
        "--readings",
        type=Path,
        default=None,
        metavar="PATH",
        help=(
            "the blind readings of the figure (default: "
            + ", ".join(f"{path} for {figure}" for figure, path in POC2_READINGS.items())
            + ")"
        ),
    )
    score.add_argument(
        "--kinds",
        type=Path,
        default=POC2_KIND_READINGS,
        metavar="PATH",
        help=f"the blind readings of the kind of company (default: {POC2_KIND_READINGS})",
    )
    score.set_defaults(run=_poc2_score)

    rate = commands.add_parser(
        "rate",
        help="work out the tax rate of every fiscal year from two saved runs",
        description=(
            "Divide the income tax of each fiscal year by its pretax income, both as two saved "
            "runs read them (ADR 0149). A year has a rate where its pretax income is above zero "
            "and its tax is from zero to half of it. Any other year has none, and one reason: "
            "`missing` where a figure has no amount, `loss` where the pretax income is zero or "
            "below, `benefit` where the tax is below zero, `above` where the tax is more than "
            "half the pretax income. One row a fiscal year is written to "
            f"{DEFAULT_POC2_DIR}/{WORKED_FOLDER}/<name>/tax_rate.csv. No model is asked."
        ),
    )
    rate.add_argument(
        "--pretax-run",
        required=True,
        metavar="NAME",
        help="the run pretax income is taken from",
    )
    rate.add_argument(
        "--tax-run",
        required=True,
        metavar="NAME",
        help="the run income tax is taken from; it may be the same run",
    )
    rate.add_argument(
        "--name",
        default=None,
        metavar="NAME",
        help="the folder the rates are written to (default: the two runs' names joined by `_`)",
    )
    rate.set_defaults(run=_poc2_rate)

    gates = commands.add_parser(
        "gates",
        help="work out gates 1 to 11 and 13 of the screen from thirteen saved runs",
        description=(
            "Work out the return on capital of each fiscal year and the three gates that read "
            "it (ADR 0150), from six saved runs: operating profit, pretax income, income tax, "
            "total debt, cash and equity; and the operating margin of each fiscal year and "
            "gate 5, which reads it (ADR 0154), from the run of operating profit and a seventh, "
            "of revenue. A year's return is its operating profit after tax "
            "over the average of debt plus equity less cash at its two ends. A year without a "
            "tax rate of its own is taxed at 0% for a loss before tax or a tax benefit, and at "
            "50% for a tax above half the pretax income. Gate 1 passes with seven of the ten "
            "newest fiscal years above 12%, gate 2 where every one of them is at least 7%, and "
            "gate 13 where the rise in after-tax operating profit over five years is at least "
            "12% of the rise in invested capital. A profitable year on no capital clears the "
            "limits of gates 1 and 2, and capital that did not rise passes gate 13 where the "
            "profit rose. A year's margin is its operating profit over its revenue, and gate 5 "
            "passes where every one of the seven newest fiscal years is at least 5%; a year "
            "whose revenue is zero or below has no margin and fails it. Gate 10 (ADR 0156) "
            "reads an eighth run, of net income, and passes where none of the ten newest fiscal "
            "years is below zero. Gates 6 and 7 (ADR 0158) read a ninth, of operating cash "
            "flow: a period's cash conversion is its operating cash flow over its net income. "
            "Gate 6 passes where that of the newest twelve months is at least 0.90, and fails "
            "where they hold no profit; gate 7 passes where the middle value of the ten newest "
            "fiscal years is at least 0.90, a year without a profit left out. Gate 8 (ADR "
            "0160) reads a tenth, of depreciation and amortisation: a company's leverage is "
            "its total debt less its cash on the last day of the newest twelve months, over "
            "their operating profit plus their depreciation and amortisation. It passes where "
            "that is at most 2.5, and where the cash is at or above the debt, whatever the "
            "earnings; it fails where there is net debt and the earnings are zero or below. "
            "Gate 9 (ADR 0163) reads an eleventh, of interest expense: a company's interest "
            "cover is the operating profit of the newest twelve months over their interest "
            "expense. It passes where that is at least 6, where no interest is charged, and, "
            "with the interest not read, where the leverage is at most 1.5 or the cash is at "
            "or above the debt. "
            "Gates 3 and 4 (ADR 0167) read a twelfth, of cost of revenue: a period's gross "
            "margin is its revenue less its cost of revenue, over its revenue. Gate 3 passes "
            "where that of the newest twelve months is at least 35%, and gate 4 where the "
            "margins of the ten newest fiscal years spread around their average by at most 7 "
            "points. A company whose answer says that no cost of revenue can be read is read "
            "by its operating margin against the same limits, in every period a gate reads "
            "where one of them has none. "
            "Gate 11 (ADR 0170) reads a thirteenth, of the share count: it passes where the "
            "average diluted count of the newest fiscal year is at most 1% a year above that "
            "of the fifth fiscal year before it, and a count that fell passes. "
            "A gate is "
            "`not_worked_out` for a company with too few fiscal years, or where a figure its "
            "verdict turns on has no amount. A figure whose answer its run did not keep has "
            "none (ADR 0162), and is listed in refused.csv. One row a fiscal year is written to "
            f"{DEFAULT_POC2_DIR}/{WORKED_FOLDER}/<name>/returns.csv and to margins.csv beside "
            "it, one row a fiscal year and one for the twelve months to gross_margins.csv and "
            "to conversions.csv, one "
            "row a company's twelve months to leverage.csv and to interest_cover.csv, and one "
            "row a company and gate to gates.csv. No model is asked."
        ),
    )
    for option, spec in _POC2_GATE_RUNS:
        gates.add_argument(
            # A flag is written with hyphens; the arguments hold it under
            # the same name with underscores.
            f"--{option.replace('_', '-')}-run",
            required=True,
            metavar="NAME",
            help=f"the run {spec.name} is taken from",
        )
    gates.add_argument(
        "--name",
        required=True,
        metavar="NAME",
        help=(
            "the folder the returns, the margins, the gross margins, the conversions, the "
            "leverage, the interest cover, the figures left unread and the gates are written to"
        ),
    )
    gates.set_defaults(run=_poc2_gates)


def _dollars(text: str) -> Decimal:
    """Read a limit in US dollars, which must be above zero."""
    try:
        amount = Decimal(text)
    except InvalidOperation:
        amount = Decimal(0)
    if not amount.is_finite() or amount <= 0:
        raise argparse.ArgumentTypeError(f"'{text}' is not an amount of dollars above zero")
    return amount


def _count_of(what: str) -> Callable[[str], int]:
    """Return the reader of a whole number of something, which must be at least one.

    Args:
        what: What is counted, in the plural, for the words of a refusal:
            `processes`, `companies`, `tokens`.
    """

    def read(text: str) -> int:
        try:
            count = int(text)
        except ValueError:
            count = 0
        if count < 1:
            raise argparse.ArgumentTypeError(f"'{text}' is not a number of {what} (1 or more)")
        return count

    return read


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
            "Download the pinned SEC holdings filing of the iShares MSCI World fund (URTH) if "
            f"it is not in {DEFAULT_FILINGS_DIR} yet, and load its companies and securities "
            "into the database, together with the fund, its holding lines and the securities "
            "of the hand-kept list. The lines that were not loaded and the cases left for an "
            f"agent are written to {DEFAULT_OUTPUT_DIR}. Running it again adds nothing."
        ),
    )
    _add_database_option(universe_load)
    universe_load.set_defaults(run=_universe_load)

    sources = groups.add_parser("sources", help="download companies' filings from their sources")
    sources_commands = sources.add_subparsers(dest="command", required=True, metavar="ACTION")
    sources_download = sources_commands.add_parser(
        "download",
        help="download the yearly and quarterly reports of the universe's companies from the SEC",
        description=(
            "Find each company of the universe at the SEC, list its yearly and quarterly "
            "reports filed since 2016, and save the tagged data of each one as a zip under "
            f"{DEFAULT_SOURCES_DIR}. For a report without tagged statements the company's "
            "pages are saved too, and for every report of a US company; one saved "
            "without its pages gets them added. Nothing is written to the database. How each "
            "security was found, and what is saved for each filing, is written to "
            f"{DEFAULT_REPORTS_DIR}. "
            "Running it again fetches only what is missing."
        ),
    )
    _add_database_option(sources_download)
    sources_download.add_argument(
        "--limit",
        type=_count_of("companies"),
        default=None,
        metavar="N",
        help=(
            "download the filings of N companies only, spread evenly over those found, for a "
            "trial run; the lists are still brought up to date in full"
        ),
    )
    sources_download.add_argument(
        "--poc-only",
        action="store_true",
        help=(
            "download the filings of the proof of concept's companies only; what the other "
            "companies filed since the last run waits for a run without this flag; the lists "
            "are still brought up to date in full"
        ),
    )
    sources_download.set_defaults(run=_sources_download)

    statements = groups.add_parser("statements", help="load companies' statements")
    statements_commands = statements.add_subparsers(dest="command", required=True, metavar="ACTION")
    statements_load = statements_commands.add_parser(
        "load",
        help="read the saved SEC reports into documents, facts and figures",
        description=(
            f"Read every saved report with tagged statements under {DEFAULT_SOURCES_DIR} and "
            "fill the documents, the facts they state, the fiscal years, the figures and the "
            "share counts, in one transaction: the tables are emptied and filled again. "
            "Nothing is downloaded. What a person or an agent has to look at is written to "
            f"{STATEMENTS_REPORTS_DIR}. Running it again gives the same tables."
        ),
    )
    _add_database_option(statements_load)
    statements_load.add_argument(
        "--processes",
        type=_count_of("processes"),
        default=None,
        metavar="N",
        help="read the reports in N processes (default: one per core)",
    )
    statements_load.set_defaults(run=_statements_load)

    poc = groups.add_parser("poc", help="the proof of concept of an agent that repairs figures")
    poc_commands = poc.add_subparsers(dest="command", required=True, metavar="ACTION")
    names = ", ".join(company.name for company in COMPANIES)
    poc_check = poc_commands.add_parser(
        "check",
        help="load the trial's companies with the plain load and check what the screen reads",
        description=(
            f"Read the saved yearly and quarterly reports of the trial's {len(COMPANIES)} "
            f"companies under {DEFAULT_SOURCES_DIR}, make their figures with the plain load, one "
            "row per quarter, and check them against what the screen's gates read. Nothing is "
            "downloaded, no model is asked and no database is opened. The rows the agent wrote "
            f"and code kept are read from {DEFAULT_POC_DIR} and applied. The figures, the "
            f"problems and the state of each gate are written to {DEFAULT_POC_DIR}. Running "
            "it again writes the same files."
        ),
    )
    poc_check.set_defaults(run=_poc_check)

    poc_score = poc_commands.add_parser(
        "score",
        help="hold the plain load, or a run of the agent, against the answer key",
        description=(
            "Load the companies the answer key is about, with the rows of a run where one is "
            "named, and hold their figures against the key: figures read in the pages the "
            "companies filed. Each row of the key is marked right, wrong, or absent, which is "
            "no amount "
            f"where the report prints one. The marks are written to score.csv, under "
            f"{DEFAULT_POC_DIR} for the plain load and under the run's folder for a run. "
            "Nothing is downloaded and no model is asked."
        ),
    )
    poc_score.add_argument(
        "--run",
        dest="run_name",
        default=None,
        metavar="NAME",
        help="the run whose rows are applied (default: none, the plain load)",
    )
    poc_score.set_defaults(run=_poc_score)

    poc_fix = poc_commands.add_parser(
        "fix",
        help="give each problem of the trial's companies to a model, and keep the rows that hold",
        description=(
            "Load and check the trial's companies, and give each case, one company and one "
            "figure, to a model of the Claude API. The model looks at the statements as "
            "printed and answers with rows that name lines and hold no amount; code tries "
            "each answer and keeps it only when its check holds. A case not settled is "
            f"listed for a person. Everything is written under {DEFAULT_POC_DIR}/runs/<run>; "
            f"every request is written to {DEFAULT_POC_DIR / LEDGER_FILE}, and no request is "
            "made once that file reaches the limit. Several companies are worked at the "
            "same time, each by one agent, and the cases of one company one after another; "
            "the files are the same however many agents work. A company whose work fails is "
            "told with its reason, and the others are worked all the same. Running it again "
            "with the same run name goes on where it stopped and asks nothing twice. With "
            "--all-us it works every US company of the universe, which it reads from the "
            "database; without it the database is not opened. It needs "
            "credentials for the Claude API: a sign-in made with `ant auth login`, or "
            "ANTHROPIC_API_KEY."
        ),
    )
    poc_fix.add_argument(
        "--model",
        choices=sorted(PRICES),
        default=DEFAULT_MODEL,
        help=f"the model to ask (default: {DEFAULT_MODEL})",
    )
    poc_fix.add_argument(
        "--effort",
        choices=EFFORTS,
        default=DEFAULT_EFFORT,
        help=f"how much the model spends on a reply (default: {DEFAULT_EFFORT})",
    )
    poc_fix.add_argument(
        "--max-tokens",
        type=_count_of("tokens"),
        default=DEFAULT_MAX_TOKENS,
        metavar="N",
        help=(
            "the most tokens a reply may be, thinking included; a reply that reaches it is cut "
            f"off and its case is not settled (default: {DEFAULT_MAX_TOKENS})"
        ),
    )
    poc_fix.add_argument(
        "--run",
        # Not `run`: that name holds the function every command is run by.
        dest="run_name",
        default=None,
        metavar="NAME",
        help=(
            "the run's name, and its folder (default: the model with the effort, and with the "
            "cap of a reply where that is not the default)"
        ),
    )
    poc_fix.add_argument(
        "--limit-usd",
        type=_dollars,
        default=DEFAULT_LIMIT,
        metavar="AMOUNT",
        help=f"the most the ledger may reach, over all runs (default: {DEFAULT_LIMIT})",
    )
    poc_fix.add_argument(
        "--agents",
        type=_count_of("agents"),
        default=AGENTS_SIDE_BY_SIDE,
        metavar="N",
        help=(
            "how many companies are worked at the same time; with 1 they are worked one after "
            f"another (default: {AGENTS_SIDE_BY_SIDE})"
        ),
    )
    # Which companies a run works: the trial's, some of them, or every US
    # company. The last two are not given together: a name is a company of
    # the trial's (ADR 0091).
    which = poc_fix.add_mutually_exclusive_group()
    which.add_argument(
        "--company",
        action="append",
        choices=[company.name for company in COMPANIES],
        metavar="NAME",
        help=f"work one company only; may be given more than once (one of: {names})",
    )
    which.add_argument(
        "--all-us",
        action="store_true",
        help=(
            f"work every US company of the universe in place of the trial's {len(COMPANIES)}: "
            "each company whose every ISIN begins with US, that is found at the SEC, and of "
            "which a 10-K is saved. The list is read from the database and the saved lists, "
            "with no request"
        ),
    )
    _add_database_option(poc_fix)
    poc_fix.set_defaults(run=_poc_fix)
    _add_poc2_commands(groups)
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
