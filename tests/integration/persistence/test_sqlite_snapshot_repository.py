"""Pruebas de integracion de SqliteSnapshotRepository (F1)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterator

import pytest

from ami_next.application.ports.snapshot_repository import (
    DuplicateSnapshotError,
    SnapshotRepository,
)
from ami_next.domain.errors import SnapshotIntegrityError, SnapshotValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.open_candle import OpenCandle
from ami_next.domain.models.preview import MarketPreview
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog
from ami_next.infrastructure.persistence.sqlite_connection import (
    apply_schema,
    open_connection,
)
from ami_next.infrastructure.persistence.sqlite_snapshot_repository import (
    SqliteSnapshotRepository,
)


class FakeClock:
    """Reloj determinista: vive solo en tests."""

    def __init__(self, instante: datetime) -> None:
        self._instante = instante
        self.llamadas = 0

    def now_utc(self) -> datetime:
        self.llamadas += 1
        return self._instante


def _t(hora: int, minuto: int = 0, segundo: int = 0, micro: int = 0) -> datetime:
    return datetime(
        2026, 1, 1, hora, minuto, segundo, micro, tzinfo=timezone.utc
    )


def _vela(
    open_time: datetime,
    close_time: datetime,
    *,
    open_: str = "100",
    high: str = "105",
    low: str = "99",
    close: str = "103.5",
    volume: str = "10",
    provider: str = "proveedor_prueba",
) -> Candle:
    return Candle(
        open_time_utc=open_time,
        close_time_utc=close_time,
        available_at_utc=close_time,
        open=Decimal(open_),
        high=Decimal(high),
        low=Decimal(low),
        close=Decimal(close),
        volume=Decimal(volume),
        currency="USD",
        provider=provider,
        is_simulated=False,
    )


def _provenance() -> Provenance:
    return Provenance(
        source_type="observed",
        provider="proveedor_prueba",
        license="licencia_prueba",
        fetched_at_utc=_t(2),
        is_simulated=False,
    )


def _quality() -> QualityReport:
    return QualityReport(
        quality_status="ok",
        staleness_minutes=5,
        bars_used=2,
        provenance=_provenance(),
        is_simulated=False,
    )


def _snapshot(
    *,
    symbol: str = "BTCUSDT",
    close: str = "103.5",
    metadata: dict[str, Any] | None = None,
) -> MarketSnapshot:
    barras = (
        _vela(_t(0), _t(1), close="103.5", volume="10.00"),
        _vela(
            _t(1),
            _t(2),
            open_="103.5",
            high="106",
            low="102",
            close=close,
            volume="12.25",
        ),
    )
    factory = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1h", "1d")),
    )
    return factory.build(
        symbol=symbol,
        interval="1h",
        bars=barras,
        provider="proveedor_prueba",
        provenance=_provenance(),
        quality=_quality(),
        as_of_utc=_t(3),
        ingested_at_utc=_t(2, 5),
        is_simulated=False,
        metadata=metadata,
    )


@pytest.fixture
def entorno(
    tmp_path: Path,
) -> Iterator[tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock]]:
    db_path = tmp_path / "snapshots.sqlite3"
    clock = FakeClock(_t(6, 30, 15, 123456))
    connection = open_connection(db_path)
    apply_schema(connection, clock)
    repository = SqliteSnapshotRepository(connection, clock)
    try:
        yield connection, repository, clock
    finally:
        connection.close()


def _contar_snapshots(connection: sqlite3.Connection) -> int:
    row = connection.execute("SELECT COUNT(*) FROM snapshots").fetchone()
    assert row is not None
    return int(row[0])


# --- T-35: add/get con Decimal exacto y escala ---

def test_t35_add_y_get_conservan_content_hash_y_escala_decimal(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    _, repositorio, _ = entorno
    snapshot = _snapshot()

    repositorio.add(snapshot)
    recuperado = repositorio.get(snapshot.snapshot_id)

    assert recuperado is not None
    assert recuperado.content_hash == snapshot.content_hash
    assert recuperado.bars == snapshot.bars
    assert str(recuperado.bars[0].volume) == "10.00"
    assert recuperado.bars[0].volume.as_tuple().exponent == -2
    assert str(recuperado.bars[1].volume) == "12.25"


# --- T-36 y T-37: triggers append-only ---

def test_t36_update_directo_aborta_por_trigger(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    snapshot = _snapshot()
    repositorio.add(snapshot)

    with pytest.raises((sqlite3.IntegrityError, sqlite3.OperationalError)) as exc:
        conexion.execute(
            "UPDATE snapshots SET symbol = 'OTRO' WHERE snapshot_id = ?",
            (snapshot.snapshot_id,),
        )

    assert "append-only" in str(exc.value)
    conexion.rollback()


def test_t37_delete_directo_aborta_por_trigger(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    snapshot = _snapshot()
    repositorio.add(snapshot)

    with pytest.raises((sqlite3.IntegrityError, sqlite3.OperationalError)) as exc:
        conexion.execute(
            "DELETE FROM snapshots WHERE snapshot_id = ?",
            (snapshot.snapshot_id,),
        )

    assert "append-only" in str(exc.value)
    conexion.rollback()


# --- T-38: duplicados ---

def test_t38_add_dos_veces_lanza_duplicate_y_deja_una_fila(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    snapshot = _snapshot()

    repositorio.add(snapshot)

    with pytest.raises(DuplicateSnapshotError, match="UNIQUE"):
        repositorio.add(snapshot)

    assert _contar_snapshots(conexion) == 1


# --- T-39: alteraciones detectadas como SnapshotIntegrityError ---

def test_t39_payload_alterado_en_disco_lanza_snapshot_integrity_error(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    snapshot = _snapshot()
    repositorio.add(snapshot)

    conexion.execute("DROP TRIGGER snapshots_no_update")
    conexion.execute(
        "UPDATE snapshots SET payload = replace(payload, '103.5', '103.6') "
        "WHERE snapshot_id = ?",
        (snapshot.snapshot_id,),
    )
    conexion.commit()

    with pytest.raises(SnapshotIntegrityError, match="no coincide"):
        repositorio.get(snapshot.snapshot_id)


def test_t39b_symbol_alterado_en_columna_lanza_snapshot_integrity_error(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    snapshot = _snapshot()
    repositorio.add(snapshot)

    conexion.execute("DROP TRIGGER snapshots_no_update")
    conexion.execute(
        "UPDATE snapshots SET symbol = 'ETHUSDT' WHERE snapshot_id = ?",
        (snapshot.snapshot_id,),
    )
    conexion.commit()

    with pytest.raises(SnapshotIntegrityError, match="no coincide"):
        repositorio.get(snapshot.snapshot_id)


def test_t39c_payload_sha256_alterado_lanza_snapshot_integrity_error(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    snapshot = _snapshot()
    repositorio.add(snapshot)

    conexion.execute("DROP TRIGGER snapshots_no_update")
    conexion.execute(
        "UPDATE snapshots SET payload_sha256 = ? WHERE snapshot_id = ?",
        ("0" * 64, snapshot.snapshot_id),
    )
    conexion.commit()

    with pytest.raises(SnapshotIntegrityError, match="no coincide"):
        repositorio.get(snapshot.snapshot_id)


# --- Otras garantias del repositorio ---

def test_get_de_id_inexistente_devuelve_none(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    _, repositorio, _ = entorno

    assert repositorio.get("snap-inexistente") is None


def test_apply_schema_dos_veces_deja_una_sola_fila_de_version(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, _, clock = entorno

    apply_schema(conexion, clock)
    apply_schema(conexion, clock)

    row = conexion.execute("SELECT COUNT(*) FROM schema_version").fetchone()
    assert row is not None
    assert row[0] == 1


def test_created_at_utc_coincide_con_clock_y_no_con_ingested_at(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, clock = entorno
    snapshot = _snapshot()
    repositorio.add(snapshot)

    row = conexion.execute(
        "SELECT created_at_utc FROM snapshots WHERE snapshot_id = ?",
        (snapshot.snapshot_id,),
    ).fetchone()
    assert row is not None
    assert row[0] == "2026-01-01T06:30:15.123456Z"
    assert row[0] == clock.now_utc().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    assert row[0] != snapshot.ingested_at_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def test_open_connection_rechaza_path_vacio(tmp_path: Path) -> None:
    antes = sorted(tmp_path.iterdir())

    with pytest.raises(ValueError):
        open_connection("")

    assert sorted(tmp_path.iterdir()) == antes


def test_open_connection_activa_foreign_keys(tmp_path: Path) -> None:
    conexion = open_connection(tmp_path / "foreign_keys.sqlite3")
    try:
        row = conexion.execute("PRAGMA foreign_keys").fetchone()
        assert row is not None
        assert row[0] == 1
    finally:
        conexion.close()


def test_repositorio_cumple_puerto_snapshot_repository(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    _, repositorio, _ = entorno

    assert isinstance(repositorio, SnapshotRepository)


def test_segundo_snapshot_distinto_se_guarda_como_segunda_fila(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    primero = _snapshot()
    segundo = _snapshot(symbol="ETHUSDT", close="104.25")

    repositorio.add(primero)
    repositorio.add(segundo)

    assert _contar_snapshots(conexion) == 2
    recuperado = repositorio.get(segundo.snapshot_id)
    assert recuperado is not None
    assert recuperado.symbol == "ETHUSDT"
    assert recuperado.content_hash == segundo.content_hash


def _preview() -> MarketPreview:
    bar = OpenCandle(
        open_time_utc=_t(0),
        close_time_utc=_t(1),
        observed_at_utc=_t(0, 30),
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("99"),
        close=Decimal("103.5"),
        volume=Decimal("10"),
        currency="USD",
        provider="proveedor_prueba",
        is_simulated=False,
        is_preview=True,
    )
    factory = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1h", "1d")),
    )
    return factory.build_preview(
        symbol="BTCUSDT",
        interval="1h",
        open_bar=bar,
        as_of_utc=_t(0, 30),
        ttl_seconds=60,
    )


def test_add_preview_lanza_snapshot_validation_error_y_tabla_sigue_vacia(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    preview = _preview()

    with pytest.raises(SnapshotValidationError, match="MarketSnapshot"):
        repositorio.add(preview)  # type: ignore[arg-type]

    assert _contar_snapshots(conexion) == 0


def test_rehydrate_rechaza_payload_de_preview_por_claves_distintas() -> None:
    preview = _preview()

    with pytest.raises(SnapshotIntegrityError, match="claves no coinciden"):
        SnapshotFactory.rehydrate(
            preview.payload(),
            snapshot_id=preview.preview_id,
            content_hash="sha256:" + "0" * 64,
        )

def test_get_rechaza_snapshot_id_none(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    _, repositorio, _ = entorno
    with pytest.raises(SnapshotValidationError, match="snapshot_id"):
        repositorio.get(None)  # type: ignore[arg-type]


def test_get_rechaza_snapshot_id_no_str(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    _, repositorio, _ = entorno
    with pytest.raises(SnapshotValidationError, match="snapshot_id"):
        repositorio.get(123)  # type: ignore[arg-type]


def test_get_rechaza_snapshot_id_vacio(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    _, repositorio, _ = entorno
    with pytest.raises(SnapshotValidationError, match="snapshot_id"):
        repositorio.get("")


def test_get_rechaza_payload_no_json(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    snapshot = _snapshot()
    repositorio.add(snapshot)

    conexion.execute("DROP TRIGGER snapshots_no_update")
    conexion.execute(
        "UPDATE snapshots SET payload = ? WHERE snapshot_id = ?",
        ("{no-json", snapshot.snapshot_id),
    )
    conexion.commit()

    with pytest.raises(SnapshotIntegrityError, match="payload"):
        repositorio.get(snapshot.snapshot_id)


def test_get_rechaza_payload_json_lista(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    conexion, repositorio, _ = entorno
    snapshot = _snapshot()
    repositorio.add(snapshot)

    conexion.execute("DROP TRIGGER snapshots_no_update")
    conexion.execute(
        "UPDATE snapshots SET payload = ? WHERE snapshot_id = ?",
        ("[1, 2, 3]", snapshot.snapshot_id),
    )
    conexion.commit()

    with pytest.raises(SnapshotIntegrityError, match="payload"):
        repositorio.get(snapshot.snapshot_id)

def test_round_trip_con_calidad_y_provenance_nuevos(
    entorno: tuple[sqlite3.Connection, SqliteSnapshotRepository, FakeClock],
) -> None:
    _, repositorio, _ = entorno
    provenance = Provenance(
        source_type="derived",
        provider="proveedor_prueba",
        license="licencia_prueba",
        fetched_at_utc=_t(2),
        is_simulated=False,
    )
    quality = QualityReport(
        quality_status="delayed",
        staleness_minutes=5,
        bars_used=2,
        provenance=provenance,
        is_simulated=False,
        gaps_detected=1,
        duplicates_removed=0,
        limitations=("gap",),
    )
    snapshot = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1h", "1d")),
    ).build(
        symbol="BTCUSDT",
        interval="1h",
        bars=(
            _vela(_t(0), _t(1), close="103.5", volume="10.00"),
            _vela(_t(1), _t(2), open_="103.5", high="106", low="102", close="104", volume="12.25"),
        ),
        provider="proveedor_prueba",
        provenance=provenance,
        quality=quality,
        as_of_utc=_t(3),
        ingested_at_utc=_t(2, 5),
        is_simulated=False,
    )
    repositorio.add(snapshot)
    recuperado = repositorio.get(snapshot.snapshot_id)
    assert recuperado is not None
    assert recuperado.provenance == provenance
    assert recuperado.quality == quality
    assert recuperado.quality.limitations == ("gap",)
