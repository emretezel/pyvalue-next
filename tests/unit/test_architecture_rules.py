"""Tests that pin the structural rules of ``docs/architecture.md``.

These rules are easy to state and easy to break without noticing, so they are
checked on every run instead of being left to review.

Author: Emre Tezel
"""

import ast
import sqlite3
from pathlib import Path

import pyvalue.db
from pyvalue.db.repository import Repository

# Repository root: tests/unit/test_architecture_rules.py -> tests/unit -> tests -> root.
_REPO_ROOT: Path = Path(__file__).resolve().parents[2]
_SOURCE: Path = _REPO_ROOT / "src" / "pyvalue"
_DATABASE_PACKAGE: Path = _SOURCE / "db"
_TABLE_DOCS: Path = _REPO_ROOT / "docs" / "database"


def _imports_sqlite3(module: Path) -> bool:
    """Say whether a module imports ``sqlite3`` in any form."""
    tree = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(
            alias.name.split(".")[0] == "sqlite3" for alias in node.names
        ):
            return True
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "sqlite3":
            return True
    return False


def test_only_the_database_package_imports_sqlite3() -> None:
    """One home for database access: every other package calls ``pyvalue.db``."""
    offenders = [
        str(module.relative_to(_REPO_ROOT))
        for module in sorted(_SOURCE.rglob("*.py"))
        if _DATABASE_PACKAGE not in module.parents and _imports_sqlite3(module)
    ]

    assert offenders == [], f"sqlite3 is imported outside pyvalue.db: {offenders}"


def test_the_import_check_can_see_an_import() -> None:
    """Guard the guard: the database package itself must be reported as importing sqlite3."""
    assert _imports_sqlite3(_DATABASE_PACKAGE / "connection.py")


