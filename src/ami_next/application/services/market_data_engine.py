"""CMP-33 MarketDataEngine; un solo proveedor, sin fallback silencioso; el reloj se inyecta;
no calcula indicadores; [PROPUESTA, decision D-0xx pendiente]."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING

from ami_next.application.ports.clock import Clock
from ami_next.application.ports.market_data_provider import (
    MarketDataProvider,
    UnsupportedRequest,
)
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.preview import MarketPreview
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import MarketSnapshot
from ami_next.domain.values.interval import Interval

if TYPE_CHECKING:
    from ami_next.domain.services.snapshot_factory import SnapshotFactory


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
