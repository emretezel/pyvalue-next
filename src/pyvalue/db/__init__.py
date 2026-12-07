"""The pyvalue database: the unit of work, the repositories and the migrations.

This package is the only place in pyvalue that imports ``sqlite3`` or contains
SQL (see ``docs/architecture.md`` and ADR 0008). Other packages import the
names exported here and nothing from the modules inside: they open a
``Database``, ask it for a unit of work, and reach the tables through the
repositories of that unit of work.

Author: Emre Tezel
"""

from pyvalue.db.connection import DEFAULT_DATABASE_PATH
from pyvalue.db.documents.company_source import CompanySource, CompanySourceRepository
from pyvalue.db.documents.document import Document, DocumentKind, DocumentRepository
from pyvalue.db.documents.reported_fact import (
    Consolidation,
    ReportedFact,
    ReportedFactRepository,
)
from pyvalue.db.documents.source import Source, SourceRepository
from pyvalue.db.errors import ConstraintError, DatabaseError
from pyvalue.db.migrate import (
    Migration,
    MigrationError,
    MigrationReport,
    load_migrations,
    migrate,
    packaged_migrations,
)
from pyvalue.db.statements.figure_source import FigureSource, FigureSourceRepository
from pyvalue.db.statements.fiscal_year import FiscalYear, FiscalYearRepository
from pyvalue.db.statements.share_count import ShareCount, ShareCountRepository
from pyvalue.db.statements.statement_figure import (
    FoundAs,
    StatementFigure,
    StatementFigureRepository,
)
from pyvalue.db.unit_of_work import Database, UnitOfWork
from pyvalue.db.universe.company import Company, CompanyRepository
from pyvalue.db.universe.fund import Fund, FundRepository
from pyvalue.db.universe.holding import Holding, HoldingRepository
from pyvalue.db.universe.instrument import Instrument, InstrumentRepository

__all__ = [
    "DEFAULT_DATABASE_PATH",
    "Company",
    "CompanyRepository",
    "CompanySource",
    "CompanySourceRepository",
    "Consolidation",
    "ConstraintError",
    "Database",
    "DatabaseError",
    "Document",
    "DocumentKind",
    "DocumentRepository",
    "FigureSource",
    "FigureSourceRepository",
    "FiscalYear",
    "FiscalYearRepository",
    "FoundAs",
    "Fund",
    "FundRepository",
    "Holding",
    "HoldingRepository",
    "Instrument",
    "InstrumentRepository",
    "Migration",
    "MigrationError",
    "MigrationReport",
    "ReportedFact",
    "ReportedFactRepository",
    "ShareCount",
    "ShareCountRepository",
    "Source",
    "SourceRepository",
    "StatementFigure",
    "StatementFigureRepository",
    "UnitOfWork",
    "load_migrations",
    "migrate",
    "packaged_migrations",
]
