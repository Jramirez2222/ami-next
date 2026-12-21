"""Carga de fuentes reales para las pruebas de arquitectura."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PROJECT_ROOT / "src" / "ami_next"


def _load_python_tree(base: Path) -> dict[str, str]:
    sources: dict[str, str] = {}
    for path in sorted(base.rglob("*.py")):
        key = path.relative_to(PROJECT_ROOT).as_posix()
        sources[key] = path.read_text(encoding="utf-8")
    return sources


def load_sources(subdir: str = "") -> dict[str, str]:
    """Devuelve {ruta_relativa: codigo} de src/ami_next/<subdir>."""
    base = SRC_ROOT / subdir if subdir else SRC_ROOT
    return _load_python_tree(base)


def load_tests_sources() -> dict[str, str]:
    """Devuelve {ruta_relativa: codigo} de todos los .py bajo tests/."""
    return _load_python_tree(PROJECT_ROOT / "tests")
