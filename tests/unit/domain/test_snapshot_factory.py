"""Pruebas de SnapshotFactory (CMP-34, D-014)."""

from __future__ import annotations

import ast
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest

from ami_next.domain import canonical
from ami_next.domain.errors import (
    CanonicalizationError,
    ImmutabilityError,
    SnapshotIntegrityError,
    SnapshotValidationError,
    ValidationError,
)
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.open_candle import OpenCandle
from ami_next.domain.models.preview import MarketPreview
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.services import snapshot_factory
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog

CATALOGO = IntervalCatalog(("1h", "1d"))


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


def _factory() -> SnapshotFactory:
    return SnapshotFactory(contract_version="0.1.0", interval_catalog=CATALOGO)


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
    bars_used: int = 2,
    staleness_minutes: int = 5,
) -> QualityReport:
    return QualityReport(
        quality_status=status,
        staleness_minutes=staleness_minutes,
        bars_used=bars_used,
        provenance=_provenance(is_simulated=is_simulated, provider=provider),
        is_simulated=is_simulated,
    )


def _build(**overrides: Any) -> MarketSnapshot:
    provider = overrides.get("provider", "proveedor_prueba")
    is_simulated = overrides.get("is_simulated", False)
    safe_simulated = is_simulated if type(is_simulated) is bool else False
    safe_provider = provider if type(provider) is str else "proveedor_prueba"
    provenance = overrides.get("provenance", _provenance(is_simulated=safe_simulated, provider=safe_provider))
    quality = overrides.get(
        "quality",
        _quality(is_simulated=safe_simulated, provider=safe_provider),
    )
    return _factory().build(
        symbol=overrides.get("symbol", "BTCUSDT"),
        interval=overrides.get("interval", "1h"),
        bars=overrides.get("bars", _barras()),
        provider=provider,
        provenance=provenance,
        quality=quality,
        as_of_utc=overrides.get("as_of_utc", _t(3)),
        ingested_at_utc=overrides.get("ingested_at_utc", _t(2, 5)),
        is_simulated=is_simulated,
        metadata=overrides.get("metadata", None),
    )


# --- Construccion valida ---

def test_construye_snapshot_valido() -> None:
    snapshot = _build()

    assert isinstance(snapshot, MarketSnapshot)
    assert snapshot.symbol == "BTCUSDT"
    assert snapshot.interval == "1h"
    assert snapshot.contract_version == "0.1.0"
    assert snapshot.bars == _barras()
    assert type(snapshot.bars) is tuple
    assert snapshot.snapshot_id.startswith("snap-")
    assert type(snapshot.metadata) is MappingProxyType


# --- Constructor ---

@pytest.mark.parametrize("version", ["1.0", "v1.0.0", "01.0.0", ""])
def test_constructor_rechaza_contract_version_invalida(version: str) -> None:
    with pytest.raises(SnapshotValidationError, match="contract_version"):
        SnapshotFactory(contract_version=version, interval_catalog=CATALOGO)


@pytest.mark.parametrize("catalogo", [("1h",), None, "1h"])
def test_constructor_rechaza_catalogo_de_otro_tipo(catalogo: Any) -> None:
    with pytest.raises(SnapshotValidationError, match="interval_catalog"):
        SnapshotFactory(contract_version="0.1.0", interval_catalog=catalogo)


# --- Entradas estructurales ---

def test_rechaza_bars_vacio() -> None:
    with pytest.raises(SnapshotValidationError, match="bars"):
        _build(bars=())


def test_rechaza_elemento_que_no_es_candle() -> None:
    with pytest.raises(SnapshotValidationError, match="Candle"):
        _build(bars=(_barras()[0], "no-es-vela"))


def test_rechaza_intervalo_fuera_del_catalogo() -> None:
    with pytest.raises(SnapshotValidationError):
        _build(interval="4h")


def test_rechaza_intervalo_no_str() -> None:
    with pytest.raises(SnapshotValidationError):
        _build(interval=1)


def test_ordena_velas_de_entrada() -> None:
    primera, segunda = _barras()
    snapshot = _build(bars=(segunda, primera))

    assert snapshot.bars == (primera, segunda)


# --- Validaciones delegadas en MarketSnapshot ---

def test_rechaza_open_time_duplicado() -> None:
    barras = (
        _barras()[0],
        _vela(_t(0), _t(2), open_="103.5", high="106", low="102", close="104"),
    )

    with pytest.raises(SnapshotValidationError, match="creciente"):
        _build(bars=barras)


