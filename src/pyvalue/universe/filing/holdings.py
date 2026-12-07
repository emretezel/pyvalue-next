"""The common holding line, and what a sponsor's adapter is.

A fund's holdings come from its SEC filing. The form is the same for every
fund company (sponsor), but what a sponsor puts into the fields the form
leaves open differs. An adapter knows one sponsor's habits and hands the load
the same kind of line whatever the sponsor. The load sees only what is
defined here (ADR 0016, ADR 0044).

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from pyvalue.universe.filing.nport import FiledLine
from pyvalue.universe.funds import FundDefinition


@dataclass(frozen=True, slots=True)
class HoldingLine:
    """One holding of a fund, as its filing states it, in the shape every sponsor shares.

    Attributes:
        number: The line's position in the filing, counted from 1.
        issuer_name: The name of the issuer, as filed.
        title: The title of the security; empty when the filing gives none.
        lei: The issuer's legal-entity identifier as filed; ``None`` when the
            filing gives none. It is not yet checked for its check digits.
        isin: The security's ISIN as filed; ``None`` when the line carries
            none.
        cusip: The security's CUSIP as filed; ``None`` when the filing gives
            none.
        category: The form's asset category code, such as ``EC``, or
            ``OTHER`` for the conditional category.
        category_label: The filer's own label for a line in the conditional
            category, such as ``ADR``; ``None`` for every other line.
        currency: The ISO 4217 code of the currency the fund holds the line
            in.
        sedol: The SEDOL of the line: the code of the security on the one
            market the fund holds it on. The adapter promises a valid one,
            check digit included, or ``None`` where the filing gives none.
    """

    number: int
    issuer_name: str
    title: str
    lei: str | None
    isin: str | None
    cusip: str | None
    category: str
    category_label: str | None
    currency: str
    sedol: str | None


@dataclass(frozen=True, slots=True)
class FundHoldings:
    """The holdings of one fund, ready for the load.

    Attributes:
        fund: The fund.
        lines: Every line of the fund's filing, in the order of the filing.
    """

    fund: FundDefinition
    lines: tuple[HoldingLine, ...]


# What a sponsor's adapter is: it takes a fund and the lines of its SEC
# filing, in order, and returns the fund's holdings as common lines, one per
# filed line in the same order. It says what the sponsor means by the fields
# the form leaves open, and raises ``UniverseError`` when the filing no
# longer means what the adapter takes it to mean.
#
# The filing is all an adapter reads: no sponsor's own file is fetched any
# more (ADR 0044), which is why a plain function is enough.
type SponsorAdapter = Callable[[FundDefinition, Sequence[FiledLine]], FundHoldings]
