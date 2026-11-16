"""Checks the dependency rules between packages (NFR-MAI-01).

Arrows may only point downwards: api -> services -> repositories -> models. A layer
must never import from a layer above it, and only the repositories may use SQLAlchemy
sessions or queries. If someone breaks the rule, this test fails.
"""

import ast
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "app"

FORBIDDEN_IMPORTS = {
    "models": ["app.repositories", "app.services", "app.api", "app.schemas", "fastapi"],
    "repositories": ["app.services", "app.api", "app.schemas", "fastapi"],
    "services": ["app.api", "fastapi", "sqlalchemy"],
    "schemas": ["app.repositories", "app.services", "app.api", "sqlalchemy"],
    "api": ["sqlalchemy.select", "app.models.base"],
}


def imported_modules(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def test_layers_respect_the_dependency_rules():
    violations = []
    for package, forbidden in FORBIDDEN_IMPORTS.items():
        for path in (APP / package).rglob("*.py"):
            for module in imported_modules(path):
                for prefix in forbidden:
                    if module == prefix or module.startswith(prefix + "."):
                        violations.append(f"{path.relative_to(APP)} imports {module}")
    assert not violations, "\n".join(violations)


def test_only_repositories_and_core_create_sql_statements():
    offenders = []
    for path in APP.rglob("*.py"):
        top = path.relative_to(APP).parts[0]
        if top in {"repositories", "models"} or path.name in {"database.py"}:
            continue
        if "select(" in path.read_text() and "sqlalchemy" in path.read_text():
            offenders.append(str(path.relative_to(APP)))
    assert not offenders, offenders
