"""The universe load from start to finish: obtain the filings, load, write the output.

This is the one function the command line calls (ADR 0009).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from pyvalue.db import Database
from pyvalue.sources.sec.source import SOURCE_FOLDER, Fetch
from pyvalue.sources.sec.source import fetch as fetch_from_sec
from pyvalue.sources.store import DEFAULT_SOURCES_DIR, funds_folder
from pyvalue.universe.decisions.added import Addition, packaged_additions
from pyvalue.universe.decisions.excluded import Exclusion, packaged_exclusions
from pyvalue.universe.decisions.lei import LeiDecision, packaged_lei_decisions
from pyvalue.universe.decisions.name import NameDecision, packaged_name_decisions
from pyvalue.universe.decisions.ordinary_share import OrdinaryShare, packaged_ordinary_shares
from pyvalue.universe.filing.holdings import FundHoldings, SponsorAdapter
from pyvalue.universe.filing.ishares import ishares_holdings
from pyvalue.universe.filing.pinned import download_filing, read_pinned_filing
from pyvalue.universe.funds import FUNDS, FundDefinition, Sponsor
from pyvalue.universe.load import LoadResult, load_holdings
from pyvalue.universe.output import OutputFiles, write_output

# Relative on purpose, like the database path: both folders belong to the
# folder pyvalue is run from, under `data/`, which is never committed. They
# sit in its two halves (ADR 0045): the filing under `sources/`, with
# everything else that was downloaded, and the output under `reports/`, with
# everything else a run writes for a person to read. Where under `sources/`
# is the store's to say (ADR 0047).
DEFAULT_FILINGS_DIR: Path = funds_folder(DEFAULT_SOURCES_DIR, SOURCE_FOLDER)
DEFAULT_OUTPUT_DIR: Path = Path("data") / "reports" / "universe"

# The adapter of each fund sponsor (ADR 0016, ADR 0044). An adapter reads
# nothing but the lines it is handed, so there is nothing to set up from the
# command line. A test makes sure every fund's sponsor is here.
ADAPTERS: Mapping[Sponsor, SponsorAdapter] = {Sponsor.ISHARES: ishares_holdings}


@dataclass(frozen=True, slots=True)
class UniverseLoad:
    """What one run of the universe load did.

    Attributes:
        downloaded: The funds whose filing this run fetched from the SEC. A
            fund whose filing was already in the folder is not listed.
        result: What the load did to the database.
        output: Where the load output was written.
    """

    downloaded: tuple[FundDefinition, ...]
    result: LoadResult
    output: OutputFiles


def load_universe(
    database: Database,
    filings_dir: Path,
    output_dir: Path,
    user_agent: Callable[[], str],
    fetch: Fetch = fetch_from_sec,
    lei_decisions: Sequence[LeiDecision] | None = None,
    name_decisions: Sequence[NameDecision] | None = None,
    exclusions: Sequence[Exclusion] | None = None,
    ordinary_shares: Sequence[OrdinaryShare] | None = None,
    additions: Sequence[Addition] | None = None,
) -> UniverseLoad:
    """Load the pinned filings of the funds into the database.

    Args:
        database: The database to load into.
        filings_dir: Where the filings are kept. A filing that is missing
            there is downloaded into it.
        output_dir: Where the two output files are written.
        user_agent: Returns the contact string the SEC asks for. It is called
            only if a filing has to be downloaded, so a run on files that are
            already there needs no setting. It is handed to the SEC download
            and to nothing else.
        fetch: What performs a download from the SEC. Tests pass their own.
        lei_decisions: The decisions on legal-entity identifiers to apply.
            Defaults to the ones shipped with the package (ADR 0010); tests
            pass their own.
        name_decisions: The decisions on company names to apply. Defaults
            to the ones shipped with the package (ADR 0012); tests pass
            their own.
        exclusions: The securities to keep out of the universe. Defaults
            to the ones shipped with the package (ADR 0013); tests pass
            their own.
        ordinary_shares: The receipts to read as their ordinary share.
            Defaults to the ones shipped with the package (ADR 0015);
            tests pass their own.
        additions: The securities to add by hand. Defaults to the ones
            shipped with the package (ADR 0039). Unlike the other four, this
            list acts whatever the filings hold, so a test that does not
            mean it passes its own.

    Returns:
        What was downloaded, what the load did and where its output is.

    Raises:
        SourceError: If a filing cannot be downloaded or saved.
        FilingError: If a filing is not the pinned one.
        UniverseError: If a decisions file is invalid, a filing no longer
            means what its sponsor's adapter takes it to mean, the load
            cannot handle a line, or the output cannot be written.
        DatabaseError: If the database is not ready or refuses a row.
    """
    # Read before anything is fetched: a broken decisions file should stop the
    # run at once, not after the downloads.
    if lei_decisions is None:
        lei_decisions = packaged_lei_decisions()
    if name_decisions is None:
        name_decisions = packaged_name_decisions()
    if exclusions is None:
        exclusions = packaged_exclusions()
    if ordinary_shares is None:
        ordinary_shares = packaged_ordinary_shares()
    if additions is None:
        additions = packaged_additions()

    downloaded: list[FundDefinition] = []
    funds: list[FundHoldings] = []
    for fund in FUNDS:
        path = filings_dir / fund.filing_file_name
        if not path.is_file():
            download_filing(fund, path, user_agent(), fetch)
            downloaded.append(fund)
        adapter = ADAPTERS[fund.sponsor]
        funds.append(adapter(fund, read_pinned_filing(path, fund)))

    result = load_holdings(
        database, funds, lei_decisions, name_decisions, exclusions, ordinary_shares, additions
    )
    # Written only after the load is saved, so the files never describe a load
    # that was rolled back.
    output = write_output(result, output_dir)
    return UniverseLoad(
        downloaded=tuple(downloaded),
        result=result,
        output=output,
    )
