"""Repositorio SQLite append-only minimo para MarketSnapshot (F1)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Mapping

from ami_next.application.ports.clock import Clock
from ami_next.application.ports.snapshot_repository import DuplicateSnapshotError
from ami_next.domain import canonical
from ami_next.domain.errors import (
    CanonicalizationError,
    SnapshotIntegrityError,
    SnapshotValidationError,
)
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.temporal import require_utc

_INSERT_SQL = """
INSERT INTO snapshots (
    snapshot_id,
    content_hash,
    contract_version,
    symbol,
    interval,
    market_ts_utc,
    as_of_utc,
    is_simulated,
    payload,
    payload_sha256,
    created_at_utc
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

_SELECT_SQL = """
SELECT
    snapshot_id,
    content_hash,
    contract_version,
    symbol,
    interval,
    market_ts_utc,
    as_of_utc,
    is_simulated,
    payload,
    payload_sha256
FROM snapshots
WHERE snapshot_id = ?
"""


def _reject_float(value: str) -> Any:
    raise SnapshotIntegrityError(f"payload: numero no permitido: {value}")


class SqliteSnapshotRepository:
    """Almacen SQLite append-only; no expone update ni delete."""

    def __init__(self, connection: sqlite3.Connection, clock: Clock) -> None:
        self._connection = connection
        self._clock = clock

    def add(self, snapshot: MarketSnapshot) -> None:
        """Inserta un snapshot nuevo o lanza DuplicateSnapshotError."""
        if type(snapshot) is not MarketSnapshot:
            raise SnapshotValidationError(
                "snapshot: se exige MarketSnapshot exacto (MarketPreview no es persistible)"
            )
        raw_payload = snapshot.payload()
        payload_json = canonical.canonical_json(raw_payload)
        canonical_payload = canonical.to_canonical(raw_payload)

        created_at = self._clock.now_utc()
        require_utc(created_at, "created_at_utc")
        created_at_text = canonical.to_canonical(created_at)

        payload_sha256 = snapshot.content_hash.removeprefix("sha256:")
        parameters = (
            snapshot.snapshot_id,
            snapshot.content_hash,
            canonical_payload["contract_version"],
            canonical_payload["symbol"],
            canonical_payload["interval"],
            canonical_payload["market_ts_utc"],
            canonical_payload["as_of_utc"],
            1 if canonical_payload["is_simulated"] is True else 0,
            payload_json,
            payload_sha256,
            created_at_text,
        )
        try:
            with self._connection:
                self._connection.execute(_INSERT_SQL, parameters)
        except sqlite3.IntegrityError as exc:
            message = str(exc)
            if "UNIQUE" in message or "PRIMARY KEY" in message:
                raise DuplicateSnapshotError(message) from exc
            raise

    def get(self, snapshot_id: str) -> MarketSnapshot | None:
        """Lee y verifica un snapshot; devuelve None si no existe."""
        if type(snapshot_id) is not str or not snapshot_id:
            raise SnapshotValidationError(
                "snapshot_id: se exige str no vacio de tipo exacto"
            )
        row = self._connection.execute(_SELECT_SQL, (snapshot_id,)).fetchone()
        if row is None:
            return None

        (
            stored_snapshot_id,
            stored_content_hash,
            stored_contract_version,
            stored_symbol,
            stored_interval,
            stored_market_ts_utc,
            stored_as_of_utc,
            stored_is_simulated,
            payload_text,
            stored_payload_sha256,
        ) = row

        try:
            payload = json.loads(
                payload_text,
                parse_float=_reject_float,
                parse_constant=_reject_float,
            )
        except json.JSONDecodeError as exc:
            raise SnapshotIntegrityError("payload: JSON invalido") from exc
        except TypeError as exc:
            raise SnapshotIntegrityError("payload: texto invalido") from exc

        if not isinstance(payload, Mapping):
            raise SnapshotIntegrityError("payload: se exige objeto JSON")

        try:
            recomputed_content_hash = canonical.content_hash(payload)
        except CanonicalizationError as exc:
            raise SnapshotIntegrityError(
                "payload: no se puede recalcular el hash"
            ) from exc
        recomputed_sha256 = recomputed_content_hash.removeprefix("sha256:")

        if stored_payload_sha256 != recomputed_sha256:
            raise SnapshotIntegrityError(
                "payload_sha256 no coincide con el payload almacenado"
            )
        if stored_content_hash != recomputed_content_hash:
            raise SnapshotIntegrityError(
                "content_hash no coincide con el payload almacenado"
            )

        column_pairs = (
            ("contract_version", stored_contract_version),
            ("symbol", stored_symbol),
            ("interval", stored_interval),
            ("market_ts_utc", stored_market_ts_utc),
            ("as_of_utc", stored_as_of_utc),
        )
        for field, stored_value in column_pairs:
            if field not in payload or stored_value != payload[field]:
                raise SnapshotIntegrityError(
                    f"{field}: la columna no coincide con el payload"
                )

        if "is_simulated" not in payload:
            raise SnapshotIntegrityError("is_simulated: falta en el payload")
        if type(payload["is_simulated"]) is not bool:
            raise SnapshotIntegrityError(
                "is_simulated: el payload no contiene bool exacto"
            )
        expected_is_simulated = 1 if payload["is_simulated"] else 0
        if stored_is_simulated != expected_is_simulated:
            raise SnapshotIntegrityError(
                "is_simulated: la columna no coincide con el payload"
            )

        return SnapshotFactory.rehydrate(
            payload,
            snapshot_id=stored_snapshot_id,
            content_hash=stored_content_hash,
        )
