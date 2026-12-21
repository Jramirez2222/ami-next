"""Pruebas de empaquetado minimo de F1."""

from __future__ import annotations

import tomllib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _pyproject() -> dict:
    pyproject_path = PROJECT_ROOT / "pyproject.toml"
    return tomllib.loads(pyproject_path.read_text(encoding="utf-8"))


def test_pyproject_declara_schema_sql_como_package_data() -> None:
    data = _pyproject()

    package_data = data["tool"]["setuptools"]["package-data"]
    assert package_data["ami_next.infrastructure.persistence"] == ["schema.sql"]


def test_schema_sql_existe_en_el_paquete() -> None:
    schema_path = (
        PROJECT_ROOT
        / "src"
        / "ami_next"
        / "infrastructure"
        / "persistence"
        / "schema.sql"
    )
    assert schema_path.is_file()


def test_pyproject_mantiene_requires_python_y_sin_dependencias_runtime() -> None:
    data = _pyproject()
    project = data["project"]

    assert project["requires-python"] == ">=3.11"
    assert project["dependencies"] == []
