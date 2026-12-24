"""Pruebas de C-02 MarketSnapshot (identidad verificada)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from decimal import Decimal
from types import MappingProxyType
from typing import Any

import pytest

from ami_next.domain.canonical import content_hash
from ami_next.domain.errors import (
    CanonicalizationError,
    SnapshotIntegrityError,
    SnapshotValidationError,
    ValidationError,
)
from ami_next.domain.freeze import deep_freeze
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import (
    MarketSnapshot,
    compose_payload,
    derive_identity,
    is_valid_contract_version,
)


def _t(hora: int, minuto: int = 0, segundo: int = 0, micro: int = 0) -> datetime:
    return datetime(2026, 1, 1, hora, minuto, segundo, micro, tzinfo=timezone.utc)


def _vela(
    open_time: datetime,
    close_time: datetime,
    *,
    available_at: datetime | None = None,
    open_: str = "100",
    high: str = "105",
    low: str = "99",
    close: str = "103.5",
    volume: str = "10",
    currency: str = "USD",
    provider: str = "proveedor_prueba",
    is_simulated: bool = False,
) -> Candle:
    return Candle(
        open_time_utc=open_time,
        close_time_utc=close_time,
        available_at_utc=available_at if available_at is not None else close_time,
        open=Decimal(open_),
        high=Decimal(high),
        low=Decimal(low),
        close=Decimal(close),
        volume=Decimal(volume),
        currency=currency,
        provider=provider,
        is_simulated=is_simulated,
    )


def _barras() -> tuple[Candle, ...]:
    return (
        _vela(
            _t(0),
            _t(1),
            open_="100",
            high="105",
            low="99",
            close="103.5",
            volume="10",
        ),
        _vela(
            _t(1),
            _t(2),
            open_="103.5",
            high="106",
            low="102",
            close="104",
            volume="12",
        ),
    )


def _provenance(*, is_simulated: bool = False, provider: str = "proveedor_prueba") -> Provenance:
    return Provenance(
        source_type="simulated" if is_simulated else "observed",
        provider=provider,
        license="licencia_prueba",
        fetched_at_utc=_t(2),
        is_simulated=is_simulated,
    )


def _quality(
    *,
    is_simulated: bool = False,
    provider: str = "proveedor_prueba",
    status: str = "ok",
) -> QualityReport:
    return QualityReport(
        quality_status=status,
        staleness_minutes=5,
        bars_used=2,
        provenance=_provenance(is_simulated=is_simulated, provider=provider),
        is_simulated=is_simulated,
    )


def make_snapshot(**overrides: Any) -> MarketSnapshot:
    barras = overrides.get("bars", _barras())
    symbol = overrides.get("symbol", "BTCUSDT")
    interval = overrides.get("interval", "1h")
    provider = overrides.get("provider", "proveedor_prueba")
    is_simulated = overrides.get("is_simulated", False)
    safe_simulated = is_simulated if type(is_simulated) is bool else False
    safe_provider = provider if type(provider) is str else "proveedor_prueba"
    provenance = overrides.get(
        "provenance",
        _provenance(is_simulated=safe_simulated, provider=safe_provider),
    )
    quality = overrides.get(
        "quality",
        _quality(is_simulated=safe_simulated, provider=safe_provider),
    )
    as_of = overrides.get("as_of_utc", _t(3))
    ingested = overrides.get("ingested_at_utc", _t(2, 5))
    contract_version = overrides.get("contract_version", "0.1.0")
    metadata = overrides.get("metadata", MappingProxyType({}))

    if type(barras) is tuple and barras and all(type(bar) is Candle for bar in barras):
        market_ts = overrides.get("market_ts_utc", barras[-1].close_time_utc)
    else:
        market_ts = overrides.get("market_ts_utc", _t(2))

    try:
        payload = compose_payload(
            symbol=symbol,
            interval=interval,
            bars=barras,
            provider=provider,
            provenance=provenance,
            quality=quality,
            market_ts_utc=market_ts,
            ingested_at_utc=ingested,
            as_of_utc=as_of,
            is_simulated=is_simulated,
            contract_version=contract_version,
            metadata=metadata,
        )
        ident, chash = derive_identity(payload)
    except (AttributeError, TypeError, CanonicalizationError):
        ident, chash = "snap-placeholder", "sha256:placeholder"

    return MarketSnapshot(
        snapshot_id=overrides.get("snapshot_id", ident),
        symbol=symbol,
        interval=interval,
        bars=barras,
        provider=provider,
        provenance=provenance,
        quality=quality,
        market_ts_utc=market_ts,
        ingested_at_utc=ingested,
        as_of_utc=as_of,
        is_simulated=is_simulated,
        content_hash=overrides.get("content_hash", chash),
        contract_version=contract_version,
        metadata=metadata,
    )


# --- Construccion valida e inmutabilidad (T-06, T-07, T-08) ---

def test_construccion_valida() -> None:
    snapshot = make_snapshot()

    assert snapshot.symbol == "BTCUSDT"
    assert snapshot.interval == "1h"
    assert snapshot.provider == "proveedor_prueba"
    assert snapshot.contract_version == "0.1.0"
    assert snapshot.is_simulated is False
    assert snapshot.bars == _barras()
    assert type(snapshot.bars) is tuple
    assert type(snapshot.metadata) is MappingProxyType


def test_metadata_no_se_puede_mutar() -> None:
    snapshot = make_snapshot(metadata=MappingProxyType({"a": 1}))

    with pytest.raises(TypeError):
        snapshot.metadata["a"] = 2  # type: ignore[index]


def test_metadata_con_lista_anidada_rechazada() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        make_snapshot(metadata=MappingProxyType({"a": [1]}))


def test_metadata_con_dict_anidado_rechazada() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        make_snapshot(metadata=MappingProxyType({"a": {"b": 1}}))


def test_mutar_dict_original_no_altera_el_snapshot() -> None:
    original = {"a": {"b": 1}}
    metadata = deep_freeze(original)
    snapshot = make_snapshot(metadata=metadata)

    original["a"]["b"] = 99
    original["c"] = 2

    assert snapshot.metadata["a"]["b"] == 1
    assert "c" not in snapshot.metadata


def test_snapshot_copia_metadata_y_elimina_el_alias() -> None:
    original = {"a": 1, "b": "x"}
    snapshot = make_snapshot(metadata=MappingProxyType(original))

    original["a"] = 99
    original["c"] = 2

    assert snapshot.metadata["a"] == 1
    assert "c" not in snapshot.metadata
    assert snapshot.recomputed_hash() == snapshot.content_hash


def test_es_inmutable() -> None:
    snapshot = make_snapshot()

    with pytest.raises(FrozenInstanceError):
        snapshot.symbol = "EURUSD"  # type: ignore[misc]


# --- Identidad (T-14, T-15) ---

def test_snapshot_id_prefijo_y_reproducible() -> None:
    primero = make_snapshot()
    segundo = make_snapshot()

    assert primero.snapshot_id.startswith("snap-")
    assert primero.snapshot_id == segundo.snapshot_id


def test_recomputed_hash_igual_a_content_hash() -> None:
    snapshot = make_snapshot()

    assert snapshot.recomputed_hash() == snapshot.content_hash


def test_mismo_contenido_mismo_hash_y_no_son_iguales() -> None:
    primero = make_snapshot()
    segundo = make_snapshot()

    assert primero.content_hash == segundo.content_hash
    assert primero.snapshot_id == segundo.snapshot_id
    assert primero == primero
    assert primero != segundo


def test_deriva_identidad_del_payload() -> None:
    snapshot = make_snapshot()

    assert derive_identity(snapshot.payload()) == (
        snapshot.snapshot_id,
        snapshot.content_hash,
    )


# --- Rechazos estructurales ---

def test_rechaza_bars_vacio() -> None:
    with pytest.raises(SnapshotValidationError, match="bars"):
        make_snapshot(bars=())


def test_rechaza_bars_como_lista() -> None:
    with pytest.raises(SnapshotValidationError, match="tuple"):
        make_snapshot(bars=list(_barras()))


def test_rechaza_elemento_que_no_es_candle() -> None:
    barras = (_barras()[0], "no-es-vela")

    with pytest.raises(SnapshotValidationError, match="Candle"):
        make_snapshot(bars=barras)


def test_rechaza_velas_desordenadas() -> None:
    primera, segunda = _barras()

    with pytest.raises(SnapshotValidationError, match="creciente"):
        make_snapshot(bars=(segunda, primera))


def test_rechaza_open_time_duplicado() -> None:
    barras = (
        _barras()[0],
        _vela(_t(0), _t(2), open_="103.5", high="106", low="102", close="104"),
    )

    with pytest.raises(SnapshotValidationError, match="creciente"):
        make_snapshot(bars=barras)


def test_rechaza_velas_solapadas() -> None:
    barras = (
        _barras()[0],
        _vela(_t(0, 30), _t(2), open_="103.5", high="106", low="102", close="104"),
    )

    with pytest.raises(SnapshotValidationError, match="solapadas"):
        make_snapshot(bars=barras)


def test_rechaza_provider_de_vela_distinto() -> None:
    barras = (
        _barras()[0],
        _vela(
            _t(1),
            _t(2),
            open_="103.5",
            high="106",
            low="102",
            close="104",
            provider="otro",
        ),
    )

    with pytest.raises(SnapshotValidationError, match="provider"):
        make_snapshot(bars=barras)


def test_rechaza_currency_heterogenea() -> None:
    barras = (
        _barras()[0],
        _vela(
            _t(1),
            _t(2),
            open_="103.5",
            high="106",
            low="102",
            close="104",
            currency="EUR",
        ),
    )

    with pytest.raises(SnapshotValidationError, match="currency"):
        make_snapshot(bars=barras)


def test_rechaza_is_simulated_de_vela_distinto() -> None:
    barras = (
        _barras()[0],
        _vela(
            _t(1),
            _t(2),
            open_="103.5",
            high="106",
            low="102",
            close="104",
            is_simulated=True,
        ),
    )

    with pytest.raises(SnapshotValidationError, match="is_simulated"):
        make_snapshot(bars=barras)


def test_rechaza_market_ts_distinto_del_cierre() -> None:
    with pytest.raises(SnapshotValidationError, match="market_ts_utc"):
        make_snapshot(market_ts_utc=_t(1))


def test_rechaza_vela_cerrada_despues_de_as_of() -> None:
    with pytest.raises(SnapshotValidationError, match="as_of_utc"):
        make_snapshot(as_of_utc=_t(1, 30))


def test_rechaza_available_at_despues_de_as_of() -> None:
    barras = (
        _barras()[0],
        _vela(
            _t(1),
            _t(2),
            available_at=_t(2, 45),
            open_="103.5",
            high="106",
            low="102",
            close="104",
        ),
    )

    with pytest.raises(SnapshotValidationError, match="anti-lookahead"):
        make_snapshot(bars=barras, as_of_utc=_t(2, 30))


def test_rechaza_ingested_antes_de_market_ts() -> None:
    with pytest.raises(SnapshotValidationError, match="ingested_at_utc"):
        make_snapshot(ingested_at_utc=_t(1, 30))


def test_rechaza_datetime_sin_zona() -> None:
    with pytest.raises(ValidationError, match="ingested_at_utc"):
        make_snapshot(ingested_at_utc=datetime(2026, 1, 1, 2, 5))


@pytest.mark.parametrize("version", ["1.0", "v1.0.0", "01.0.0"])
def test_rechaza_contract_version_invalida(version: str) -> None:
    with pytest.raises(SnapshotValidationError, match="contract_version"):
        make_snapshot(contract_version=version)


@pytest.mark.parametrize("version", ["0.1.0", "1.20.3"])
def test_is_valid_contract_version_acepta(version: str) -> None:
    assert is_valid_contract_version(version) is True


@pytest.mark.parametrize("version", ["1.0", "v1.0.0", "01.0.0", "", None, 1])
def test_is_valid_contract_version_rechaza(version: Any) -> None:
    assert is_valid_contract_version(version) is False


def test_rechaza_symbol_con_minusculas() -> None:
    with pytest.raises(ValidationError, match="symbol"):
        make_snapshot(symbol="btcusdt")


def test_rechaza_interval_con_espacios() -> None:
    with pytest.raises(ValidationError, match="interval"):
        make_snapshot(interval="1 h")


def test_rechaza_provenance_de_otro_tipo() -> None:
    with pytest.raises(SnapshotValidationError, match="provenance"):
        make_snapshot(provenance="observed")


def test_rechaza_quality_de_otro_tipo() -> None:
    with pytest.raises(SnapshotValidationError, match="quality"):
        make_snapshot(quality={"quality_status": "ok"})


def test_rechaza_is_simulated_no_bool() -> None:
    with pytest.raises(SnapshotValidationError, match="is_simulated"):
        make_snapshot(is_simulated=1)


@pytest.mark.parametrize(
    "campo",
    [
        "snapshot_id",
        "symbol",
        "interval",
        "provider",
        "contract_version",
        "content_hash",
    ],
)
def test_rechaza_campos_de_identidad_no_str(campo: str) -> None:
    with pytest.raises(SnapshotValidationError, match=campo):
        make_snapshot(**{campo: 1})


# --- Integridad de identidad ---

def test_integridad_content_hash_alterado() -> None:
    with pytest.raises(SnapshotIntegrityError, match="content_hash"):
        make_snapshot(content_hash="sha256:" + "0" * 64)


def test_integridad_snapshot_id_alterado() -> None:
    with pytest.raises(SnapshotIntegrityError, match="snapshot_id"):
        make_snapshot(snapshot_id="snap-0000000000000000")


# --- Metadata y canonicalizacion ---

def test_metadata_con_float_rechazada() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        make_snapshot(metadata=deep_freeze({"x": 1.5}))


def test_metadata_con_clave_no_str_rechazada() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        make_snapshot(metadata=MappingProxyType({1: "a"}))


# --- Sensibilidad del hash ---

@pytest.mark.parametrize(
    "overrides",
    [
        {"ingested_at_utc": _t(2, 5, 0, 1)},
        {"as_of_utc": _t(3, 0, 0, 1)},
    ],
)
def test_un_microsegundo_cambia_el_content_hash(overrides: dict[str, Any]) -> None:
    base = make_snapshot()
    variado = make_snapshot(**overrides)

    assert base.content_hash != variado.content_hash
    assert base.snapshot_id != variado.snapshot_id


def test_ultimo_digito_de_un_precio_cambia_el_content_hash() -> None:
    barras = (
        _barras()[0],
        _vela(
            _t(1),
            _t(2),
            open_="103.5",
            high="106",
            low="102",
            close="104.000001",
            volume="12",
        ),
    )

    base = make_snapshot()
    variado = make_snapshot(bars=barras)

    assert base.content_hash != variado.content_hash


def test_payload_no_incluye_identidad() -> None:
    payload = make_snapshot().payload()

    assert "snapshot_id" not in payload
    assert "content_hash" not in payload
    assert content_hash(payload) == make_snapshot().content_hash

from enum import Enum as _Enum


class _Color(_Enum):
    RED = "red"


def test_metadata_con_decimal_rechazada() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        make_snapshot(metadata=deep_freeze({"v": Decimal("1")}))


def test_metadata_con_datetime_rechazada() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        make_snapshot(metadata=deep_freeze({"v": _t(0)}))


def test_metadata_con_enum_rechazada() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        make_snapshot(metadata=deep_freeze({"v": _Color.RED}))


def test_metadata_con_bytes_rechazada() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        make_snapshot(metadata=deep_freeze({"v": b"x"}))


def test_metadata_nativa_anidada_aceptada() -> None:
    metadata = deep_freeze({"s": "x", "i": 1, "b": True, "n": None, "t": ("a", 2), "m": {"k": "v"}})
    snapshot = make_snapshot(metadata=metadata)
    assert snapshot.metadata["s"] == "x"
    assert snapshot.metadata["i"] == 1
    assert snapshot.metadata["b"] is True
    assert snapshot.metadata["n"] is None
    assert snapshot.metadata["t"] == ("a", 2)
    assert snapshot.metadata["m"] == MappingProxyType({"k": "v"})


def test_metadata_str_y_int_no_colapsan_en_hash() -> None:
    snap_str = make_snapshot(metadata=deep_freeze({"v": "1"}))
    snap_int = make_snapshot(metadata=deep_freeze({"v": 1}))
    assert snap_str.content_hash != snap_int.content_hash

def test_error_bars_vacio_es_nodata_y_snapshot_validation_error() -> None:
    from ami_next.domain.errors import NoData

    with pytest.raises(NoData, match="bars: no puede estar vacio") as exc:
        make_snapshot(bars=())
    assert isinstance(exc.value, SnapshotValidationError)


def test_error_vela_no_cerrada_es_snapshot_not_closed() -> None:
    from ami_next.domain.errors import SnapshotNotClosed

    barras = (_vela(_t(0), _t(1)),)
    with pytest.raises(SnapshotNotClosed, match="bars: vela cerrada despues de as_of_utc") as exc:
        make_snapshot(bars=barras, as_of_utc=_t(0, 30))
    assert isinstance(exc.value, SnapshotValidationError)


def test_error_available_at_futuro_es_lookahead_violation() -> None:
    from ami_next.domain.errors import LookaheadViolation

    barras = (_vela(_t(0), _t(1), available_at=_t(4)),)
    with pytest.raises(LookaheadViolation, match="bars: dato no disponible en as_of_utc \\(anti-lookahead\\)") as exc:
        make_snapshot(bars=barras, as_of_utc=_t(3))
    assert isinstance(exc.value, SnapshotValidationError)
