"""Pruebas de MarketDataEngine: configuracion, resultado y pipeline."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    ProviderBatch,
    ProviderBar,
    ProviderProtocolError,
    ProviderRateLimited,
    UnsupportedRequest,
)
from ami_next.application.services.market_data_engine import (
    EngineConfig,
    EngineResult,
    IntervalSpec,
    MarketDataEngine,
)
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.preview import MarketPreview
from ami_next.domain.models.provenance import Provenance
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


def _config() -> EngineConfig:
    return EngineConfig(specs=(_spec(),))


def _factory() -> SnapshotFactory:
    return SnapshotFactory(contract_version="0.1.0", interval_catalog=_CATALOGO)


def _quality(status: str = "ok") -> QualityReport:
    return QualityReport(
        quality_status=status,
        staleness_minutes=0,
        bars_used=1,
        provenance=Provenance(
            source_type="observed",
            provider=_PROVIDER_ID,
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
        currency=_MONEDA,
        provider=_PROVIDER_ID,
        is_simulated=False,
    )


def _snapshot(quality: QualityReport | None = None) -> MarketSnapshot:
    q = quality or _quality()
    return _factory().build(
        symbol="BTCUSDT",
        interval="1d",
        bars=(_candle(),),
        provider=_PROVIDER_ID,
        provenance=q.provenance,
        quality=q,
        as_of_utc=_AS_OF,
        ingested_at_utc=_FETCHED,
        is_simulated=False,
    )


def _barra(
    inicio: datetime,
    *,
    duracion: timedelta = _DIA,
    high: str = "105",
    low: str = "95",
) -> ProviderBar:
    return ProviderBar(
        open_time_utc=inicio,
        close_time_utc=inicio + duracion,
        open=Decimal("100"),
        high=Decimal(high),
        low=Decimal(low),
        close=Decimal("102"),
        volume=Decimal("1000"),
    )


def _lote(
    barras: tuple[ProviderBar, ...],
    *,
    symbol: str = "BTCUSDT",
    interval: str = "1d",
    fetched_at_utc: datetime = _FETCHED,
    provider_id: str = _PROVIDER_ID,
) -> ProviderBatch:
    return ProviderBatch(
        provider_id=provider_id,
        license="MIT",
        source_type="observed",
        is_simulated=False,
        symbol=symbol,
        interval=interval,
        bars=barras,
        fetched_at_utc=fetched_at_utc,
    )


def _cinco_barras() -> tuple[ProviderBar, ...]:
    return tuple(_barra(_INICIO + dia * _DIA) for dia in range(5))


class FakeClock:
    def __init__(self, now: datetime) -> None:
        self._now = now
        self.calls = 0

    def now_utc(self) -> datetime:
        self.calls += 1
        return self._now


class FakeProvider:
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
    @property
    def provider_id(self) -> str:
        return _PROVIDER_ID

    def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
        raise ProviderRateLimited("tasa excedida", retry_after_seconds=60)


def _engine(
    *,
    batch: ProviderBatch | None = None,
    now: datetime = _AS_OF,
    config: EngineConfig | None = None,
) -> tuple[MarketDataEngine, FakeProvider, FakeClock]:
    provider = FakeProvider(batch or _lote(_cinco_barras()))
    clock = FakeClock(now)
    engine = MarketDataEngine(provider, clock, _factory(), config or _config())
    return engine, provider, clock


# --- parte 1: configuracion y resultado ---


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


# --- parte 2: motor ---


def test_engine_constructor_valida_tipos() -> None:
    with pytest.raises(ValidationError, match="provider"):
        MarketDataEngine(object(), FakeClock(_AS_OF), _factory(), _config())  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="clock"):
        MarketDataEngine(FakeProvider(_lote(_cinco_barras())), object(), _factory(), _config())  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="factory"):
        MarketDataEngine(FakeProvider(_lote(_cinco_barras())), FakeClock(_AS_OF), object(), _config())  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="config"):
        MarketDataEngine(FakeProvider(_lote(_cinco_barras())), FakeClock(_AS_OF), _factory(), object())  # type: ignore[arg-type]


def test_engine_build_lote_sano_construye_snapshot() -> None:
    engine, provider, clock = _engine()

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert provider.calls == (CandleRequest(symbol="BTCUSDT", interval="1d", limit=6),)
    assert clock.calls == 1
    assert result.quality.quality_status == "ok"
    assert isinstance(result.snapshot, MarketSnapshot)
    assert result.snapshot is not None
    assert len(result.snapshot.bars) == 5
    assert all(type(bar) is Candle for bar in result.snapshot.bars)
    assert all(bar.currency == _MONEDA for bar in result.snapshot.bars)
    assert result.snapshot.provider == _PROVIDER_ID
    assert result.snapshot.provenance.provider == _PROVIDER_ID
    assert result.snapshot.ingested_at_utc == _AS_OF
    assert result.snapshot.as_of_utc == _AS_OF
    assert result.preview is None


def test_engine_build_recorta_a_las_ultimas_bars() -> None:
    # 7 velas cerradas disponibles, se piden 5: conserva las ultimas 5.
    barras = tuple(_barra(_INICIO + dia * _DIA) for dia in range(7))
    as_of = _INICIO + 7 * _DIA
    engine, _, _ = _engine(batch=_lote(barras, fetched_at_utc=as_of), now=as_of)

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.quality.quality_status == "ok"
    assert result.snapshot is not None
    assert len(result.snapshot.bars) == 5
    assert result.snapshot.bars[0].open_time_utc == _INICIO + 2 * _DIA
    assert result.snapshot.bars[-1].close_time_utc == _INICIO + 7 * _DIA


def test_engine_build_con_vela_abierta_crea_preview_y_recorta_snapshot() -> None:
    as_of = _INICIO + 2 * _DIA + timedelta(hours=12)
    barras = (_barra(_INICIO), _barra(_INICIO + _DIA), _barra(_INICIO + 2 * _DIA))
    config = EngineConfig(specs=(_spec(min_bars=2),))
    engine, _, _ = _engine(batch=_lote(barras, fetched_at_utc=as_of), now=as_of, config=config)

    result = engine.build("BTCUSDT", "1d", bars=2, currency=_MONEDA)

    assert result.quality.quality_status == "ok"
    assert result.snapshot is not None
    assert len(result.snapshot.bars) == 2
    assert isinstance(result.preview, MarketPreview)
    assert result.preview is not None
    assert result.preview.open_bar.open_time_utc == _INICIO + 2 * _DIA
    assert result.preview.as_of_utc == as_of
    assert result.preview.ttl_seconds == 60


def test_engine_build_vela_abierta_con_pocas_cerradas_es_insufficient() -> None:
    # 2 barras cerradas y 1 abierta, pero min_bars=5: insufficient.
    # Snapshot se construye igual (insufficient con barras es aceptado por factory),
    # pero no hay preview porque la calidad no es ok.
    as_of = _INICIO + 2 * _DIA + timedelta(hours=12)
    barras = (_barra(_INICIO), _barra(_INICIO + _DIA), _barra(_INICIO + 2 * _DIA))
    engine, _, _ = _engine(batch=_lote(barras, fetched_at_utc=as_of), now=as_of)

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.quality.quality_status == "insufficient"
    assert result.snapshot is not None
    assert len(result.snapshot.bars) == 2
    assert result.preview is None


def test_engine_build_preview_no_se_crea_si_calidad_no_es_ok() -> None:
    # Datos con retraso (staleness > intervalo, <= stale_after): delayed.
    # No hay vela abierta, asi que no hay preview; el snapshot si se construye.
    as_of = _INICIO + 6 * _DIA + timedelta(hours=12)
    barras = tuple(_barra(_INICIO + dia * _DIA) for dia in range(5))
    engine, _, _ = _engine(batch=_lote(barras, fetched_at_utc=as_of), now=as_of)

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.quality.quality_status == "delayed"
    assert result.snapshot is not None
    assert len(result.snapshot.bars) == 5
    assert result.preview is None


def test_engine_build_calidad_error_no_construye_snapshot() -> None:
    barras = _cinco_barras()[:2] + (
        _barra(_INICIO + 2 * _DIA, high="90", low="95"),
    ) + _cinco_barras()[3:]
    engine, _, _ = _engine(batch=_lote(barras))

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.quality.quality_status == "error"
    assert result.snapshot is None
    assert result.preview is None


def test_engine_build_lote_vacio_no_construye_snapshot() -> None:
    engine, _, _ = _engine(batch=_lote(()))

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.quality.quality_status == "insufficient"
    assert result.quality.bars_used == 0
    assert result.snapshot is None
    assert result.preview is None


def test_engine_build_propaga_provider_error_sin_fallback() -> None:
    engine = MarketDataEngine(
        _RateLimitedFakeProvider(),
        FakeClock(_AS_OF),
        _factory(),
        _config(),
    )

    with pytest.raises(ProviderRateLimited, match="tasa excedida"):
        engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)


def test_engine_build_rechaza_lote_de_otro_simbolo() -> None:
    engine, _, _ = _engine(batch=_lote(_cinco_barras(), symbol="ETHUSDT"))

    with pytest.raises(ProviderProtocolError, match="otro simbolo o intervalo"):
        engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)


def test_engine_build_rechaza_lote_de_otro_intervalo() -> None:
    barras = tuple(_barra(_INICIO + i * timedelta(hours=1), duracion=timedelta(hours=1)) for i in range(5))
    engine, _, _ = _engine(batch=_lote(barras, interval="1h"), config=EngineConfig(specs=(_spec(), _spec(interval="1h", duration=timedelta(hours=1), stale_after=timedelta(hours=3)))))

    with pytest.raises(ProviderProtocolError, match="otro simbolo o intervalo"):
        engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)


def test_engine_build_rechaza_reloj_naive() -> None:
    engine = MarketDataEngine(
        FakeProvider(_lote(_cinco_barras())),
        FakeClock(datetime(2026, 1, 6, 0, 0)),
        _factory(),
        _config(),
    )

    with pytest.raises(ValidationError, match="as_of_utc"):
        engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)


def test_engine_build_rechaza_reloj_proveedor_adelantado() -> None:
    engine, _, _ = _engine(
        batch=_lote(_cinco_barras(), fetched_at_utc=_AS_OF + timedelta(seconds=1)),
        now=_AS_OF,
    )

    with pytest.raises(ProviderProtocolError, match="reloj del proveedor adelantado"):
        engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)


def test_engine_build_rechaza_intervalo_no_configurado() -> None:
    engine, _, _ = _engine()

    with pytest.raises(UnsupportedRequest, match="1h"):
        engine.build("BTCUSDT", "1h", bars=5, currency=_MONEDA)


@pytest.mark.parametrize("bars", [0, 5000, True, 1.5, "5"])
def test_engine_build_rechaza_bars_invalido(bars: object) -> None:
    engine, _, _ = _engine()

    with pytest.raises(ValidationError, match="bars"):
        engine.build("BTCUSDT", "1d", bars=bars, currency=_MONEDA)  # type: ignore[arg-type]


def test_engine_build_rechaza_currency_invalida() -> None:
    engine, _, _ = _engine()

    with pytest.raises(ValidationError, match="currency"):
        engine.build("BTCUSDT", "1d", bars=5, currency="US$")


def test_engine_build_rechaza_symbol_invalido() -> None:
    engine, _, _ = _engine()

    with pytest.raises(ValidationError, match="symbol"):
        engine.build("BTC USDT", "1d", bars=5, currency=_MONEDA)


def test_engine_build_toma_as_of_despues_de_fetch() -> None:
    # El reloj se consulta una sola vez y debe ser despues del fetch.
    eventos: list[str] = []

    class _Clock:
        def now_utc(self) -> datetime:
            eventos.append("clock")
            return _AS_OF

    class _Provider:
        @property
        def provider_id(self) -> str:
            return _PROVIDER_ID

        def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
            eventos.append("fetch")
            return _lote(_cinco_barras())

    engine = MarketDataEngine(_Provider(), _Clock(), _factory(), _config())
    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert eventos == ["fetch", "clock"]
    assert result.snapshot is not None
    assert result.snapshot.as_of_utc == _AS_OF


def test_engine_build_determinista() -> None:
    engine1, _, _ = _engine()
    engine2, _, _ = _engine()

    r1 = engine1.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)
    r2 = engine2.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert r1.quality == r2.quality
    assert r1.snapshot is not None and r2.snapshot is not None
    assert r1.snapshot.snapshot_id == r2.snapshot.snapshot_id
    assert r1.snapshot.content_hash == r2.snapshot.content_hash
    assert r1.preview is None and r2.preview is None


# --- commit 3: cobertura completa ---


def test_cobertura_1_recorte_coherente_usa_ultimas_bars() -> None:
    barras = tuple(_barra(_INICIO + dia * _DIA) for dia in range(6))
    as_of = _INICIO + 6 * _DIA
    engine, _, _ = _engine(batch=_lote(barras, fetched_at_utc=as_of), now=as_of)

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.snapshot is not None
    assert len(result.snapshot.bars) == 5
    assert result.snapshot.bars[0].open_time_utc == _INICIO + 1 * _DIA
    assert result.snapshot.bars[-1].close_time_utc == _INICIO + 6 * _DIA
    assert result.snapshot.quality.bars_used == 5
    assert result.snapshot.quality.bars_used == len(result.snapshot.bars)
    assert result.quality == result.snapshot.quality
    assert "menos velas de las pedidas" not in result.quality.limitations


def test_cobertura_2_stale_construye_snapshot_con_calidad_stale() -> None:
    # min_bars=2 se cumple (5 barras), pero la ultima cerrada tiene 5 dias.
    as_of = _INICIO + 10 * _DIA
    barras = tuple(_barra(_INICIO + dia * _DIA) for dia in range(5))
    engine, _, _ = _engine(
        batch=_lote(barras, fetched_at_utc=_INICIO + 5 * _DIA),
        now=as_of,
        config=EngineConfig(specs=(_spec(min_bars=2),)),
    )

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.quality.quality_status == "stale"
    assert result.snapshot is not None
    assert result.snapshot.quality.quality_status == "stale"
    assert result.snapshot.quality == result.quality


def test_cobertura_3_delayed_construye_snapshot_y_sin_preview() -> None:
    # Ultima vela cerrada hace 1.5 dias; stale_after=3 dias => delayed.
    # Regla actual: la vista previa solo se construye con calidad "ok".
    as_of = _AS_OF + _DIA + timedelta(hours=12)
    engine, _, _ = _engine(
        batch=_lote(_cinco_barras(), fetched_at_utc=as_of),
        now=as_of,
    )

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.quality.quality_status == "delayed"
    assert result.snapshot is not None
    assert result.snapshot.quality.quality_status == "delayed"
    assert result.preview is None


def test_cobertura_4_preview_solo_con_calidad_ok() -> None:
    as_of = _INICIO + 2 * _DIA + timedelta(hours=12)
    barras = (_barra(_INICIO), _barra(_INICIO + _DIA), _barra(_INICIO + 2 * _DIA))

    config_ok = EngineConfig(specs=(_spec(min_bars=2, stale_after=3 * _DIA),))
    engine_ok, _, _ = _engine(
        batch=_lote(barras, fetched_at_utc=as_of),
        now=as_of,
        config=config_ok,
    )
    ok = engine_ok.build("BTCUSDT", "1d", bars=2, currency=_MONEDA)
    assert ok.quality.quality_status == "ok"
    assert isinstance(ok.preview, MarketPreview)

    # Vela abierta presente, pero la ultima cerrada es muy antigua: stale.
    # La vista previa solo se construye con calidad "ok".
    as_of_stale = _INICIO + 5 * _DIA + timedelta(hours=12)
    barras_stale = (_barra(_INICIO), _barra(_INICIO + 5 * _DIA))
    config_stale = EngineConfig(
        specs=(_spec(min_bars=1, stale_after=2 * _DIA, preview_ttl_seconds=60),)
    )
    engine_stale, _, _ = _engine(
        batch=_lote(barras_stale, fetched_at_utc=as_of_stale),
        now=as_of_stale,
        config=config_stale,
    )
    stale = engine_stale.build("BTCUSDT", "1d", bars=1, currency=_MONEDA)
    assert stale.quality.quality_status == "stale"
    assert stale.snapshot is not None
    assert isinstance(stale.snapshot.bars[0], Candle)
    assert stale.preview is None


def test_cobertura_5_provider_unavailable_y_protocol_error_se_propagan() -> None:
    from ami_next.application.ports.market_data_provider import (
        ProviderProtocolError,
        ProviderUnavailable,
    )

    class _UnavailableProvider:
        @property
        def provider_id(self) -> str:
            return _PROVIDER_ID

        def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
            raise ProviderUnavailable("proveedor caido")

    class _ProtocolProvider:
        @property
        def provider_id(self) -> str:
            return _PROVIDER_ID

        def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
            raise ProviderProtocolError("respuesta invalida")

    engine_unavailable = MarketDataEngine(
        _UnavailableProvider(), FakeClock(_AS_OF), _factory(), _config()
    )
    with pytest.raises(ProviderUnavailable, match="proveedor caido"):
        engine_unavailable.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    engine_protocol = MarketDataEngine(
        _ProtocolProvider(), FakeClock(_AS_OF), _factory(), _config()
    )
    with pytest.raises(ProviderProtocolError, match="respuesta invalida"):
        engine_protocol.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)


def test_cobertura_6_intervalo_no_configurado_no_llama_provider_ni_reloj() -> None:
    class _CountingProvider:
        def __init__(self) -> None:
            self.calls = 0

        @property
        def provider_id(self) -> str:
            return _PROVIDER_ID

        def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
            self.calls += 1
            return _lote(_cinco_barras())

    class _CountingClock:
        def __init__(self) -> None:
            self.calls = 0

        def now_utc(self) -> datetime:
            self.calls += 1
            return _AS_OF

    provider = _CountingProvider()
    clock = _CountingClock()
    engine = MarketDataEngine(provider, clock, _factory(), _config())

    with pytest.raises(UnsupportedRequest, match="1h"):
        engine.build("BTCUSDT", "1h", bars=5, currency=_MONEDA)

    assert provider.calls == 0
    assert clock.calls == 0


def test_cobertura_7_una_sola_llamada_al_proveedor_aunque_haya_error() -> None:
    barras = _cinco_barras()[:2] + (
        _barra(_INICIO + 2 * _DIA, high="90", low="95"),
    ) + _cinco_barras()[3:]
    engine, provider, clock = _engine(batch=_lote(barras))

    result = engine.build("BTCUSDT", "1d", bars=5, currency=_MONEDA)

    assert result.quality.quality_status == "error"
    assert result.snapshot is None
    assert len(provider.calls) == 1
    assert clock.calls == 1


def test_cobertura_8_ast_sin_reloj_sistema_ni_infraestructura() -> None:
    import ast
    import inspect
    from pathlib import Path

    import ami_next.application.services.market_data_engine as engine_module

    source = Path(inspect.getfile(engine_module)).read_text(encoding="utf-8")
    tree = ast.parse(source)

    imported_modules: list[str] = []
    imported_names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imported_modules.append(module)
            for alias in node.names:
                imported_names.append(alias.name)

    assert not any(module == "time" or module.startswith("time.") for module in imported_modules)
    assert not any(
        module == "ami_next.infrastructure" or module.startswith("ami_next.infrastructure.")
        for module in imported_modules
    )
    assert "now" not in imported_names
    assert "utcnow" not in imported_names

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            assert node.attr not in {"now", "utcnow"}
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            assert node.func.attr not in {"now", "utcnow"}
        if isinstance(node, ast.Name):
            assert node.id not in {"now", "utcnow"}