def test_every_table_has_a_documentation_file(migrated_db: sqlite3.Connection) -> None:
    """``docs/database/`` holds one file per table of the current schema."""
    tables = [
        str(name)
        for (name,) in migrated_db.execute(
            "SELECT name FROM sqlite_schema "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]

    missing = [table for table in tables if not (_TABLE_DOCS / f"{table}.md").is_file()]
    assert missing == [], f"tables without a file under docs/database/: {missing}"


def test_no_documentation_file_describes_a_table_that_is_gone(
    migrated_db: sqlite3.Connection,
) -> None:
    """A dropped or renamed table must not leave its old file behind."""
    tables = {
        str(name)
        for (name,) in migrated_db.execute(
            "SELECT name FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    }

    # README.md is the folder's overview, not a table.
    stale = sorted(
        file.stem
        for file in _TABLE_DOCS.glob("*.md")
        if file.name != "README.md" and file.stem not in tables
    )
    assert stale == [], f"files under docs/database/ for tables that do not exist: {stale}"


def test_every_view_is_documented_with_a_table_it_reads(migrated_db: sqlite3.Connection) -> None:
    """A view has no file of its own; it is described in the files of its tables."""
    views = [
        str(name)
        for (name,) in migrated_db.execute(
            "SELECT name FROM sqlite_schema WHERE type = 'view' ORDER BY name"
        )
    ]
    documentation = "\n".join(
        file.read_text(encoding="utf-8") for file in sorted(_TABLE_DOCS.glob("*.md"))
    )

    missing = [view for view in views if f"`{view}`" not in documentation]
    assert missing == [], f"views not mentioned under docs/database/: {missing}"


def _inner_database_imports(module: Path) -> list[str]:
    """Return the modules inside ``pyvalue.db`` that a module imports by name."""
    tree = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names if alias.name.startswith("pyvalue.db."))
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("pyvalue.db."):
            found.append(node.module or "")
    return found


def test_other_packages_enter_the_database_package_through_its_front_door() -> None:
    """One door: outside ``pyvalue.db``, only the names the package exports are imported."""
    offenders = {
        str(module.relative_to(_REPO_ROOT)): _inner_database_imports(module)
        for module in sorted(_SOURCE.rglob("*.py"))
        if _DATABASE_PACKAGE not in module.parents and _inner_database_imports(module)
    }

    assert offenders == {}, f"modules inside pyvalue.db are imported from outside: {offenders}"


def test_the_front_door_check_can_see_an_inner_import() -> None:
    """Guard the guard: inside the package, modules do import each other by name."""
    assert _inner_database_imports(_DATABASE_PACKAGE / "unit_of_work.py")


def test_the_database_package_hands_out_no_connection() -> None:
    """A component never sees a connection (ADR 0008), so ``connect`` is not exported."""
    assert "connect" not in pyvalue.db.__all__
    assert "Database" in pyvalue.db.__all__


def test_every_repository_owns_one_existing_table(migrated_db: sqlite3.Connection) -> None:
    """One repository class per table (ADR 0008): no table has two, none is made up."""
    tables = {
        str(name)
        for (name,) in migrated_db.execute(
            "SELECT name FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    }
    # Importing pyvalue.db has defined every repository class there is.
    owned = sorted(repository.table for repository in Repository.__subclasses__())

    assert owned, "no repository class was found"
    assert set(owned) <= tables, f"repositories for tables that do not exist: {owned}"
    assert len(owned) == len(set(owned)), f"a table has two repository classes: {owned}"


def test_a_repository_is_named_after_its_table() -> None:
    """The class for ``company_source`` is ``CompanySourceRepository``."""
    for repository in Repository.__subclasses__():
        expected = "".join(part.capitalize() for part in repository.table.split("_")) + "Repository"

        assert repository.__name__ == expected


# --- The package structure (ADR 0047) --------------------------------------------------------

# The libraries that make a request. One module may import them.
_NETWORK_LIBRARIES: frozenset[str] = frozenset({"urllib.request", "http.client", "socket"})
_THE_MODULE_THAT_DOWNLOADS: Path = _SOURCE / "sources" / "http.py"

# The library that asks a model. One other module may import it: it asks a
# model and downloads nothing (ADR 0068).
_MODEL_LIBRARY: str = "anthropic"
_THE_MODULE_THAT_ASKS_A_MODEL: Path = _SOURCE / "poc" / "agent" / "model.py"

# Which package may call which. An arrow is added here on purpose and never as
# a side effect of a change elsewhere: a new one is a decision (ADR 0047). The
# statements load calls the database and the sources, as the universe load
# does, and the command line calls it (ADR 0055). The proof of concept reads
# saved reports through the sources and takes the statements' figure names,
# period arithmetic and pure checks; of the database it uses the name of how
# a row was found, and opens none (ADR 0068). The second trial calls into the
# first, whose load, loop, ledger and page readers it uses as they are, and
# reads saved reports through the sources; it opens no database (ADR 0139).
_ARROWS: dict[str, frozenset[str]] = {
    "cli": frozenset({"db", "poc", "poc2", "sources", "statements", "universe"}),
    "universe": frozenset({"db", "sources"}),
    "statements": frozenset({"db", "sources"}),
    "poc": frozenset({"db", "sources", "statements"}),
    "poc2": frozenset({"poc", "sources", "statements"}),
    "sources": frozenset({"db"}),
    "db": frozenset(),
}

# The one module at the top level that a single package uses: the settings
# are read where a command starts.
_USED_BY_ONE_PACKAGE_ON_PURPOSE: frozenset[str] = frozenset({"config"})


def _imported_names(module: Path) -> set[str]:
    """Return every dotted name a module imports, a relative import written out in full.

    ``from a.b import c`` gives both ``a.b`` and ``a.b.c``, because ``c`` may
    be a module.
    """
    tree = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
    package = ("pyvalue", *module.relative_to(_SOURCE).parts[:-1])
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            # One dot is the module's own package, each further dot one level up.
            base = ".".join(package[: len(package) - (node.level - 1)]) if node.level else ""
            name = ".".join(part for part in (base, node.module or "") if part)
            found.add(name)
            found.update(f"{name}.{alias.name}" for alias in node.names)
    return found


def _packages() -> set[str]:
    """Return the packages directly under ``pyvalue``."""
    return {path.name for path in _SOURCE.iterdir() if (path / "__init__.py").is_file()}


def _top_level_modules() -> set[str]:
    """Return the modules directly under ``pyvalue``, its own ``__init__`` aside."""
    return {path.stem for path in _SOURCE.glob("*.py") if path.stem != "__init__"}


def _uses() -> dict[str, set[str]]:
    """Return, for each package and each top-level module, the others it imports."""
    parts = _packages() | _top_level_modules()
    uses: dict[str, set[str]] = {part: set() for part in parts}
    for module in sorted(_SOURCE.rglob("*.py")):
        relative = module.relative_to(_SOURCE).parts
        own = relative[0] if len(relative) > 1 else module.stem
        if own not in parts:
            # The package's own ``__init__``, which imports nothing of pyvalue.
            continue
        for name in _imported_names(module):
            pieces = name.split(".")
            if pieces[0] == "pyvalue" and len(pieces) > 1 and pieces[1] in parts - {own}:
                uses[own].add(pieces[1])
    return uses


def test_only_one_module_imports_the_network_libraries() -> None:
    """One package downloads: every request goes through ``pyvalue.sources.http``."""
    offenders = [
        str(module.relative_to(_REPO_ROOT))
        for module in sorted(_SOURCE.rglob("*.py"))
        if module != _THE_MODULE_THAT_DOWNLOADS and _imported_names(module) & _NETWORK_LIBRARIES
    ]

    assert offenders == [], (
        f"a network library is imported outside pyvalue.sources.http: {offenders}"
    )


def test_only_one_module_imports_anthropics_library() -> None:
    """One module asks a model: every request to the Claude API goes through it (ADR 0068)."""
    offenders = [
        str(module.relative_to(_REPO_ROOT))
        for module in sorted(_SOURCE.rglob("*.py"))
        if module != _THE_MODULE_THAT_ASKS_A_MODEL
        and any(name.split(".")[0] == _MODEL_LIBRARY for name in _imported_names(module))
    ]

    assert offenders == [], (
        f"{_MODEL_LIBRARY} is imported outside pyvalue.poc.agent.model: {offenders}"
    )
    # Guard the guard: the module that asks a model must be seen importing it.
    assert any(
        name.split(".")[0] == _MODEL_LIBRARY
        for name in _imported_names(_THE_MODULE_THAT_ASKS_A_MODEL)
    )


def test_the_network_check_can_see_an_import() -> None:
    """Guard the guard: the module that downloads must be seen importing them."""
    assert _imported_names(_THE_MODULE_THAT_DOWNLOADS) & _NETWORK_LIBRARIES


def test_a_module_at_the_top_level_is_needed_by_two_packages() -> None:
    """What one package alone uses belongs inside that package.

    A package needs a top-level module when it imports it, or imports another
    top-level module that needs it. This is the check that would have caught
    the shared modules left at the top when their other users were deleted.
    """
    uses = _uses()
    top = _top_level_modules()
    needed_by: dict[str, set[str]] = {module: set() for module in top}
    for package in _packages():
        reached: set[str] = set()
        waiting = sorted(uses[package] & top)
        while waiting:
            module = waiting.pop()
            if module not in reached:
                reached.add(module)
                waiting.extend(sorted(uses[module] & top))
        for module in reached:
            needed_by[module].add(package)

    alone = {
        module: sorted(packages)
        for module, packages in sorted(needed_by.items())
        if len(packages) < 2 and module not in _USED_BY_ONE_PACKAGE_ON_PURPOSE
    }
    assert alone == {}, f"top-level modules that fewer than two packages need: {alone}"
    # The exception is still one: when a second package reads the settings,
    # the module has earned its place and comes off the list.
    assert {module: needed_by[module] for module in _USED_BY_ONE_PACKAGE_ON_PURPOSE} == {
        "config": {"cli"}
    }


def test_packages_call_each_other_only_along_the_agreed_arrows() -> None:
    """Command line, then the universe load and the sources, then the database."""
    uses = _uses()
    packages = _packages()

    assert packages == set(_ARROWS), "a package was added or removed: say here what it may call"
    wrong = {
        package: sorted((uses[package] & packages) - _ARROWS[package])
        for package in sorted(packages)
        if (uses[package] & packages) - _ARROWS[package]
    }
    assert wrong == {}, f"imports between packages that no arrow allows: {wrong}"


def test_a_module_at_the_top_level_imports_no_package() -> None:
    """What is shared depends on nothing but what else is shared."""
    uses = _uses()
    wrong = {
        module: sorted(uses[module] & _packages())
        for module in sorted(_top_level_modules())
        if uses[module] & _packages()
    }

    assert wrong == {}, f"top-level modules that import a package: {wrong}"


def test_the_arrow_check_can_see_an_import() -> None:
    """Guard the guard: the universe load is seen calling the database and the sources."""
    assert {"db", "sources"} <= _uses()["universe"]