def test_rechaza_velas_solapadas() -> None:
    barras = (
        _barras()[0],
        _vela(_t(0, 30), _t(2), open_="103.5", high="106", low="102", close="104"),
    )

    with pytest.raises(SnapshotValidationError, match="solapadas"):
        _build(bars=barras)


def test_rechaza_vela_cerrada_despues_de_as_of() -> None:
    with pytest.raises(SnapshotValidationError, match="as_of_utc"):
        _build(as_of_utc=_t(1, 30))


def test_rechaza_dato_no_disponible_en_as_of() -> None:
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
        _build(bars=barras, as_of_utc=_t(2, 30))


def test_rechaza_proveedor_heterogeneo() -> None:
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
        _build(bars=barras)


def test_rechaza_moneda_heterogenea() -> None:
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
        _build(bars=barras)


def test_rechaza_mezcla_simulado_real() -> None:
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
        _build(bars=barras)


# --- Reglas cruzadas (D-0xx pendiente) ---

def test_rechaza_quality_is_simulated_distinto() -> None:
    # Motivo de cambio: QualityReport ahora incluye provenance y orden de campos nuevo;
    # la regla cruzada vive en MarketSnapshot.
    provenance = _provenance(is_simulated=False, provider="proveedor_prueba")
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=5,
        bars_used=2,
        provenance=provenance,
        is_simulated=True,
        gaps_detected=None,
        duplicates_removed=None,
        limitations=(),
    )
    with pytest.raises(SnapshotValidationError, match="quality.is_simulated"):
        _build(provenance=provenance, quality=quality, is_simulated=False)


def test_rechaza_provenance_is_simulated_distinto_del_snapshot() -> None:
    # Motivo de cambio: la regla P-03 se movio a MarketSnapshot y Provenance
    # ya no permite source_type/is_simulated inconsistentes internamente.
    provenance = _provenance(is_simulated=False, provider="proveedor_prueba")
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=5,
        bars_used=2,
        provenance=provenance,
        is_simulated=False,
        gaps_detected=None,
        duplicates_removed=None,
        limitations=(),
    )
    barras = (
        _vela(_t(0), _t(1), is_simulated=True),
        _vela(_t(1), _t(2), is_simulated=True),
    )
    with pytest.raises(SnapshotValidationError, match="provenance.is_simulated"):
        _build(
            bars=barras,
            is_simulated=True,
            provenance=provenance,
            quality=quality,
        )


# --- Metadata ---

def test_metadata_se_congela_y_no_conserva_alias() -> None:
    original = {"a": 1}
    snapshot = _build(metadata=original)

    original["a"] = 99
    original["b"] = 2

    assert type(snapshot.metadata) is MappingProxyType
    assert snapshot.metadata["a"] == 1
    assert "b" not in snapshot.metadata
    assert snapshot.recomputed_hash() == snapshot.content_hash


def test_rechaza_metadata_con_set() -> None:
    with pytest.raises(ImmutabilityError, match="set/frozenset prohibido"):
        _build(metadata={"x": {1, 2}})


def test_rechaza_metadata_con_float() -> None:
    with pytest.raises(CanonicalizationError, match="float prohibido"):
        _build(metadata={"x": 1.5})


# --- Determinismo (T-24, T-25) ---

def test_dos_construcciones_equivalentes_dan_la_misma_identidad() -> None:
    primero = _build()
    segundo = _build()

    assert primero.snapshot_id == segundo.snapshot_id
    assert primero.content_hash == segundo.content_hash


def test_el_orden_de_entrada_no_cambia_la_identidad() -> None:
    primera, segunda = _barras()
    directo = _build(bars=(primera, segunda))
    invertido = _build(bars=(segunda, primera))

    assert directo.snapshot_id == invertido.snapshot_id
    assert directo.content_hash == invertido.content_hash


def test_ultimo_digito_de_un_precio_cambia_el_snapshot_id() -> None:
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

    base = _build()
    variado = _build(bars=barras)

    assert base.snapshot_id != variado.snapshot_id


# --- Pureza (T-26) ---

def test_modulo_snapshot_factory_es_puro() -> None:
    ruta = Path(snapshot_factory.__file__)
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    prohibidos = {"os", "pathlib", "sqlite3", "requests", "socket", "time"}

    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert alias.name.split(".")[0] not in prohibidos
        elif isinstance(nodo, ast.ImportFrom):
            modulo = (nodo.module or "").split(".")[0]
            assert modulo not in prohibidos
        elif isinstance(nodo, ast.Attribute):
            assert nodo.attr not in {"now", "utcnow"}


