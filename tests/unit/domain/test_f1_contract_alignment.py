"""Pruebas nuevas de alineacion F1 (commit 2)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import MappingProxyType
from typing import Any

import pytest

from ami_next.domain.canonical import content_hash
from ami_next.domain.errors import (
    InsufficientQuality,
    SnapshotIntegrityError,
    SnapshotValidationError,
    ValidationError,
)
from ami_next.domain.freeze import deep_freeze
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.provenance import PROVENANCE_SOURCE_TYPES, Provenance
from ami_next.domain.models.quality import QUALITY_STATUSES, QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog

CATALOGO = IntervalCatalog(("1h", "1d"))


def _t(hora: int, minuto: int = 0, segundo: int = 0) -> datetime:
    return datetime(2026, 1, 1, hora, minuto, segundo, tzinfo=timezone.utc)


def _prov(**overrides: Any) -> Provenance:
    datos: dict[str, Any] = {
        "source_type": "observed",
        "provider": "proveedor_prueba",
        "license": "licencia_prueba",
        "fetched_at_utc": _t(2),
        "is_simulated": False,
    }
    datos.update(overrides)
    return Provenance(**datos)


def _qr(**overrides: Any) -> QualityReport:
    prov = overrides.pop("provenance", _prov(is_simulated=overrides.get("is_simulated", False)))
    datos: dict[str, Any] = {
        "quality_status": "ok",
        "staleness_minutes": 5,
        "bars_used": 2,
        "provenance": prov,
        "is_simulated": False,
        "gaps_detected": None,
        "duplicates_removed": None,
        "limitations": (),
    }
    datos.update(overrides)
    return QualityReport(**datos)


def _candle(open_h: int, close_h: int, *, provider: str = "proveedor_prueba", simulated: bool = False) -> Candle:
    return Candle(
        open_time_utc=_t(open_h),
        close_time_utc=_t(close_h),
        available_at_utc=_t(close_h),
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("99"),
        close=Decimal("103"),
        volume=Decimal("10"),
        currency="USD",
        provider=provider,
        is_simulated=simulated,
    )


def _factory() -> SnapshotFactory:
    return SnapshotFactory(contract_version="0.1.0", interval_catalog=CATALOGO)


def _build(**overrides: Any) -> MarketSnapshot:
    provider = overrides.get("provider", "proveedor_prueba")
    simulated = overrides.get("is_simulated", False)
    provenance = overrides.get("provenance", _prov(is_simulated=simulated, provider=provider))
    quality = overrides.get("quality", _qr(is_simulated=simulated, provenance=provenance))
    return _factory().build(
        symbol=overrides.get("symbol", "BTCUSDT"),
        interval=overrides.get("interval", "1h"),
        bars=overrides.get("bars", (_candle(0, 1, provider=provider, simulated=simulated), _candle(1, 2, provider=provider, simulated=simulated))),
        provider=provider,
        provenance=provenance,
        quality=quality,
        as_of_utc=overrides.get("as_of_utc", _t(3)),
        ingested_at_utc=overrides.get("ingested_at_utc", _t(2, 5)),
        is_simulated=simulated,
        metadata=overrides.get("metadata", None),
    )


# --- Provenance ---

def test_provenance_acepta_source_type_simulated_true() -> None:
    p = _prov(source_type="simulated", is_simulated=True)
    assert p.source_type == "simulated"


def test_provenance_rechaza_license_vacia() -> None:
    with pytest.raises(ValidationError, match="license"):
        _prov(license="")


def test_provenance_rechaza_license_con_espacios_extremos() -> None:
    with pytest.raises(ValidationError, match="license"):
        _prov(license=" licencia ")


# --- QualityReport ---

def test_quality_rechaza_limitations_lista() -> None:
    with pytest.raises(ValidationError, match="limitations"):
        _qr(limitations=["gap"])  # type: ignore[arg-type]


def test_quality_to_payload_tiene_8_campos() -> None:
    payload = _qr().to_payload()
    assert set(payload.keys()) == {
        "quality_status", "staleness_minutes", "bars_used", "provenance",
        "is_simulated", "gaps_detected", "duplicates_removed", "limitations",
    }
    assert payload["provenance"]["source_type"] == "observed"


# --- MarketSnapshot cross rules ---

def test_snapshot_rechaza_provenance_provider_distinto() -> None:
    with pytest.raises(SnapshotValidationError, match="provenance.provider"):
        _build(provenance=_prov(provider="otro"), quality=_qr(provenance=_prov(provider="otro")))


def test_snapshot_rechaza_quality_provenance_distinta() -> None:
    p1 = _prov(provider="proveedor_prueba")
    p2 = _prov(provider="proveedor_prueba", license="otra")
    with pytest.raises(SnapshotValidationError, match="quality.provenance"):
        _build(provenance=p1, quality=_qr(provenance=p2))


def test_snapshot_rechaza_is_simulated_desigual_provenance() -> None:
    # provenance simulated=True but snapshot False: provenance itself consistent
    p = _prov(source_type="simulated", is_simulated=True)
    q = QualityReport(quality_status="ok", staleness_minutes=5, bars_used=2, provenance=p, is_simulated=True)
    bars = (_candle(0,1,simulated=False), _candle(1,2,simulated=False))
    with pytest.raises(SnapshotValidationError, match="provenance.is_simulated"):
        _build(bars=bars, provenance=p, quality=q, is_simulated=False)


def test_snapshot_rechaza_is_simulated_desigual_quality() -> None:
    p = _prov(is_simulated=False)
    q = QualityReport(quality_status="ok", staleness_minutes=5, bars_used=2, provenance=p, is_simulated=True)
    with pytest.raises(SnapshotValidationError, match="quality.is_simulated"):
        _build(provenance=p, quality=q, is_simulated=False)


def test_snapshot_rechaza_fetched_at_posterior_a_ingested() -> None:
    p = _prov(fetched_at_utc=_t(3))
    q = _qr(provenance=p)
    with pytest.raises(SnapshotValidationError, match="fetched_at_utc"):
        _build(provenance=p, quality=q, ingested_at_utc=_t(2, 5))


def test_snapshot_acepta_fetched_at_igual_a_ingested() -> None:
    p = _prov(fetched_at_utc=_t(2, 5))
    q = _qr(provenance=p)
    snap = _build(provenance=p, quality=q, ingested_at_utc=_t(2, 5))
    assert snap.provenance.fetched_at_utc == snap.ingested_at_utc


# --- Factory ---

def test_factory_rechaza_error_como_insufficient_quality() -> None:
    q = _qr(quality_status="error")
    with pytest.raises(InsufficientQuality, match="quality.quality_status"):
        _build(quality=q)
    with pytest.raises(SnapshotValidationError):
        _build(quality=q)


def test_factory_rechaza_unknown_como_insufficient_quality() -> None:
    q = _qr(quality_status="unknown")
    with pytest.raises(InsufficientQuality, match="quality.quality_status"):
        _build(quality=q)


@pytest.mark.parametrize("status", ["ok", "delayed", "stale", "insufficient", "anomaly"])
def test_factory_acepta_estados_no_bloqueantes(status: str) -> None:
    q = _qr(quality_status=status)
    snap = _build(quality=q)
    assert snap.quality.quality_status == status


import json
from ami_next.domain import canonical


def _payload_de_disco(snapshot: MarketSnapshot) -> dict[str, Any]:
    return json.loads(canonical.canonical_json(snapshot.payload()))


def test_rehydrate_round_trip_conserva_campos_nuevos() -> None:
    p = _prov(source_type="derived", license="lic-1", fetched_at_utc=_t(1, 30))
    q = QualityReport(
        quality_status="ok", staleness_minutes=5, bars_used=2,
        provenance=p, is_simulated=False,
        gaps_detected=1, duplicates_removed=0, limitations=("gap", "dup"),
    )
    snap = _build(provenance=p, quality=q)
    payload = _payload_de_disco(snap)
    restored = SnapshotFactory.rehydrate(payload, snapshot_id=snap.snapshot_id, content_hash=snap.content_hash)
    assert restored.provenance == snap.provenance
    assert restored.quality == snap.quality
    assert restored.quality.limitations == ("gap", "dup")
    assert type(restored.quality.limitations) is tuple


def test_rehydrate_rechaza_clave_faltante_en_provenance() -> None:
    snap = _build()
    payload = _payload_de_disco(snap)
    prov = dict(payload["provenance"])
    del prov["license"]
    payload["provenance"] = prov
    hid = canonical.short_id(payload)
    h = canonical.content_hash(payload)
    with pytest.raises(SnapshotIntegrityError, match="provenance"):
        SnapshotFactory.rehydrate(payload, snapshot_id=hid, content_hash=h)


def test_rehydrate_rechaza_clave_extra_en_quality() -> None:
    snap = _build()
    payload = _payload_de_disco(snap)
    q = dict(payload["quality"])
    q["extra"] = 1
    payload["quality"] = q
    hid = canonical.short_id(payload)
    h = canonical.content_hash(payload)
    with pytest.raises(SnapshotIntegrityError, match="quality"):
        SnapshotFactory.rehydrate(payload, snapshot_id=hid, content_hash=h)


def test_rehydrate_acepta_snapshot_historico_con_error() -> None:
    # construir directamente un snapshot con status error (bypassing factory)
    p = _prov()
    q = QualityReport(quality_status="error", staleness_minutes=0, bars_used=0, provenance=p, is_simulated=False)
    bars = (_candle(0,1), _candle(1,2))
    from ami_next.domain.models.snapshot import compose_payload, derive_identity
    payload = compose_payload(symbol="BTCUSDT", interval="1h", bars=bars, provider="proveedor_prueba", provenance=p, quality=q, market_ts_utc=_t(2), ingested_at_utc=_t(2,5), as_of_utc=_t(3), is_simulated=False, contract_version="0.1.0", metadata=MappingProxyType({}))
    sid, h = derive_identity(payload)
    snap = MarketSnapshot(snapshot_id=sid, symbol="BTCUSDT", interval="1h", bars=bars, provider="proveedor_prueba", provenance=p, quality=q, market_ts_utc=_t(2), ingested_at_utc=_t(2,5), as_of_utc=_t(3), is_simulated=False, content_hash=h, contract_version="0.1.0", metadata=MappingProxyType({}))
    restored = SnapshotFactory.rehydrate(_payload_de_disco(snap), snapshot_id=snap.snapshot_id, content_hash=snap.content_hash)
    assert restored.quality.quality_status == "error"
