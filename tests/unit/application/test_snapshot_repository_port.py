"""Pruebas del puerto SnapshotRepository (append-only)."""

from __future__ import annotations

import ast
import inspect
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

import ami_next.application as application_pkg
from ami_next.application.ports.snapshot_repository import (
    DuplicateSnapshotError,
    SnapshotRepository,
)
from ami_next.domain.errors import (
    DomainError,
    SnapshotIntegrityError,
    SnapshotValidationError,
)
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.open_candle import OpenCandle
from ami_next.domain.models.preview import MarketPreview
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog


class InMemorySnapshotRepository:
    """Fake en memoria: vive solo en tests, nunca en src/."""

    def __init__(self) -> None:
        self._por_id: dict[str, MarketSnapshot] = {}

    def add(self, snapshot: MarketSnapshot) -> None:
        if type(snapshot) is not MarketSnapshot:
            raise SnapshotValidationError(
                "snapshot: se exige MarketSnapshot exacto (MarketPreview no es persistible)"
            )
        if snapshot.snapshot_id in self._por_id:
            raise DuplicateSnapshotError(snapshot.snapshot_id)
        if any(
            existente.content_hash == snapshot.content_hash
            for existente in self._por_id.values()
        ):
            raise DuplicateSnapshotError(snapshot.content_hash)
        self._por_id[snapshot.snapshot_id] = snapshot

    def get(self, snapshot_id: str) -> MarketSnapshot | None:
        snapshot = self._por_id.get(snapshot_id)
        if snapshot is None:
            return None
        if snapshot.recomputed_hash() != snapshot.content_hash:
            raise SnapshotIntegrityError(snapshot_id)
        return snapshot


class _SoloAdd:
    def add(self, snapshot: MarketSnapshot) -> None:
        return None


def _t(hora: int, minuto: int = 0) -> datetime:
    return datetime(2026, 1, 1, hora, minuto, tzinfo=timezone.utc)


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
        bars_used=1,
        provenance=_provenance(),
        is_simulated=False,
    )


def _snapshot() -> MarketSnapshot:
    vela = Candle(
        open_time_utc=_t(0),
        close_time_utc=_t(1),
        available_at_utc=_t(1),
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("99"),
        close=Decimal("103.5"),
        volume=Decimal("10"),
        currency="USD",
        provider="proveedor_prueba",
        is_simulated=False,
    )
    factory = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1h",)),
    )
    return factory.build(
        symbol="BTCUSDT",
        interval="1h",
        bars=(vela,),
        provider="proveedor_prueba",
        provenance=_provenance(),
        quality=_quality(),
        as_of_utc=_t(3),
        ingested_at_utc=_t(2, 5),
        is_simulated=False,
    )


def test_fake_en_memoria_cumple_el_protocolo() -> None:
    assert isinstance(InMemorySnapshotRepository(), SnapshotRepository)


def test_objeto_que_solo_tiene_add_no_cumple_el_protocolo() -> None:
    assert isinstance(_SoloAdd(), SnapshotRepository) is False


def test_protocolo_no_define_update_ni_delete() -> None:
    assert hasattr(SnapshotRepository, "update") is False
    assert hasattr(SnapshotRepository, "delete") is False
    nombres = {nombre for nombre, _ in inspect.getmembers(SnapshotRepository)}
    assert "update" not in nombres
    assert "delete" not in nombres


def test_duplicate_snapshot_error_hereda_de_domain_error() -> None:
    assert issubclass(DuplicateSnapshotError, DomainError)
    assert isinstance(DuplicateSnapshotError("x"), DomainError)


def test_application_no_importa_infraestructura_ni_modulos_prohibidos() -> None:
    raiz = Path(application_pkg.__file__).parent
    archivos = sorted(raiz.rglob("*.py"))
    assert archivos

    prohibidos = {"sqlite3", "os", "pathlib", "time", "requests", "fastapi"}

    for archivo in archivos:
        arbol = ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Import):
                for alias in nodo.names:
                    nombre = alias.name
                    assert not nombre.startswith("ami_next.infrastructure"), (
                        f"{archivo}: importa {nombre}"
                    )
                    assert nombre.split(".")[0] not in prohibidos, (
                        f"{archivo}: importa {nombre}"
                    )
            elif isinstance(nodo, ast.ImportFrom):
                modulo = nodo.module or ""
                assert not modulo.startswith("ami_next.infrastructure"), (
                    f"{archivo}: importa desde {modulo}"
                )
                assert modulo.split(".")[0] not in prohibidos, (
                    f"{archivo}: importa desde {modulo}"
                )
            elif isinstance(nodo, ast.Attribute):
                assert nodo.attr not in {"now", "utcnow"}, (
                    f"{archivo}: usa atributo {nodo.attr}"
                )


def test_add_y_get_devuelven_el_mismo_content_hash() -> None:
    repositorio = InMemorySnapshotRepository()
    snapshot = _snapshot()

    repositorio.add(snapshot)
    recuperado = repositorio.get(snapshot.snapshot_id)

    assert recuperado is not None
    assert recuperado.content_hash == snapshot.content_hash


def test_get_devuelve_none_si_no_existe() -> None:
    repositorio = InMemorySnapshotRepository()

    assert repositorio.get("snap-inexistente") is None


def test_add_dos_veces_lanza_duplicate_snapshot_error() -> None:
    repositorio = InMemorySnapshotRepository()
    snapshot = _snapshot()

    repositorio.add(snapshot)

    with pytest.raises(DuplicateSnapshotError):
        repositorio.add(snapshot)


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
        contract_version="0.1.0", interval_catalog=IntervalCatalog(("1h",))
    )
    return factory.build_preview(
        symbol="BTCUSDT",
        interval="1h",
        open_bar=bar,
        as_of_utc=_t(0, 30),
        ttl_seconds=60,
    )


def test_fake_rechaza_market_preview() -> None:
    repositorio = InMemorySnapshotRepository()
    with pytest.raises(SnapshotValidationError, match="MarketSnapshot"):
        repositorio.add(_preview())  # type: ignore[arg-type]