# --- Sin efectos secundarios sobre las entradas ---

def test_build_no_modifica_las_velas_ni_la_metadata() -> None:
    primera, segunda = _barras()
    barras = [segunda, primera]
    metadata = {"a": 1}

    snapshot = _build(bars=barras, metadata=metadata)

    assert barras == [segunda, primera]
    assert metadata == {"a": 1}
    assert snapshot.bars == (primera, segunda)


# --- Validacion de tipos de entrada antes de componer (paso 3b) ---

def test_rechaza_provenance_de_tipo_incorrecto_sin_attribute_error() -> None:
    with pytest.raises(SnapshotValidationError, match="provenance"):
        _build(provenance="observed")


def test_rechaza_quality_de_tipo_incorrecto_sin_attribute_error() -> None:
    with pytest.raises(SnapshotValidationError, match="quality"):
        _build(quality=None)


def test_rechaza_is_simulated_no_bool_con_provenance_observed() -> None:
    with pytest.raises(SnapshotValidationError, match="is_simulated"):
        _build(is_simulated=1)


def test_rechaza_is_simulated_no_bool_con_provenance_simulated_por_tipo() -> None:
    # Motivo de cambio: Provenance ahora exige firma completa (source_type/provider/license/fetched_at_utc/is_simulated).
    with pytest.raises(SnapshotValidationError, match="is_simulated"):
        _build(
            is_simulated=1,
            provenance=_provenance(is_simulated=True),
            quality=_quality(is_simulated=True),
        )


@pytest.mark.parametrize(
    ("campo", "valor"), [("symbol", None), ("provider", 123)]
)
def test_rechaza_symbol_y_provider_no_str(campo: str, valor: Any) -> None:
    with pytest.raises(SnapshotValidationError, match=campo):
        _build(**{campo: valor})


def test_rechaza_as_of_sin_zona_horaria() -> None:
    with pytest.raises(SnapshotValidationError, match="as_of_utc"):
        _build(as_of_utc=datetime(2026, 1, 1, 3, 0))


def test_rechaza_as_of_en_zona_distinta_de_utc() -> None:
    with pytest.raises(SnapshotValidationError, match="as_of_utc"):
        _build(
            as_of_utc=datetime(
                2026, 1, 1, 3, 0, tzinfo=timezone(timedelta(hours=-5))
            )
        )


def test_rechaza_ingested_at_como_str() -> None:
    with pytest.raises(SnapshotValidationError, match="ingested_at_utc"):
        _build(ingested_at_utc="2026-01-01T02:05:00Z")


# --- Rehidratacion desde payload canonico ---

def _payload_de_disco(snapshot: MarketSnapshot) -> dict[str, Any]:
    return json.loads(canonical.canonical_json(snapshot.payload()))


def test_rehydrate_round_trip_conserva_identidad_y_bars() -> None:
    snapshot = _build()
    payload = _payload_de_disco(snapshot)

    reconstruido = SnapshotFactory.rehydrate(
        payload,
        snapshot_id=snapshot.snapshot_id,
        content_hash=snapshot.content_hash,
    )

    assert isinstance(reconstruido, MarketSnapshot)
    assert reconstruido.snapshot_id == snapshot.snapshot_id
    assert reconstruido.content_hash == snapshot.content_hash
    assert len(reconstruido.bars) == len(snapshot.bars)
    for original, recuperada in zip(snapshot.bars, reconstruido.bars):
        assert recuperada.open_time_utc == original.open_time_utc
        assert recuperada.close_time_utc == original.close_time_utc
        assert recuperada.available_at_utc == original.available_at_utc
        assert recuperada.open == original.open
        assert recuperada.high == original.high
        assert recuperada.low == original.low
        assert recuperada.close == original.close
        assert recuperada.volume == original.volume
        assert recuperada.currency == original.currency
        assert recuperada.provider == original.provider
        assert recuperada.is_simulated == original.is_simulated


def test_rehydrate_conserva_escala_de_los_decimales() -> None:
    vela = _vela(
        _t(0),
        _t(1),
        open_="1.10",
        high="1.20",
        low="1.00",
        close="1.15",
        volume="10.00",
    )
    snapshot = _build(bars=(vela,))
    payload = _payload_de_disco(snapshot)

    reconstruido = SnapshotFactory.rehydrate(
        payload,
        snapshot_id=snapshot.snapshot_id,
        content_hash=snapshot.content_hash,
    )

    bar = reconstruido.bars[0]
    assert str(bar.open) == "1.10"
    assert bar.open.as_tuple().exponent == -2
    assert str(bar.volume) == "10.00"


