"""Checks that the layers import only what the dependency rules allow (Section 4.2.3)."""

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


def imported_names(path: Path) -> set[str]:
    """Fully qualified names imported by a module (``from a import b`` gives a and a.b)."""
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def violations(package: str, forbidden: list[str]) -> list[str]:
    found = []
    for path in (APP / package).rglob("*.py"):
        for name in imported_names(path):
            if any(name == f or name.startswith(f + ".") for f in forbidden):
                found.append(f"{path.relative_to(APP)} imports {name}")
    return found


def test_layers_import_only_what_the_rules_allow():
    problems = [v for pkg, rules in FORBIDDEN_IMPORTS.items() for v in violations(pkg, rules)]
    assert not problems, "\n".join(problems)


def test_only_repositories_build_sql_queries():
    outside = [p for p in APP.rglob("*.py") if "repositories" not in p.parts]
    builders = {"sqlalchemy.select", "sqlalchemy.text", "sqlalchemy.insert", "sqlalchemy.update"}
    problems = [
        f"{p.relative_to(APP)} imports {name}"
        for p in outside
        for name in imported_names(p) & builders
    ]
    assert not problems, "\n".join(problems)
