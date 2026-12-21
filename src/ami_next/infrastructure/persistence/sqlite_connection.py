"""Conexion SQLite y aplicacion del esquema minimo de F1."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from ami_next.application.ports.clock import Clock
from ami_next.domain import canonical
from ami_next.domain.temporal import require_utc

_SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def open_connection(path: str | Path) -> sqlite3.Connection:
    """Abre o crea la base indicada sin crear directorios intermedios."""
    if isinstance(path, str) and not path.strip():
        raise ValueError("path: no puede estar vacio")
    if isinstance(path, bytes) and not path:
        raise ValueError("path: no puede estar vacio")
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def apply_schema(connection: sqlite3.Connection, clock: Clock) -> None:
    """Aplica schema.sql de forma idempotente y registra la version inicial."""
    schema_sql = _SCHEMA_PATH.read_text(encoding="utf-8")
    connection.executescript(schema_sql)

    row = connection.execute(
        "SELECT 1 FROM schema_version LIMIT 1"
    ).fetchone()
    if row is not None:
        return

    applied_at = clock.now_utc()
    require_utc(applied_at, "applied_at_utc")
    applied_at_text = canonical.to_canonical(applied_at)
    with connection:
        connection.execute(
            "INSERT INTO schema_version (version, applied_at) VALUES (?, ?)",
            (1, applied_at_text),
        )
