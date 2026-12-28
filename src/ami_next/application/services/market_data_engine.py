"""CMP-33 MarketDataEngine; un solo proveedor, sin fallback silencioso; el reloj se inyecta;
no calcula indicadores; [PROPUESTA, decision D-0xx pendiente]."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from ami_next.application.ports.clock import Clock
from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    MarketDataProvider,
    ProviderProtocolError,
    UnsupportedRequest,
)
from ami_next.application.services.candle_normalizer import (
    NormalizedSeries,
    normalize_batch,
)
from ami_next.application.services.quality_assessor import assess_quality
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.preview import MarketPreview
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.ohlcv import is_valid_currency
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.temporal import require_utc
from ami_next.domain.values.interval import Interval
from ami_next.domain.values.symbol import Symbol


@dataclass(frozen=True, slots=True)
class IntervalSpec:
    """Configuracion de un intervalo soportado por el motor."""

    interval: str
    duration: timedelta
    min_bars: int
    stale_after: timedelta
    preview_ttl_seconds: int

    def __post_init__(self) -> None:
        Interval(self.interval)
        if type(self.duration) is not timedelta:
            raise ValidationError("duration: se exige timedelta de tipo exacto")
        if self.duration <= timedelta(0):
            raise ValidationError("duration: debe ser > 0")
        if type(self.min_bars) is not int:
            raise ValidationError("min_bars: se exige int de tipo exacto")
        if self.min_bars < 1:
            raise ValidationError("min_bars: debe ser >= 1")
        if type(self.stale_after) is not timedelta:
            raise ValidationError("stale_after: se exige timedelta de tipo exacto")
        if self.stale_after < self.duration:
            raise ValidationError("stale_after: debe ser >= duration")
        if type(self.preview_ttl_seconds) is not int:
            raise ValidationError(
                "preview_ttl_seconds: se exige int de tipo exacto"
            )
        if self.preview_ttl_seconds <= 0:
            raise ValidationError("preview_ttl_seconds: debe ser > 0")


@dataclass(frozen=True, slots=True)
class EngineConfig:
    """Configuracion del motor: intervalos soportados sin repetidos."""

    specs: tuple[IntervalSpec, ...]

    def __post_init__(self) -> None:
        if type(self.specs) is not tuple:
            raise ValidationError("specs: se exige tuple de tipo exacto")
        if not self.specs:
            raise ValidationError("specs: no puede estar vacio")
        vistos: set[str] = set()
        for index, spec in enumerate(self.specs):
            if type(spec) is not IntervalSpec:
                raise ValidationError(
                    f"specs[{index}]: se exige IntervalSpec de tipo exacto"
                )
            if spec.interval in vistos:
                raise ValidationError(
                    f"specs[{index}]: intervalo repetido {spec.interval!r}"
                )
            vistos.add(spec.interval)

    def spec_for(self, interval: str) -> IntervalSpec:
        """Devuelve la spec del intervalo o falla con UnsupportedRequest."""
        for spec in self.specs:
            if spec.interval == interval:
                return spec
        raise UnsupportedRequest(f"intervalo no configurado: {interval!r}")


@dataclass(frozen=True, slots=True)
class EngineResult:
    """Resultado del motor: calidad siempre presente, snapshot/preview opcionales."""

    quality: QualityReport
    snapshot: MarketSnapshot | None
    preview: MarketPreview | None

    def __post_init__(self) -> None:
        if type(self.quality) is not QualityReport:
            raise ValidationError("quality: se exige QualityReport de tipo exacto")
        if self.snapshot is not None and type(self.snapshot) is not MarketSnapshot:
            raise ValidationError(
                "snapshot: se exige MarketSnapshot de tipo exacto o None"
            )
        if self.preview is not None and type(self.preview) is not MarketPreview:
            raise ValidationError(
                "preview: se exige MarketPreview de tipo exacto o None"
            )
        if self.snapshot is not None and self.snapshot.quality != self.quality:
            raise ValidationError(
                "snapshot: la calidad del snapshot debe coincidir con quality"
            )


class MarketDataEngine:
    """Orquesta proveedor -> normalizacion -> calidad -> snapshot/preview."""

    def __init__(
        self,
        provider: MarketDataProvider,
        clock: Clock,
        factory: SnapshotFactory,
        config: EngineConfig,
    ) -> None:
        if not isinstance(provider, MarketDataProvider):
            raise ValidationError(
                "provider: se exige MarketDataProvider compatible"
            )
        if not isinstance(clock, Clock):
            raise ValidationError("clock: se exige Clock compatible")
        if type(factory) is not SnapshotFactory:
            raise ValidationError(
                "factory: se exige SnapshotFactory de tipo exacto"
            )
        if type(config) is not EngineConfig:
            raise ValidationError(
                "config: se exige EngineConfig de tipo exacto"
            )
        self._provider = provider
        self._clock = clock
        self._factory = factory
        self._config = config

    def build(
        self,
        symbol: str,
        interval: str,
        *,
        bars: int,
        currency: str,
    ) -> EngineResult:
        """Construye calidad y, cuando aplica, snapshot/preview del simbolo."""
        Symbol(symbol)
        if type(bars) is not int:
            raise ValidationError("bars: se exige int de tipo exacto")
        if not 1 <= bars <= 4999:
            raise ValidationError("bars: debe estar entre 1 y 4999")
        if not is_valid_currency(currency):
            raise ValidationError(
                "currency: codigo de activo de cotizacion, 3 a 10 caracteres A-Z0-9"
            )
        spec = self._config.spec_for(interval)

        request = CandleRequest(symbol=symbol, interval=interval, limit=bars + 1)
        batch = self._provider.fetch_candles(request)

        if batch.symbol != symbol or batch.interval != interval:
            raise ProviderProtocolError("lote de otro simbolo o intervalo")

        as_of = self._clock.now_utc()
        require_utc(as_of, "as_of_utc")
        if batch.fetched_at_utc > as_of:
            raise ProviderProtocolError("reloj del proveedor adelantado")

        series = normalize_batch(
            batch,
            as_of_utc=as_of,
            interval_duration=spec.duration,
            currency=currency,
        )
        quality = assess_quality(
            series,
            as_of_utc=as_of,
            interval_duration=spec.duration,
            min_bars=spec.min_bars,
            stale_after=spec.stale_after,
            requested_bars=bars,
        )

        snapshot: MarketSnapshot | None = None
        if series.closed_bars and quality.quality_status not in ("error", "unknown"):
            closed = series.closed_bars
            if len(closed) > bars:
                closed = closed[-bars:]
                series = NormalizedSeries(
                    provenance=series.provenance,
                    closed_bars=closed,
                    open_bar=series.open_bar,
                    duplicates_removed=series.duplicates_removed,
                    gaps_detected=series.gaps_detected,
                    invalid_bars=series.invalid_bars,
                    partial_bars_excluded=series.partial_bars_excluded,
                    limitations=series.limitations,
                )
                quality = assess_quality(
                    series,
                    as_of_utc=as_of,
                    interval_duration=spec.duration,
                    min_bars=spec.min_bars,
                    stale_after=spec.stale_after,
                    requested_bars=bars,
                )
            snapshot = self._factory.build(
                symbol=symbol,
                interval=interval,
                bars=closed,
                provider=batch.provider_id,
                provenance=series.provenance,
                quality=quality,
                as_of_utc=as_of,
                ingested_at_utc=as_of,
                is_simulated=batch.is_simulated,
            )

        preview: MarketPreview | None = None
        if series.open_bar is not None and quality.quality_status == "ok":
            preview = self._factory.build_preview(
                symbol=symbol,
                interval=interval,
                open_bar=series.open_bar,
                as_of_utc=as_of,
                ttl_seconds=spec.preview_ttl_seconds,
            )

        return EngineResult(quality=quality, snapshot=snapshot, preview=preview)
