"""Pruebas de configuracion y resultado del MarketDataEngine (parte 1)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from ami_next.application.ports.market_data_provider import UnsupportedRequest
from ami_next.application.services.market_data_engine import (
    EngineConfig,
    EngineResult,
    IntervalSpec,
)
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog

_DIA = timedelta(days=1)
_INICIO = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
_AS_OF = _INICIO + _DIA
_FETCHED = _AS_OF


def _spec(**overrides: object) -> IntervalSpec:
    datos: dict[str, object] = {
        "interval": "1d",
        "duration": _DIA,
        "min_bars": 5,
        "stale_after": 3 * _DIA,
        "preview_ttl_seconds": 60,
    }
    datos.update(overrides)
    return IntervalSpec(**datos)  # type: ignore[arg-type]


def _quality(status: str = "ok") -> QualityReport:
    return QualityReport(
        quality_status=status,
        staleness_minutes=0,
        bars_used=1,
        provenance=Provenance(
            source_type="observed",
            provider="fake-provider",
            license="MIT",
            fetched_at_utc=_FETCHED,
            is_simulated=False,
        ),
        is_simulated=False,
        gaps_detected=0,
        duplicates_removed=0,
        limitations=(),
    )


def _candle() -> Candle:
    return Candle(
        open_time_utc=_INICIO,
        close_time_utc=_INICIO + _DIA,
        available_at_utc=_INICIO + _DIA,
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("95"),
        close=Decimal("102"),
        volume=Decimal("1000"),
        currency="USDT",
        provider="fake-provider",
        is_simulated=False,
    )


def _snapshot(quality: QualityReport | None = None) -> MarketSnapshot:
    q = quality or _quality()
    factory = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1d",)),
    )
    return factory.build(
        symbol="BTCUSDT",
        interval="1d",
        bars=(_candle(),),
        provider="fake-provider",
        provenance=q.provenance,
        quality=q,
        as_of_utc=_AS_OF,
        ingested_at_utc=_FETCHED,
        is_simulated=False,
    )


def test_interval_spec_valido() -> None:
    spec = _spec()

    assert spec.interval == "1d"
    assert spec.duration == _DIA
    assert spec.min_bars == 5
    assert spec.stale_after == 3 * _DIA
    assert spec.preview_ttl_seconds == 60


def test_interval_spec_rechaza_interval_con_espacios() -> None:
    with pytest.raises(ValidationError, match="interval"):
        _spec(interval="1 d")


def test_interval_spec_rechaza_duration_cero() -> None:
    with pytest.raises(ValidationError, match="duration"):
        _spec(duration=timedelta(0))


def test_interval_spec_rechaza_duration_negativa() -> None:
    with pytest.raises(ValidationError, match="duration"):
        _spec(duration=timedelta(seconds=-1))


def test_interval_spec_rechaza_duration_tipo_incorrecto() -> None:
    with pytest.raises(ValidationError, match="duration"):
        _spec(duration=86400)


@pytest.mark.parametrize("valor", [0, True, 1.5])
def test_interval_spec_rechaza_min_bars_invalido(valor: object) -> None:
    with pytest.raises(ValidationError, match="min_bars"):
        _spec(min_bars=valor)


def test_interval_spec_rechaza_stale_after_menor_que_duration() -> None:
    with pytest.raises(ValidationError, match="stale_after"):
        _spec(stale_after=_DIA - timedelta(seconds=1))


def test_interval_spec_rechaza_stale_after_tipo_incorrecto() -> None:
    with pytest.raises(ValidationError, match="stale_after"):
        _spec(stale_after=86400)


def test_interval_spec_rechaza_ttl_cero() -> None:
    with pytest.raises(ValidationError, match="preview_ttl_seconds"):
        _spec(preview_ttl_seconds=0)


def test_interval_spec_rechaza_ttl_tipo_incorrecto() -> None:
    with pytest.raises(ValidationError, match="preview_ttl_seconds"):
        _spec(preview_ttl_seconds=True)


def test_engine_config_valido() -> None:
    spec = _spec()
    config = EngineConfig(specs=(spec,))

    assert config.specs == (spec,)
    assert config.spec_for("1d") == spec


def test_engine_config_rechaza_vacio() -> None:
    with pytest.raises(ValidationError, match="specs"):
        EngineConfig(specs=())


def test_engine_config_rechaza_lista_en_lugar_de_tuple() -> None:
    with pytest.raises(ValidationError, match="specs"):
        EngineConfig(specs=[_spec()])  # type: ignore[arg-type]


def test_engine_config_rechaza_intervalo_repetido() -> None:
    with pytest.raises(ValidationError, match="repetido"):
        EngineConfig(specs=(_spec(), _spec()))


def test_engine_config_rechaza_elemento_de_otro_tipo() -> None:
    with pytest.raises(ValidationError, match="specs\\[0\\]"):
        EngineConfig(specs=("1d",))  # type: ignore[arg-type]


def test_engine_config_spec_for_ausente() -> None:
    config = EngineConfig(specs=(_spec(),))

    with pytest.raises(UnsupportedRequest, match="1h"):
        config.spec_for("1h")


def test_engine_result_valido_con_snapshot_y_sin_preview() -> None:
    quality = _quality()
    snapshot = _snapshot(quality)
    result = EngineResult(quality=quality, snapshot=snapshot, preview=None)

    assert result.quality == quality
    assert result.snapshot == snapshot
    assert result.preview is None


def test_engine_result_valido_solo_calidad() -> None:
    quality = _quality("insufficient")
    result = EngineResult(quality=quality, snapshot=None, preview=None)

    assert result.snapshot is None
    assert result.preview is None


def test_engine_result_rechaza_quality_tipo_incorrecto() -> None:
    with pytest.raises(ValidationError, match="quality"):
        EngineResult(quality="ok", snapshot=None, preview=None)  # type: ignore[arg-type]


def test_engine_result_rechaza_snapshot_tipo_incorrecto() -> None:
    with pytest.raises(ValidationError, match="snapshot"):
        EngineResult(quality=_quality(), snapshot=object(), preview=None)  # type: ignore[arg-type]


def test_engine_result_rechaza_preview_tipo_incorrecto() -> None:
    with pytest.raises(ValidationError, match="preview"):
        EngineResult(quality=_quality(), snapshot=None, preview=object())  # type: ignore[arg-type]


def test_engine_result_rechaza_snapshot_con_calidad_distinta() -> None:
    snapshot = _snapshot()
    otra = _quality("insufficient")

    with pytest.raises(ValidationError, match="coincidir"):
        EngineResult(quality=otra, snapshot=snapshot, preview=None)
