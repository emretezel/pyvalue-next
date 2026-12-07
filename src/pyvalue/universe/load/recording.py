"""Recording: the funds and their lines, as the filings state them (ADR 0017, ADR 0021).

The third of the load's three parts. It writes one ``fund`` row per fund and
one ``holding`` row per line that was loaded, each pointing at the instrument
its line was loaded as. A line that was not loaded gets no row.

Author: Emre Tezel
"""

import re
from collections.abc import Callable, Sequence

from pyvalue.db import Fund, Holding, UnitOfWork
from pyvalue.identifiers import is_valid_lei
from pyvalue.universe.filing.holdings import FundHoldings, HoldingLine
from pyvalue.universe.load.sorting import Candidate

# A CUSIP is nine characters: letters, digits and three special signs. The
# ``holding`` table accepts nothing else, so a value of another shape is
# stored as no value: it is a typing error or a placeholder, not an
# identifier. A SEDOL needs no such filter: the adapter hands over a valid
# one or none (ADR 0044).
_CUSIP_SHAPE: re.Pattern[str] = re.compile(r"[A-Z0-9*@#]{9}")


def _fitting(value: str | None, shape: re.Pattern[str]) -> str | None:
    """Return a value that has the given shape, and ``None`` for any other."""
    return value if value is not None and shape.fullmatch(value) else None


def _holding(fund: str, line: HoldingLine, instrument_id: int) -> Holding:
    """Build the ``holding`` row of one loaded line (ADR 0017, ADR 0021, ADR 0022).

    The row records what the fund's filing says, so the ISIN, the name and
    the identifier are the filed ones, not the decided ones: a receipt read as
    its ordinary share keeps the receipt's ISIN, which is how the row shows
    that the fund holds a receipt.

    Args:
        fund: The code of the fund whose filing holds the line.
        line: A line with a valid ISIN: one that ``sort_lines`` made a
            candidate.
        instrument_id: The instrument the line was loaded as.
    """
    # Guaranteed by the sorting; the assertion says so to the reader and to
    # the type checker.
    assert line.isin is not None
    return Holding(
        fund_code=fund,
        line_number=line.number,
        instrument_id=instrument_id,
        isin=line.isin,
        issuer_name=line.issuer_name.strip(),
        title=line.title.strip() or None,
        # A filed identifier that fails its check digits is a typing error
        # (ADR 0009); the row then says that the line gave none.
        lei=line.lei if line.lei is not None and is_valid_lei(line.lei) else None,
        cusip=_fitting(line.cusip, _CUSIP_SHAPE),
        # The adapter hands over a valid SEDOL or none (ADR 0044).
        sedol=line.sedol,
        asset_category=line.category,
        currency=line.currency,
    )


def record(
    work: UnitOfWork,
    funds: Sequence[FundHoldings],
    placed: Sequence[Candidate],
    instrument_id: Callable[[str], int],
) -> tuple[Holding, ...]:
    """Write the funds, and the lines of theirs that were loaded.

    Args:
        work: The unit of work of the load, so that what is placed and what
            is recorded is saved together or not at all (ADR 0009).
        funds: The funds, in the order of loading.
        placed: The lines that were loaded, in whatever order the load
            reached them.
        instrument_id: Returns the id of the instrument with a given ISIN.
            Every instrument of a loaded line exists by now.

    Returns:
        The ``holding`` rows that were written.
    """
    # Each loaded line points at the instrument it was loaded as: for a
    # receipt read as its ordinary share that is the share, found by the
    # candidate's ISIN, while the row keeps the ISIN the fund filed.
    rows = tuple(
        _holding(candidate.fund, candidate.line, instrument_id(candidate.isin))
        for candidate in placed
    )
    for holdings in funds:
        definition = holdings.fund
        work.funds.save(
            Fund(
                fund_code=definition.code,
                name=definition.name,
                sec_series_id=definition.series_id,
                sec_filing_number=definition.filing_number,
                holdings_date=definition.holdings_date,
            )
        )
        # The rows of a fund are a copy of its filing: replaced as a whole, so
        # a line the filing no longer has does not linger.
        work.holdings.remove_of_fund(definition.code)
    # Written in the order of the filings, whatever order the lines were
    # reached in.
    fund_order = {holdings.fund.code: position for position, holdings in enumerate(funds)}
    for row in sorted(rows, key=lambda row: (fund_order[row.fund_code], row.line_number)):
        work.holdings.add(row)
    return rows