def test_rehydrate_rechaza_payload_sin_una_clave() -> None:
    snapshot = _build()
    payload = _payload_de_disco(snapshot)
    del payload["symbol"]

    with pytest.raises(SnapshotIntegrityError, match="claves no coinciden"):
        SnapshotFactory.rehydrate(
            payload,
            snapshot_id=snapshot.snapshot_id,
            content_hash=snapshot.content_hash,
        )


def test_rehydrate_rechaza_payload_con_clave_extra() -> None:
    snapshot = _build()
    payload = _payload_de_disco(snapshot)
    payload["extra"] = 1

    with pytest.raises(SnapshotIntegrityError, match="claves no coinciden"):
        SnapshotFactory.rehydrate(
            payload,
            snapshot_id=snapshot.snapshot_id,
            content_hash=snapshot.content_hash,
        )


def test_rehydrate_rechaza_payload_con_un_digito_alterado() -> None:
    snapshot = _build()
    payload = _payload_de_disco(snapshot)
    payload["bars"][0]["close"] = "103.6"

    with pytest.raises(SnapshotIntegrityError, match="no coincide"):
        SnapshotFactory.rehydrate(
            payload,
            snapshot_id=snapshot.snapshot_id,
            content_hash=snapshot.content_hash,
        )


def test_rehydrate_rechaza_snapshot_id_alterado() -> None:
    snapshot = _build()
    payload = _payload_de_disco(snapshot)

    with pytest.raises(SnapshotIntegrityError, match="snapshot_id no coincide"):
        SnapshotFactory.rehydrate(
            payload,
            snapshot_id=snapshot.snapshot_id + "-otro",
            content_hash=snapshot.content_hash,
        )


def test_rehydrate_rechaza_datetime_en_formato_distinto() -> None:
    snapshot = _build()
    payload = _payload_de_disco(snapshot)
    payload["market_ts_utc"] = "2026-01-01T02:00:00Z"
    content_hash = canonical.content_hash(payload)
    snapshot_id = canonical.short_id(payload)

    with pytest.raises(SnapshotIntegrityError, match="formato canonico"):
        SnapshotFactory.rehydrate(
            payload,
            snapshot_id=snapshot_id,
            content_hash=content_hash,
        )


def test_build_rechaza_metadata_con_decimal() -> None:
    with pytest.raises(SnapshotValidationError, match="metadata"):
        _build(metadata={"precio": Decimal("1.10")})


# --- C-03 build_preview ---

def _open_bar(**overrides: Any) -> OpenCandle:
    datos: dict[str, Any] = {
        "open_time_utc": _t(0),
        "close_time_utc": _t(1),
        "observed_at_utc": _t(0, 30),
        "open": Decimal("100"),
        "high": Decimal("105"),
        "low": Decimal("99"),
        "close": Decimal("103.5"),
        "volume": Decimal("10"),
        "currency": "USD",
        "provider": "proveedor_prueba",
        "is_simulated": False,
        "is_preview": True,
    }
    datos.update(overrides)
    return OpenCandle(**datos)


def _build_preview(**overrides: Any) -> MarketPreview:
    return _factory().build_preview(
        symbol=overrides.get("symbol", "BTCUSDT"),
        interval=overrides.get("interval", "1h"),
        open_bar=overrides.get("open_bar", _open_bar()),
        as_of_utc=overrides.get("as_of_utc", _t(0, 30)),
        ttl_seconds=overrides.get("ttl_seconds", 60),
    )


def test_build_preview_devuelve_market_preview() -> None:
    preview = _build_preview()

    assert isinstance(preview, MarketPreview)
    assert preview.symbol == "BTCUSDT"
    assert preview.interval == "1h"
    assert preview.preview_id.startswith("prev-")


def test_build_preview_rechaza_interval_fuera_de_catalogo() -> None:
    with pytest.raises(SnapshotValidationError):
        _build_preview(interval="4h")


def test_build_preview_tipos_incorrectos_dan_snapshot_validation_error() -> None:
    with pytest.raises(SnapshotValidationError, match="symbol"):
        _build_preview(symbol=123)
    with pytest.raises(SnapshotValidationError, match="open_bar"):
        _build_preview(open_bar="no-es-open-candle")
    with pytest.raises(SnapshotValidationError, match="ttl_seconds"):
        _build_preview(ttl_seconds=1.5)
    with pytest.raises(SnapshotValidationError, match="ttl_seconds"):
        _build_preview(ttl_seconds=True)
    with pytest.raises(SnapshotValidationError, match="as_of_utc"):
        _build_preview(as_of_utc="2026-01-01T00:30:00Z")


