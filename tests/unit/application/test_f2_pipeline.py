"""Pruebas del pipeline F2: FakeProvider -> normalizar -> calidad -> snapshot."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    MarketDataProvider,
    ProviderBatch,
    ProviderBar,
    ProviderRateLimited,
)
from ami_next.application.services.candle_normalizer import (
    NormalizedSeries,
    normalize_batch,
)
from ami_next.application.services.quality_assessor import assess_quality
from ami_next.domain.errors import InsufficientQuality, NoData
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.preview import MarketPreview
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog

_DIA = timedelta(days=1)
_INICIO = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
_AS_OF = _INICIO + 5 * _DIA
_FETCHED = _AS_OF
_PROVIDER_ID = "fake-provider"
_MONEDA = "USDT"
_CATALOGO = IntervalCatalog(("1d",))
_FACTORY = SnapshotFactory(contract_version="0.1.0", interval_catalog=_CATALOGO)


def _barra(
    inicio: datetime,
    *,
    duracion: timedelta = _DIA,
    high: str = "105",
    low: str = "95",
    close: str = "102",
) -> ProviderBar:
    """Vela cruda de 1 dia por defecto, con convencion P-17."""
    return ProviderBar(
        open_time_utc=inicio,
        close_time_utc=inicio + duracion,
        open=Decimal("100"),
        high=Decimal(high),
        low=Decimal(low),
        close=Decimal(close),
        volume=Decimal("1000"),
    )


def _lote(
    barras: tuple[ProviderBar, ...],
    *,
    fetched_at_utc: datetime = _FETCHED,
) -> ProviderBatch:
    """Lote del FakeProvider: 1 dia, USDT, observed, fetched_at tras el cierre."""
    return ProviderBatch(
        provider_id=_PROVIDER_ID,
        license="MIT",
        source_type="observed",
        is_simulated=False,
        symbol="BTCUSDT",
        interval="1d",
        bars=barras,
        fetched_at_utc=fetched_at_utc,
    )


def _cinco_barras() -> tuple[ProviderBar, ...]:
    return tuple(_barra(_INICIO + dia * _DIA) for dia in range(5))


class FakeProvider:
    """Proveedor falso que cumple MarketDataProvider y devuelve un lote fijo."""

    def __init__(self, batch: ProviderBatch) -> None:
        self._batch = batch
        self.calls: tuple[CandleRequest, ...] = ()

    @property
    def provider_id(self) -> str:
        return self._batch.provider_id

    def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
        self.calls = self.calls + (request,)
        return self._batch


class _RateLimitedFakeProvider:
    """Proveedor falso que propaga ProviderRateLimited sin fallback."""

    @property
    def provider_id(self) -> str:
        return _PROVIDER_ID

    def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
        raise ProviderRateLimited("tasa excedida", retry_after_seconds=60)


def _evaluate(
    provider: MarketDataProvider,
    *,
    as_of_utc: datetime,
    min_bars: int = 5,
) -> tuple[ProviderBatch, NormalizedSeries, QualityReport]:
    """fetch_candles -> normalize_batch -> assess_quality."""
    batch = provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=100))
    series = normalize_batch(
        batch,
        as_of_utc=as_of_utc,
        interval_duration=_DIA,
        currency=_MONEDA,
    )
    quality = assess_quality(
        series,
        as_of_utc=as_of_utc,
        interval_duration=_DIA,
        min_bars=min_bars,
        stale_after=3 * _DIA,
    )
    return batch, series, quality


def _build_snapshot(
    batch: ProviderBatch,
    series: NormalizedSeries,
    quality: QualityReport,
    *,
    as_of_utc: datetime,
    ingested_at_utc: datetime,
) -> MarketSnapshot:
    """Paso final del pipeline: SnapshotFactory.build."""
    return _FACTORY.build(
        symbol=batch.symbol,
        interval=batch.interval,
        bars=series.closed_bars,
        provider=batch.provider_id,
        provenance=series.provenance,
        quality=quality,
        as_of_utc=as_of_utc,
        ingested_at_utc=ingested_at_utc,
        is_simulated=batch.is_simulated,
    )


def test_caso_a_lote_sano_construye_snapshot_ok() -> None:
    provider = FakeProvider(_lote(_cinco_barras()))

    batch, series, quality = _evaluate(provider, as_of_utc=_AS_OF)
    snapshot = _build_snapshot(
        batch,
        series,
        quality,
        as_of_utc=_AS_OF,
        ingested_at_utc=_FETCHED,
    )

    assert isinstance(snapshot, MarketSnapshot)
    assert isinstance(provider, MarketDataProvider)
    assert provider.calls == (CandleRequest(symbol="BTCUSDT", interval="1d", limit=100),)
    assert quality.quality_status == "ok"
    assert all(type(bar) is Candle for bar in snapshot.bars)
    assert len(snapshot.bars) == 5
    assert all(bar.currency == _MONEDA for bar in snapshot.bars)
    assert snapshot.provenance.provider == _PROVIDER_ID
    assert snapshot.quality.quality_status == "ok"


def test_caso_b_barra_high_menor_que_low_da_error_y_bloquea_build() -> None:
    barras = _cinco_barras()[:2] + (
        _barra(_INICIO + 2 * _DIA, high="90", low="95"),
    ) + _cinco_barras()[3:]
    provider = FakeProvider(_lote(barras))

    batch, series, quality = _evaluate(provider, as_of_utc=_AS_OF)

    assert quality.quality_status == "error"
    with pytest.raises(InsufficientQuality, match="quality_status"):
        _build_snapshot(
            batch,
            series,
            quality,
            as_of_utc=_AS_OF,
            ingested_at_utc=_FETCHED,
        )


def test_caso_c_lote_vacio_da_insufficient_y_build_lanza_nodata() -> None:
    provider = FakeProvider(_lote(()))

    batch, series, quality = _evaluate(provider, as_of_utc=_AS_OF)

    assert quality.quality_status == "insufficient"
    # Comportamiento actual: build acepta "insufficient" solo si hay al menos
    # una vela; con cero velas cerradas lanza NoData antes de revisar calidad.
    with pytest.raises(NoData, match="bars: no puede estar vacio"):
        _build_snapshot(
            batch,
            series,
            quality,
            as_of_utc=_AS_OF,
            ingested_at_utc=_FETCHED,
        )


def test_caso_d_vela_abierta_va_a_preview_y_no_al_snapshot() -> None:
    as_of = _INICIO + 2 * _DIA + timedelta(hours=12)
    barras = (_barra(_INICIO), _barra(_INICIO + _DIA), _barra(_INICIO + 2 * _DIA))
    provider = FakeProvider(_lote(barras, fetched_at_utc=as_of))

    batch, series, quality = _evaluate(provider, as_of_utc=as_of, min_bars=2)
    snapshot = _build_snapshot(
        batch,
        series,
        quality,
        as_of_utc=as_of,
        ingested_at_utc=as_of,
    )

    assert series.open_bar is not None
    assert quality.quality_status == "ok"
    assert len(snapshot.bars) == 2
    assert all(bar.close_time_utc <= as_of for bar in snapshot.bars)
    assert all(
        bar.open_time_utc != series.open_bar.open_time_utc
        for bar in snapshot.bars
    )
    preview = _FACTORY.build_preview(
        symbol="BTCUSDT",
        interval="1d",
        open_bar=series.open_bar,
        as_of_utc=as_of,
        ttl_seconds=60,
    )
    assert isinstance(preview, MarketPreview)
    assert preview.open_bar == series.open_bar


def test_caso_e_provider_rate_limited_se_propaga_sin_fallback() -> None:
    provider = _RateLimitedFakeProvider()

    with pytest.raises(ProviderRateLimited, match="tasa excedida"):
        provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=100))


def test_caso_f_dos_ejecuciones_identicas_misma_identidad() -> None:
    batch1, series1, quality1 = _evaluate(
        FakeProvider(_lote(_cinco_barras())),
        as_of_utc=_AS_OF,
    )
    batch2, series2, quality2 = _evaluate(
        FakeProvider(_lote(_cinco_barras())),
        as_of_utc=_AS_OF,
    )
    primero = _build_snapshot(
        batch1, series1, quality1,
        as_of_utc=_AS_OF, ingested_at_utc=_FETCHED,
    )
    segundo = _build_snapshot(
        batch2, series2, quality2,
        as_of_utc=_AS_OF, ingested_at_utc=_FETCHED,
    )

    assert primero.snapshot_id == segundo.snapshot_id
    assert primero.content_hash == segundo.content_hash
