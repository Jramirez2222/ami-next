"""Pruebas de C-03 MarketPreview."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import pytest

from ami_next.domain.errors import SnapshotIntegrityError, ValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.open_candle import OpenCandle
from ami_next.domain.models.preview import (
    MarketPreview,
    compose_preview_payload,
    derive_preview_id,
)
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog


def _t(hora: int, minuto: int = 0) -> datetime:
    return datetime(2026, 1, 1, hora, minuto, tzinfo=timezone.utc)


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


def _preview(**overrides: Any) -> MarketPreview:
    datos: dict[str, Any] = {
        "symbol": "BTCUSDT",
        "interval": "1h",
        "open_bar": _open_bar(),
        "as_of_utc": _t(0, 30),
        "ttl_seconds": 60,
        "is_preview": True,
    }
    datos.update(overrides)
    payload = compose_preview_payload(**datos)
    return MarketPreview(preview_id=derive_preview_id(payload), **datos)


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
        contract_version="0.1.0", interval_catalog=IntervalCatalog(("1h",))
    )
    provenance = Provenance(
        source_type="observed",
        provider="proveedor_prueba",
        license="licencia_prueba",
        fetched_at_utc=_t(2),
        is_simulated=False,
    )
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=5,
        bars_used=1,
        provenance=provenance,
        is_simulated=False,
    )
    return factory.build(
        symbol="BTCUSDT",
        interval="1h",
        bars=(vela,),
        provider="proveedor_prueba",
        provenance=provenance,
        quality=quality,
        as_of_utc=_t(3),
        ingested_at_utc=_t(2, 5),
        is_simulated=False,
    )


def test_valida_se_crea_y_preview_id_empieza_con_prev() -> None:
    preview = _preview()

    assert isinstance(preview, MarketPreview)
    assert preview.preview_id.startswith("prev-")
    assert len(preview.preview_id) == len("prev-") + 16


def test_mismo_contenido_mismo_preview_id() -> None:
    assert _preview().preview_id == _preview().preview_id


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("symbol", "ETHUSDT"),
        ("interval", "1d"),
        ("as_of_utc", _t(0, 45)),
        ("ttl_seconds", 120),
    ],
)
def test_cambiar_campo_cambia_preview_id(campo: str, valor: Any) -> None:
    base = _preview()
    otra = _preview(**{campo: valor})
    assert base.preview_id != otra.preview_id


def test_cambiar_ultimo_digito_de_precio_de_open_bar_cambia_preview_id() -> None:
    base = _preview()
    otra = _preview(open_bar=_open_bar(close=Decimal("103.6")))
    assert base.preview_id != otra.preview_id


def test_preview_id_alterado_lanza_snapshot_integrity_error() -> None:
    datos = {
        "symbol": "BTCUSDT",
        "interval": "1h",
        "open_bar": _open_bar(),
        "as_of_utc": _t(0, 30),
        "ttl_seconds": 60,
        "is_preview": True,
    }
    with pytest.raises(SnapshotIntegrityError, match="preview_id"):
        MarketPreview(preview_id="prev-0000000000000000", **datos)


# Regla 1: tipos str exactos
@pytest.mark.parametrize("campo", ["preview_id", "symbol", "interval"])
def test_regla1_rechaza_tipo_no_str(campo: str) -> None:
    datos: dict[str, Any] = {
        "preview_id": "prev-" + "0" * 16,
        "symbol": "BTCUSDT",
        "interval": "1h",
        "open_bar": _open_bar(),
        "as_of_utc": _t(0, 30),
        "ttl_seconds": 60,
        "is_preview": True,
    }
    if campo == "preview_id":
        # make it wrong type but keep other identity meaningless; identity check is last
        datos[campo] = 123
    else:
        datos[campo] = 123
        # recompute id won't be possible cleanly; type check comes first
    with pytest.raises(ValidationError, match=campo):
        MarketPreview(**datos)


# Regla 2: forma symbol / interval
def test_regla2_rechaza_symbol_invalido() -> None:
    with pytest.raises(ValidationError, match="symbol"):
        _preview(symbol="btc usdt")


def test_regla2_rechaza_interval_invalido() -> None:
    with pytest.raises(ValidationError, match="interval"):
        _preview(interval="1 h")


# Regla 3: open_bar tipo exacto
def test_regla3_rechaza_open_bar_no_open_candle() -> None:
    datos = {
        "symbol": "BTCUSDT",
        "interval": "1h",
        "open_bar": "no-es-open-candle",
        "as_of_utc": _t(0, 30),
        "ttl_seconds": 60,
        "is_preview": True,
    }
    with pytest.raises(ValidationError, match="open_bar"):
        MarketPreview(preview_id="prev-" + "0" * 16, **datos)


# Regla 4: as_of_utc UTC
def test_regla4_rechaza_as_of_sin_zona() -> None:
    datos = {
        "preview_id": "prev-" + "0" * 16,
        "symbol": "BTCUSDT",
        "interval": "1h",
        "open_bar": _open_bar(),
        "as_of_utc": datetime(2026, 1, 1, 0, 30),
        "ttl_seconds": 60,
        "is_preview": True,
    }
    with pytest.raises(ValidationError, match="as_of_utc"):
        MarketPreview(**datos)


def test_regla4_rechaza_as_of_utc_menos_5() -> None:
    datos = {
        "preview_id": "prev-" + "0" * 16,
        "symbol": "BTCUSDT",
        "interval": "1h",
        "open_bar": _open_bar(),
        "as_of_utc": datetime(2026, 1, 1, 0, 30, tzinfo=timezone(timedelta(hours=-5))),
        "ttl_seconds": 60,
        "is_preview": True,
    }
    with pytest.raises(ValidationError, match="as_of_utc"):
        MarketPreview(**datos)


# Regla 5: ttl_seconds int exacto > 0
@pytest.mark.parametrize("valor", [0, -1, True, 1.5, "60", None])
def test_regla5_rechaza_ttl_invalido(valor: Any) -> None:
    datos = {
        "preview_id": "prev-" + "0" * 16,
        "symbol": "BTCUSDT",
        "interval": "1h",
        "open_bar": _open_bar(),
        "as_of_utc": _t(0, 30),
        "ttl_seconds": valor,
        "is_preview": True,
    }
    with pytest.raises(ValidationError, match="ttl_seconds"):
        MarketPreview(**datos)


# Regla 6: is_preview bool exacto y True
@pytest.mark.parametrize("valor", [False, 1, 0, "true", None])
def test_regla6_rechaza_is_preview_invalido(valor: Any) -> None:
    with pytest.raises(ValidationError, match="is_preview"):
        _preview(is_preview=valor)


# Regla 7: ventana temporal
def test_regla7_rechaza_as_of_igual_a_close_time() -> None:
    with pytest.raises(ValidationError, match="as_of_utc"):
        _preview(as_of_utc=_t(1))


def test_regla7_rechaza_as_of_fuera_de_ventana() -> None:
    with pytest.raises(ValidationError, match="as_of_utc"):
        _preview(as_of_utc=datetime(2025, 12, 31, 23, 59, tzinfo=timezone.utc))


def test_regla7_rechaza_observed_at_posterior_a_as_of() -> None:
    bar = _open_bar(observed_at_utc=_t(0, 45))
    # as_of antes de observed_at: viola regla 7
    with pytest.raises(ValidationError, match="observed_at_utc"):
        _preview(open_bar=bar, as_of_utc=_t(0, 30))


def test_es_inmutable() -> None:
    preview = _preview()
    with pytest.raises(FrozenInstanceError):
        preview.symbol = "ETHUSDT"  # type: ignore[misc]


def test_no_es_instancia_de_market_snapshot_y_viceversa() -> None:
    preview = _preview()
    snapshot = _snapshot()

    assert isinstance(preview, MarketSnapshot) is False
    assert isinstance(snapshot, MarketPreview) is False


def test_payload_no_contiene_campos_de_snapshot() -> None:
    payload = _preview().payload()

    assert set(payload.keys()) == {
        "symbol",
        "interval",
        "open_bar",
        "as_of_utc",
        "ttl_seconds",
        "is_preview",
    }
    for prohibido in ("bars", "provider", "content_hash", "snapshot_id", "preview_id"):
        assert prohibido not in payload