def test_build_preview_dos_construcciones_equivalentes_mismo_preview_id() -> None:
    uno = _build_preview()
    dos = _build_preview()

    assert uno.preview_id == dos.preview_id


def test_build_preview_as_of_fuera_de_ventana_rechazado() -> None:
    with pytest.raises(SnapshotValidationError, match="as_of_utc") as exc_info:
        _build_preview(as_of_utc=_t(1))
    assert type(exc_info.value) is SnapshotValidationError


def test_build_preview_as_of_igual_a_close_time_rechazado() -> None:
    with pytest.raises(SnapshotValidationError, match="as_of_utc") as exc_info:
        _build_preview(as_of_utc=_t(1))
    assert type(exc_info.value) is SnapshotValidationError


def test_build_preview_as_of_antes_de_open_time_rechazado() -> None:
    with pytest.raises(SnapshotValidationError, match="as_of_utc") as exc_info:
        _build_preview(as_of_utc=datetime(2025, 12, 31, 23, 59, tzinfo=timezone.utc))
    assert type(exc_info.value) is SnapshotValidationError


def test_build_preview_observed_at_posterior_a_as_of_rechazado() -> None:
    bar = _open_bar(observed_at_utc=_t(0, 45))
    with pytest.raises(SnapshotValidationError, match="observed_at_utc") as exc_info:
        _build_preview(open_bar=bar, as_of_utc=_t(0, 30))
    assert type(exc_info.value) is SnapshotValidationError


def test_build_preview_error_de_ventana_conserva_causa_original() -> None:
    with pytest.raises(SnapshotValidationError) as exc_info:
        _build_preview(as_of_utc=_t(1))
    assert exc_info.value.__cause__ is not None
    assert isinstance(exc_info.value.__cause__, ValidationError)
    assert not isinstance(exc_info.value.__cause__, SnapshotValidationError)


def test_build_sigue_devolviendo_market_snapshot() -> None:
    snapshot = _build()
    assert isinstance(snapshot, MarketSnapshot)
    assert not isinstance(snapshot, MarketPreview)

def test_round_trip_metadata_nativa_conserva_tipos_exactos() -> None:
    metadata = {"s": "x", "i": 1, "b": True, "n": None, "t": ("a", 2), "m": {"k": "v"}}
    snapshot = _build(metadata=metadata)
    payload = _payload_de_disco(snapshot)

    reconstruido = SnapshotFactory.rehydrate(
        payload,
        snapshot_id=snapshot.snapshot_id,
        content_hash=snapshot.content_hash,
    )

    assert reconstruido.metadata["s"] == "x"
    assert type(reconstruido.metadata["s"]) is str
    assert reconstruido.metadata["i"] == 1
    assert type(reconstruido.metadata["i"]) is int
    assert reconstruido.metadata["b"] is True
    assert type(reconstruido.metadata["b"]) is bool
    assert reconstruido.metadata["n"] is None
    assert reconstruido.metadata["t"] == ("a", 2)
    assert type(reconstruido.metadata["t"]) is tuple
    assert reconstruido.metadata["m"] == MappingProxyType({"k": "v"})
    assert type(reconstruido.metadata["m"]) is MappingProxyType

def test_build_rechaza_bars_vacio_como_nodata() -> None:
    from ami_next.domain.errors import NoData

    with pytest.raises(NoData, match="bars: no puede estar vacio") as exc:
        _build(bars=())
    assert isinstance(exc.value, SnapshotValidationError)


def test_rehydrate_conserva_currency_usdt_y_mismo_hash() -> None:
    barras = (
        _vela(_t(0), _t(1), currency="USDT"),
        _vela(
            _t(1),
            _t(2),
            open_="103.5",
            high="106",
            low="102",
            close="104",
            volume="12",
            currency="USDT",
        ),
    )
    snapshot = _build(bars=barras)
    payload = _payload_de_disco(snapshot)

    reconstruido = SnapshotFactory.rehydrate(
        payload,
        snapshot_id=snapshot.snapshot_id,
        content_hash=snapshot.content_hash,
    )

    assert all(bar.currency == "USDT" for bar in reconstruido.bars)
    assert reconstruido.content_hash == snapshot.content_hash
    assert reconstruido.recomputed_hash() == snapshot.content_hash
